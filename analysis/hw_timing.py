#!/usr/bin/env python3
"""Option 2's bench calibration (docs/revision/2026-12-08_option2_plan.md, Stage B; the step plan
and the selection rule in docs/LOGBOOK.md, 2026-12-09). Node 4's runner
(`hw/channel/run_window_plan_tplink_pi.sh`, its "# timing" lines) sets the TP-Link's MAC timing;
this module writes the bench plans and measures who goes first after a busy medium. It is
calibration: nothing here is registered or scored.

* **A timing** (`be_word`, `timing_line`): Turbo EDCA off, the slot 0x51B, and the BE parameters
  0x508 = AIFS (µs) | ECWmin << 8 | ECWmax << 12 | TXOP << 16 (the layout of
  core/rtw_wlan_util.c `WMMOnAssocRsp`).
* **Run 1** (`plan_b01`): B0 at the driver's defaults; B1 with the slot at 20 µs and Turbo EDCA's
  uplink word frozen; B1b with TXOP 0. Each step has a solo rate check of the TP-Link; B0 and B1
  also a pair window with pi-B and one G31 window.
* **Run 2** (`plan_b2`): three start targets T, AIFS = T − o, where o is B1's offset (`offset_us`:
  the TP-Link's start-after p50 over B1's pair and G31 windows, minus the 43 µs AIFS it ran with).
  The targets are in a 3 × 3 Latin square of G31 windows, labelled T<T>. Then a rejoin and one
  window at each target, labelled A<T> (B3: the hook re-applies the timing after a join).
* **Measures, per window** (`window_measures`):
  * **start-after** (`start_after`): a station's start minus the end of the last other frame
    before it, for its frames scheduled before that frame began (`hw_join_state.start_gaps`'s
    definition). The cut is 600 µs, not 100, so that a start near 94 µs is seen whole;
  * **access delay:** the start minus the earliest start its schedule allows
    (`hw_overlap.scheduled_starts`), p50;
  * **both waiting, against each Pi y** (`both_waiting`): at every instant E at which the medium
    goes idle (`idle_instants`: a frame end with no other timed frame on air), both the TP-Link
    and y had their next frame offered by E (J1's re-send measure's "waiting": scheduled by
    then). This includes the immediate re-sends behind a station's own frame. Δ = y's start −
    the TP-Link's start.
    * **Same slot:** |Δ| ≤ 20 µs (one DSSS slot, `hw_overlap.RESEND_SAME_US`).
    * **tp_late:** −T_f < Δ < −20 µs. The TP-Link started on y's frame.
    * **y_late:** 20 µs < Δ < T_f. y started on the TP-Link's frame.
    * **Unresolved:** either station's next frame was offered by E but no monitor timed it. It
      may have collided and been lost at the other monitors. This is the blind spot: it is
      counted, never guessed. The start-after cases (the first measure above) are a different,
      narrower population: frames that waited through a whole frame;
  * **pi-B's immediate re-sends:** J1's same-slot share (`hw_join_state.window_state`), all four
    sending;
  * **the solo cycle:** span / (max seq − min seq) at each other receiver, averaged
    (`dsss_three.window_rows`' formula);
  * **the driver's reads** of 0x508, 0x51B and Turbo EDCA, against the timing the plan gives the
    window's label.
* **The pick** (`pick`), fixed before run 2:
  * Each target pools its valid Latin-square windows.
  * It is **eligible** when pi-B's re-send share is ≤ 0.10.
  * The pick is the eligible target with the lowest **worst** same-slot share over the three Pis.
    Within 0.02 of that lowest is a tie, and a tie goes to the target nearest 94 µs (the plan's
    own).
  * Fewer than 50 both-waiting cases against any Pi at any target: **"repeat"**.
  * No eligible target: **"none eligible"**.
  * Loss, spread and ratio are never used.

    python analysis/hw_timing.py --plan b01
    python analysis/hw_timing.py --plan b2 --offset O
    python analysis/hw_timing.py --score SESSION [SESSION ...] --plan-file PLAN --out CSV
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import re
import sys
from pathlib import Path
from typing import Any

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))
import hw_join_state as js  # noqa: E402
import hw_overlap as ho  # noqa: E402
import hw_session as hs  # noqa: E402

from authbc.bench import provenance  # noqa: E402

PLANS = {"b01": REPO / "experiments" / "channel24" / "plan_opt2_b01.txt",
         "b2": REPO / "experiments" / "channel24" / "plan_opt2_b2.txt"}
POWERS = js.POWERS                               # J1's and J2's, the layout's tuned powers
TP, PI_B = ho.TPLINK, 2
PIS = (1, 2, 3)
STATIONS = (1, 2, 3, 4)
LOAD = "125 145 1,2,3,4"                         # G31's: 125 fps, 145 B, all four senders
PAIR = "125 145 2,4"                             # pi-B and the TP-Link at G31's rate
SOLO = "600 145 4"                               # a rate check: the TP-Link alone, saturated
CUT_US = 600.0
SAME_US = ho.RESEND_SAME_US                      # 20 µs: one DSSS slot
SLOT_20 = 0x14
DRIVER_AIFS_US = 0x2B                            # Turbo EDCA's constant AIFS, hal/hal_dm.c:376-377
TURBO_UL = 0x005EA42B
TXOP0 = 0x0000A42B
TARGETS_US = (70, 82, 94)
SQUARE = ((0, 1, 2), (2, 0, 1), (1, 2, 0))       # rows of target indices: each once per row/column
RESEND_MAX = 0.10
TIE = 0.02
MIN_BOTH = 50
NEAREST_TO = 94
TX_S = js.MEASURE_S - 3                          # the kit sends for 22 s of each 25 s window


# ---- the settings and the plans ------------------------------------------------------------
def be_word(aifs_us: int, ecw_min: int = 4, ecw_max: int = 10, txop: int = 0) -> int:
    if not 0 <= aifs_us <= 0xFF:
        raise ValueError(f"AIFS {aifs_us} µs does not fit the register's 8 bits")
    return aifs_us | ecw_min << 8 | ecw_max << 12 | txop << 16


def timing_line(label: str, slot: int, be: int) -> str:
    return f"# timing {label} slot=0x{slot:02x} be=0x{be:08x}"


def timings(text: str) -> dict[str, tuple[int, int]]:
    """{label: (slot, be)} from a plan's "# timing" lines."""
    out = {}
    for m in re.finditer(r"^# timing (\S+) slot=0x([0-9a-f]{2}) be=0x([0-9a-f]{8})$", text, re.M):
        out[m.group(1)] = (int(m.group(2), 16), int(m.group(3), 16))
    return out


def plan_b01(powers: str = POWERS) -> str:
    lines = ["# nodes: 1,2,3",
             "# Option 2, Stage B run 1 (calibration, not scored): B0 at the driver's defaults "
             "(R4, PB, G31); B1 with the slot at 20 us and Turbo EDCA's uplink word frozen "
             "(B1R, B1P, B1G); B1b with TXOP 0 (B1bR)"]
    lines += [timing_line(lab, SLOT_20, TURBO_UL) for lab in ("B1R", "B1P", "B1G")]
    lines += [timing_line("B1bR", SLOT_20, TXOP0),
              f"R4 {SOLO} 25 {powers}", f"PB {PAIR}", f"G31 {LOAD}",
              f"B1R {SOLO}", f"B1P {PAIR}", f"B1G {LOAD}", f"B1bR {SOLO}"]
    return "\n".join(lines) + "\n"


def aifs_for(target_us: int, offset: int) -> int:
    return target_us - offset


def plan_b2(offset: int, powers: str = POWERS) -> str:
    be = {t: be_word(aifs_for(t, offset)) for t in TARGETS_US}
    lines = ["# nodes: 1,2,3",
             f"# Option 2, Stage B run 2 (calibration, not scored): start targets "
             f"{'/'.join(map(str, TARGETS_US))} us, AIFS = target - {offset} us (B1's offset), "
             "TXOP 0, ECWmin 4, ECWmax 10, slot 20 us, Turbo EDCA off; a 3x3 Latin square of G31 "
             "windows (T<target>), then a rejoin and one window at each target (A<target>)"]
    lines += [timing_line(f"{p}{t}", SLOT_20, be[t]) for p in "TA" for t in TARGETS_US]
    first = True
    for row in SQUARE:
        for i in row:
            lines.append(f"T{TARGETS_US[i]} {LOAD}" + (f" 25 {powers}" if first else ""))
            first = False
    lines += ["J 0 145 0", "J 0 145 0"] + [f"A{t} {LOAD}" for t in TARGETS_US]
    return "\n".join(lines) + "\n"


def offset_us(b1_p50: float) -> int:
    """B1's offset: the TP-Link's start-after p50 minus the AIFS it ran with, to the µs."""
    return int(round(b1_p50 - DRIVER_AIFS_US))


def plan_rows(text: str) -> list[tuple[str, str, str]]:
    """(tag, label, senders) per window, in plan order."""
    out = []
    for k, ln in enumerate(ln for ln in text.splitlines()
                           if ln.strip() and not ln.lstrip().startswith("#")):
        label, rate, _, senders = ln.split()[:4]
        out.append((js.tag_of(k, label, rate), label, senders))
    return out


# ---- one window ------------------------------------------------------------------------------
def start_after(tl: ho.Timeline, y: int, sched: np.ndarray, others: tuple[int, ...],
                cut: float = CUT_US, t_f: float = ho.T_F_US) -> np.ndarray:
    """y's start minus the end of the last other frame before it, for y's frames scheduled before
    that frame began. `hw_join_state.start_gaps` with the cut as a parameter."""
    seqs = np.array(sorted(tl.on[y]))
    start = np.array([tl.on[y][q] for q in seqs]) - t_f
    ends = np.sort(np.concatenate([tl.ends(s) for s in others]))
    j = np.searchsorted(ends, start) - 1
    ok = j >= 0
    gap = start[ok] - ends[j[ok]]
    waited = sched[seqs[ok]] <= ends[j[ok]] - t_f
    keep = waited & (gap >= 0) & (gap < cut)
    return np.asarray(gap[keep])


def idle_instants(tl: ho.Timeline, t_f: float = ho.T_F_US) -> np.ndarray:
    """The frame ends at which no other timed frame is on air: where the medium goes idle."""
    ends = np.sort(np.concatenate([tl.ends(s) for s in tl.on]))
    starts = ends - t_f
    on_air = np.searchsorted(starts, ends, side="left") - np.searchsorted(ends, ends, side="right")
    return np.asarray(ends[on_air == 0])


def pending(timed: np.ndarray, starts: np.ndarray, sched: np.ndarray,
            e: float) -> tuple[str, float]:
    """A station's state at the idle instant e: ("pending", its start), "untimed" (its next frame
    was offered by e but no monitor timed it) or "idle" (nothing offered by e)."""
    k = int(np.searchsorted(starts, e))
    nxt = int(timed[k - 1]) + 1 if k > 0 else 0
    if nxt >= len(sched) or sched[nxt] > e:
        return "idle", math.nan
    if k >= len(timed) or timed[k] != nxt:
        return "untimed", math.nan
    return "pending", float(starts[k])


def both_waiting(tl: ho.Timeline, sched: dict[int, np.ndarray],
                 t_f: float = ho.T_F_US) -> dict[int, dict[str, int]]:
    """Against each Pi that sent, at every idle instant at which both it and the TP-Link had a
    frame offered (J1's re-send measure's "waiting": scheduled by then): both, same (|Δ| ≤ 20 µs),
    tp_late (the TP-Link started on y's frame), y_late (y on the TP-Link's) and unresolved."""
    keys = ("both", "same", "tp_late", "y_late", "unresolved")
    out = {y: dict.fromkeys(keys, 0) for y in PIS if y in sched}
    timed = {y: np.array(sorted(tl.on[y])) for y in (*out, TP)}
    starts = {y: np.array([tl.on[y][q] for q in timed[y]]) - t_f for y in timed}
    for e in idle_instants(tl, t_f):
        tp, t4 = pending(timed[TP], starts[TP], sched[TP], e)
        if tp == "idle":
            continue
        for y, c in out.items():
            st, ty = pending(timed[y], starts[y], sched[y], e)
            if st == "idle":
                continue
            if "untimed" in (tp, st):
                c["unresolved"] += 1
                continue
            c["both"] += 1
            d = ty - t4
            c["same"] += int(abs(d) <= SAME_US)
            c["tp_late"] += int(-t_f < d < -SAME_US)
            c["y_late"] += int(SAME_US < d < t_f)
    return out


def solo_cycle_us(session: Path, tag: str, s: int) -> float:
    cycles = []
    for r, d in hs.node_dirs(session).items():
        p = d / f"rx_node{r}_{tag}.json"
        if r == s or not p.exists():
            continue
        g = json.loads(p.read_text())["by_source"].get(f"10.0.0.{s}")
        if g and g["max_seq"] > g["min_seq"]:
            cycles.append(g["span_s"] / (g["max_seq"] - g["min_seq"]))
    return 1e6 * float(np.mean(cycles)) if cycles else math.nan


def _pct(x: np.ndarray, q: float) -> float:
    return float(np.percentile(x, q)) if len(x) else math.nan


def reads_match(reads: dict[str, list[float]], want: tuple[int, int] | None) -> bool | str:
    """Every read of 0x51B, 0x508 and Turbo EDCA equals the window's timing ("" if untimed)."""
    if want is None:
        return ""
    slot, be = want
    got = [reads.get(n, []) for n in ("0x51b", "0x508", "turbo")]
    return (all(len(v) > 0 for v in got) and all(x == slot for x in got[0])
            and all(x == be for x in got[1]) and all(x == 0.0 for x in got[2]))


def window_measures(session: Path, tag: str, label: str, senders: str,
                    want: tuple[int, int] | None,
                    reads: dict[str, list[float]]) -> dict[str, Any]:
    nodes = tuple(int(x) for x in senders.split(","))
    rate = ho.window_rate(tag)
    sent = {s: ho._sent(session, s, tag) for s in nodes}
    med = js.window_medians(reads) if reads else {}
    row: dict[str, Any] = {
        "session": session.name, "window": tag, "label": label, "senders": senders,
        "timing": f"0x{want[0]:02x}/0x{want[1]:08x}" if want else "default",
        "reads_ok": reads_match(reads, want),
        "read_51b": _hex(med.get("0x51b")), "read_508": _hex(med.get("0x508")),
        "turbo": {1.0: "Enable", 0.0: "Disable"}.get(med.get("turbo", math.nan), ""),
        # A rate check is saturated by design: it never sends what it offers.
        "sent_ok": all(n >= js.SENT_SHARE * rate * TX_S for n in sent.values())
        if len(nodes) > 1 else "",
        "cycle_us": round(solo_cycle_us(session, tag, nodes[0]), 1) if len(nodes) == 1 else ""}
    row |= {k: "" for k in _measure_keys()}
    if len(nodes) == 1:
        return row
    tl = ho.timeline({r: hs.timestamps(session, r, tag) for r in PIS})
    sched = {y: ho.scheduled_starts(tl, y, ho.schedule_offsets_us(y, tag, sent[y]))
             for y in nodes if tl.on.get(y)}
    row["map_sd_max_us"] = round(max(m.sd_us for r, m in tl.maps.items() if r != ho.REF), 2)
    for y in sched:
        g = start_after(tl, y, sched[y], tuple(o for o in nodes if o != y))
        seqs = np.array(sorted(tl.on[y]))
        delay = np.array([tl.on[y][q] for q in seqs]) - ho.T_F_US - sched[y][seqs]
        row |= {f"sa{y}_n": len(g), f"sa{y}_p0_5": _r(_pct(g, 0.5)), f"sa{y}_p5": _r(_pct(g, 5)),
                f"sa{y}_p50": _r(_pct(g, 50)), f"sa{y}_p90": _r(_pct(g, 90)),
                f"sa{y}_lt100": _r(float(np.mean(g < 100)) if len(g) else math.nan, 4),
                f"delay{y}_p50": _r(_pct(delay, 50))}
    row["tp_untimed"] = sent[TP] - len(tl.on.get(TP, {}))
    if TP in sched:
        for y, c in both_waiting(tl, sched).items():
            row |= {f"{k}{y}": v for k, v in c.items()}
    if set(nodes) == set(STATIONS):
        st = js.window_state(session, tag)
        row |= {"waiting_b": st["waiting_b"], "same_b": st["same_b"],
                "share_b": _r(st["share_b"], 4)}
    return row


def _measure_keys() -> list[str]:
    keys = ["map_sd_max_us"]
    for y in STATIONS:
        keys += [f"sa{y}_n", f"sa{y}_p0_5", f"sa{y}_p5", f"sa{y}_p50", f"sa{y}_p90",
                 f"sa{y}_lt100", f"delay{y}_p50"]
    keys.append("tp_untimed")
    for y in PIS:
        keys += [f"both{y}", f"same{y}", f"tp_late{y}", f"y_late{y}", f"unresolved{y}"]
    return keys + ["waiting_b", "same_b", "share_b"]


def _r(x: float, nd: int = 1) -> float | str:
    return round(x, nd) if math.isfinite(x) else ""


def _hex(x: float | None) -> str:
    return f"0x{int(x):x}" if x is not None and math.isfinite(x) else ""


def score_session(session: Path, plan: str) -> list[dict[str, Any]]:
    want = timings(plan)
    reads = js.drv_reads(hs.node_dirs(session)[TP] / "drv_node4.jsonl")
    return [window_measures(session, tag, label, senders, want.get(label), reads.get(tag, {}))
            for tag, label, senders in plan_rows(plan) if label != js.REJOIN]


# ---- the offset and the pick -----------------------------------------------------------------
def pooled_tp_p50(session: Path, tags: list[str]) -> float:
    """The TP-Link's start-after p50 pooled over the given windows (B1's offset)."""
    gaps = []
    for tag in tags:
        nodes = tuple(n for n in STATIONS if ho._sent(session, n, tag))
        tl = ho.timeline({r: hs.timestamps(session, r, tag) for r in PIS})
        sched = ho.scheduled_starts(tl, TP, ho.schedule_offsets_us(TP, tag, ho._sent(session,
                                                                                      TP, tag)))
        gaps.append(start_after(tl, TP, sched, tuple(o for o in nodes if o != TP)))
    return _pct(np.concatenate(gaps), 50) if gaps else math.nan


def valid(row: dict[str, Any]) -> bool:
    return (row["reads_ok"] is True and row["sent_ok"] is True
            and row["map_sd_max_us"] != "" and row["map_sd_max_us"] <= ho.MAP_SD_MAX_US)


def pick(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The rule in the module's docstring, over the valid T<target> windows."""
    per: dict[int, dict[str, Any]] = {}
    for t in TARGETS_US:
        mine = [r for r in rows if r["label"] == f"T{t}" and valid(r)]
        both = {y: sum(int(r[f"both{y}"] or 0) for r in mine) for y in PIS}
        same = {y: sum(int(r[f"same{y}"] or 0) for r in mine) for y in PIS}
        wb = sum(int(r["waiting_b"] or 0) for r in mine)
        sb = sum(int(r["same_b"] or 0) for r in mine)
        shares = {y: same[y] / both[y] if both[y] else math.nan for y in PIS}
        per[t] = {"windows": len(mine), "both": both, "same": same, "shares": shares,
                  "worst": max(shares.values()), "share_b": sb / wb if wb else math.nan}
    if any(min(p["both"].values()) < MIN_BOTH for p in per.values()):
        return {"pick": None, "status": "repeat", "per": per}
    eligible = [t for t, p in per.items() if p["share_b"] <= RESEND_MAX]
    if not eligible:
        return {"pick": None, "status": "none eligible", "per": per}
    low = min(per[t]["worst"] for t in eligible)
    tied = [t for t in eligible if per[t]["worst"] - low < TIE]
    return {"pick": min(tied, key=lambda t: abs(t - NEAREST_TO)), "status": "picked", "per": per}


# ---- the CLI ---------------------------------------------------------------------------------
def _write(path: Path, rows: list[dict[str, Any]], run: str) -> None:
    buf = io.StringIO()
    config = {"cut_us": CUT_US, "same_us": SAME_US, "targets_us": TARGETS_US, "square": SQUARE,
              "resend_max": RESEND_MAX, "tie": TIE, "min_both": MIN_BOTH,
              "nearest_to": NEAREST_TO, "sent_share": js.SENT_SHARE, "powers": POWERS}
    for k, v in {**provenance.env_block(), "run": run,
                 "config_hash": provenance.config_hash(config)}.items():
        buf.write(f"# {k}={v}\n")
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(buf.getvalue())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--plan", choices=sorted(PLANS))
    what.add_argument("--score", nargs="+", type=Path, metavar="SESSION")
    ap.add_argument("--offset", type=int)
    ap.add_argument("--plan-file", type=Path)
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if a.plan:
        if a.plan == "b2" and a.offset is None:
            sys.exit("--plan b2 needs --offset")
        text = plan_b01() if a.plan == "b01" else plan_b2(a.offset)
        PLANS[a.plan].write_text(text)
        print(text, end="")
        return
    if a.plan_file is None or a.out is None:
        sys.exit("--score needs --plan-file and --out")
    plan = a.plan_file.read_text()
    rows = [r for s in a.score for r in score_session(s, plan)]
    _write(a.out, rows, " ".join(s.name for s in a.score))
    for r in rows:
        print(json.dumps(r, default=str))
    if any(re.fullmatch(r"T\d+", r["label"]) for r in rows):
        print(json.dumps(pick(rows), indent=1, default=str))
    print(f"{len(rows)} rows -> {a.out}")


if __name__ == "__main__":
    main()

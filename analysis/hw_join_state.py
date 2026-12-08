#!/usr/bin/env python3
"""J1 (predictions/J1.md): is the TP-Link's same-slot state (F148) drawn at each of its joins, and
which of its driver's settings goes with the state? The state's measure and the on-air timeline are
F148's (`hw_overlap`, docs/audits/model_provenance.md); this module adds the join structure, the
driver's reads and the registered verdicts.

* **The window's state** (`window_state`): at pi-B's immediate re-sends, the share in which the
  waiting TP-Link started in the same slot (`hw_overlap.resend_response(tl, 2, 4, ...)`).
  * **low** below 0.45, **high** at or above it. Fewer than 60 waiting cases: **unclassed**.
  * The threshold sits in the gap the six committed sessions leave: 0.62–0.89 in the 20
    short-session G31 windows, 0.15–0.23 in W1aa's run (0.09–0.26 over its 145 B windows).
* **The join's state** (`join_state`): the class its two G31 windows share; if they differ,
  **changed** (within the join).
* **The level** (`level_verdict`), over the usable joins whose state is low or high:
  * **"set at the TP-Link's join"**: some session (one Pi cell) has joins of both states;
  * **"set per cell"**: sessions differ and none is mixed;
  * **"not separated"**: every join reads one state. `zero_event_bound` gives the one-sided 95 %
    bound on the other state's rate per join.
  * Fewer than 12 usable joins: no verdict.
* **A named setting tracks the state** (`tracks`): its per-window median (of the reads at 6, 13 and
  19 s) separates the low windows from the high ones with no overlap, with at least two joins in
  each state. The permutation p relabels joins, keeping the number in each state.
  * Registers that differ only in the per-join full dumps (`dump_registers`) are hypotheses.
* **Secondary readouts** (reported, not decided on):
  * the same share at pi-A's re-sends;
  * the TP-Link's start after the end of the frame before it, when it waited through that frame
    (`start_gaps`). The desk found it about 2 µs later in the run (LOGBOOK, 2026-12-08);
  * TP-Link–pi-B same-slot overlaps per 1 000 TP-Link frames (F148's count).
* **Validity, per join** (`join_problems`):
  * all four boards sent at plan rate;
  * node 4 in one cell for the whole session, not its own (02:11:87:…);
  * rate_ctl FIXED CCK_1M;
  * the three Pis answered its pings;
  * node 4's boot ID unchanged;
  * every board read `0x0`;
  * clock maps' SD ≤ 100 µs;
  * the rejoin done before its first G31 window opened.

    python analysis/hw_join_state.py --plan
    python analysis/hw_join_state.py --windows SESSION [SESSION ...]   # any session's G31 states
    python analysis/hw_join_state.py --score SESSION [SESSION ...] --out CSV
"""
from __future__ import annotations

import argparse
import csv
import io
import itertools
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

import hw_overlap as ho  # noqa: E402
import hw_session as hs  # noqa: E402

from authbc.bench import provenance  # noqa: E402

PLAN = REPO / "experiments" / "channel24" / "plan_j1.txt"
POWERS = "1:600,2:auto,3:900,4:auto"          # W1aa's, the layout's tuned powers
REJOINS = 5
REJOIN = "J"
PROBE = "G31"
SLOT_S = 30
MEASURE_S = 25
LOW_BELOW = 0.45
MIN_WAITING = 60
MIN_USABLE_JOINS = 12
MIN_JOINS_PER_STATE = 2
SENT_SHARE = 0.99
BOUND_ALPHA = 0.05
EXHAUSTIVE_MAX = 200_000
PERM_DRAWS, PERM_SEED = 20_000, 20261208
GAP_MAX_US = 100.0
TPLINK, PI_A, PI_B = 4, 1, 2
OWN_CELL = "02:11:87"                          # the driver's own cell (core/rtw_mlme.c l. 518)
RATE_CTL = "FIXED CCK_1M"
NAMED = ("0x500", "0x504", "0x508", "0x50c", "0x514", "0x51b", "0x63c", "0xa0a", "0xc50",
         "0xa58", "0xa5c", "peers", "turbo")


# ---- the plan ------------------------------------------------------------------------------
def plan_text(powers: str = POWERS, rejoins: int = REJOINS) -> str:
    g31 = f"{PROBE} 125 145 1,2,3,4"
    lines = ["# nodes: 1,2,3",
             "# J1 (predictions/J1.md): R1-R4 at W1aa's powers; two G31 windows after the "
             "session's join; then each rejoin (J J, senders 0: node 4 rejoins in the first, "
             "idles in the second) and its two G31 windows",
             f"R1 600 145 1 25 {powers}", "R2 600 145 2", "R3 600 145 3", "R4 600 145 4",
             g31, g31]
    for _ in range(rejoins):
        lines += [f"{REJOIN} 50 145 0", f"{REJOIN} 50 145 0", g31, g31]
    return "\n".join(lines) + "\n"


def plan_windows(text: str) -> list[tuple[str, str]]:
    """(label, rate) per window, in order."""
    return [(ln.split()[0], ln.split()[1]) for ln in text.splitlines()
            if ln.strip() and not ln.lstrip().startswith("#")]


def tag_of(k: int, label: str, rate: str) -> str:
    return f"{k:02d}_{label}_{rate}fps"


def join_blocks(text: str) -> list[list[tuple[int, str]]]:
    """Per join (0 = the session's), its probe windows as (index, tag). A run of J lines starts the
    next join."""
    blocks: list[list[tuple[int, str]]] = [[]]
    prev = ""
    for k, (label, rate) in enumerate(plan_windows(text)):
        if label == REJOIN and prev != REJOIN:
            blocks.append([])
        if label == PROBE:
            blocks[-1].append((k, tag_of(k, label, rate)))
        prev = label
    return blocks


# ---- one window ----------------------------------------------------------------------------
def start_gaps(tl: ho.Timeline, y: int, sched: np.ndarray, others: tuple[int, ...] = (1, 2, 3),
               t_f: float = ho.T_F_US) -> np.ndarray:
    """y's start minus the end of the last other frame before it, for y's frames that were waiting
    (scheduled) before that frame began: how long y took to go once the medium was idle."""
    seqs = np.array(sorted(tl.on[y]))
    start = np.array([tl.on[y][q] for q in seqs]) - t_f
    ends = np.sort(np.concatenate([tl.ends(s) for s in others]))
    j = np.searchsorted(ends, start) - 1
    ok = j >= 0
    gap = start[ok] - ends[j[ok]]
    waited = sched[seqs[ok]] <= ends[j[ok]] - t_f
    keep = waited & (gap >= 0) & (gap < GAP_MAX_US)
    return np.asarray(gap[keep])


def classify_share(same: int, waiting: int) -> str:
    if waiting < MIN_WAITING:
        return "unclassed"
    return "low" if same / waiting < LOW_BELOW else "high"


def window_state(session: Path, tag: str) -> dict[str, Any]:
    """The state's measure and the secondary readouts of one four-sender window."""
    rx: ho.Rx = {r: hs.timestamps(session, r, tag) for r in (1, 2, 3)}
    tl = ho.timeline(rx)
    sent = {s: ho._sent(session, s, tag) for s in (1, 2, 3, 4)}
    sched = ho.scheduled_starts(tl, TPLINK, ho.schedule_offsets_us(TPLINK, tag, sent[TPLINK]))
    b = ho.resend_response(tl, PI_B, TPLINK, sched)
    a = ho.resend_response(tl, PI_A, TPLINK, sched)
    gaps = start_gaps(tl, TPLINK, sched)
    d = ho.overlaps(tl, PI_B, TPLINK)
    return {
        "waiting_b": b["waiting"], "same_b": b["same_slot_waiting"],
        "deferred_b": b["deferred_waiting"],
        "share_b": b["same_slot_waiting"] / b["waiting"] if b["waiting"] else math.nan,
        "waiting_a": a["waiting"], "same_a": a["same_slot_waiting"],
        "share_a": a["same_slot_waiting"] / a["waiting"] if a["waiting"] else math.nan,
        "gap_n": len(gaps),
        "gap_p10_us": float(np.percentile(gaps, 10)) if len(gaps) else math.nan,
        "gap_p50_us": float(np.percentile(gaps, 50)) if len(gaps) else math.nan,
        "same_slot_tp_b_per_1000": 1000 * int(np.sum(np.abs(d) <= ho.SAME_SLOT_US)) / sent[TPLINK],
        "map_sd_max_us": max(m.sd_us for r, m in tl.maps.items() if r != ho.REF),
        "sent": sent,
        "state": classify_share(b["same_slot_waiting"], b["waiting"]),
    }


# ---- the driver's reads ---------------------------------------------------------------------
def read_value(name: str, line: dict[str, Any]) -> float:
    if name == "peers":
        return float(len([p for p in str(line.get("peers", "")).split(",") if p]))
    if name == "turbo":
        return {"Enable": 1.0, "Disable": 0.0}.get(str(line.get("turbo", "")).strip(), math.nan)
    v = line.get("regs", {}).get(name, "")
    try:
        return float(int(str(v), 16))
    except ValueError:
        return math.nan


def drv_reads(path: Path) -> dict[str, dict[str, list[float]]]:
    """{tag: {setting: [values in read order]}} from drv_node4.jsonl."""
    out: dict[str, dict[str, list[float]]] = {}
    if not path.exists():
        return out
    for raw in path.read_text().splitlines():
        if not raw.strip():
            continue
        line = json.loads(raw)
        by = out.setdefault(str(line["tag"]), {})
        for name in NAMED:
            by.setdefault(name, []).append(read_value(name, line))
    return out


def window_medians(reads: dict[str, list[float]]) -> dict[str, float]:
    return {n: float(np.nanmedian(v)) if np.isfinite(v).any() else math.nan
            for n, v in reads.items()}


_DUMP_LINE = re.compile(r"^0x([0-9a-fA-F]{4})((?:\s+0x[0-9a-fA-F]{8})+)\s*$")


def dump_registers(text: str) -> dict[int, int]:
    """Every 32-bit register in a mac_reg_dump / bb_reg_dump text: {address: value}."""
    regs: dict[int, int] = {}
    for ln in text.splitlines():
        m = _DUMP_LINE.match(ln.strip())
        if m:
            base = int(m.group(1), 16)
            for i, w in enumerate(m.group(2).split()):
                regs[base + 4 * i] = int(w, 16)
    return regs


# ---- joins and verdicts ---------------------------------------------------------------------
def join_state(window_states: list[str]) -> str:
    if not window_states or "unclassed" in window_states:
        return "unclassed"
    return window_states[0] if len(set(window_states)) == 1 else "changed"


def zero_event_bound(n: int, alpha: float = BOUND_ALPHA) -> float:
    """One-sided (1 − alpha) upper bound on a per-join rate never seen in n joins."""
    return 1.0 - alpha ** (1.0 / n) if n else 1.0


def level_verdict(by_session: dict[str, list[str]]) -> str:
    """The registered level verdict from each session's usable joins' states."""
    classed = {s: [x for x in v if x in ("low", "high")] for s, v in by_session.items()}
    n = sum(len(v) for v in classed.values())
    if n < MIN_USABLE_JOINS:
        return f"no verdict: {n} usable joins (< {MIN_USABLE_JOINS})"
    if any(len(set(v)) == 2 for v in classed.values()):
        return "set at the TP-Link's join"
    per = {v[0] for v in classed.values() if v}
    if len(per) == 2:
        return "set per cell"
    only = per.pop()
    other = "low" if only == "high" else "high"
    return (f"not separated: all {n} joins {only}; the {other} state's rate per join "
            f"≤ {zero_event_bound(n):.3f} (one-sided {1 - BOUND_ALPHA:.0%})")


def separates(low: list[float], high: list[float]) -> bool:
    lo, hi = [v for v in low if math.isfinite(v)], [v for v in high if math.isfinite(v)]
    if not lo or not hi:
        return False
    return max(lo) < min(hi) or max(hi) < min(lo)


def tracks(windows: list[tuple[str, str, float]]) -> dict[str, Any]:
    """windows: (join id, join state low/high, per-window value). Does the value separate the
    states, with at least two joins in each, and how often does a relabelling of joins do so?"""
    joins: dict[str, tuple[str, list[float]]] = {}
    for j, st, v in windows:
        joins.setdefault(j, (st, []))[1].append(v)
    ids = sorted(joins)
    n_low = sum(joins[j][0] == "low" for j in ids)
    n_high = len(ids) - n_low

    def sep(low_ids: set[str]) -> bool:
        low = [v for j in ids if j in low_ids for v in joins[j][1]]
        high = [v for j in ids if j not in low_ids for v in joins[j][1]]
        return separates(low, high)

    observed = sep({j for j in ids if joins[j][0] == "low"})
    out: dict[str, Any] = {"joins_low": n_low, "joins_high": n_high, "separates": observed,
                           "tracks": observed and min(n_low, n_high) >= MIN_JOINS_PER_STATE}
    if n_low and n_high:
        total = math.comb(len(ids), n_low)
        if total <= EXHAUSTIVE_MAX:
            hits = sum(sep(set(c)) for c in itertools.combinations(ids, n_low))
            out["perm_p"], out["perm_kind"] = hits / total, f"exhaustive {total}"
        else:
            rng = np.random.default_rng(PERM_SEED)
            hits = sum(sep(set(rng.choice(ids, n_low, replace=False))) for _ in range(PERM_DRAWS))
            out["perm_p"], out["perm_kind"] = (hits + 1) / (PERM_DRAWS + 1), f"{PERM_DRAWS} draws"
    return out


# ---- a J1 session ---------------------------------------------------------------------------
def _json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text()) if path.exists() else {}


def join_meta(session: Path, n: int) -> dict[str, Any]:
    node4 = hs.node_dirs(session)[TPLINK]
    return _json(node4 / ("meta_node4_join.json" if n == 0 else f"meta_node4_join{n}.json"))


def session_start(session: Path) -> int:
    log = (hs.node_dirs(session)[TPLINK] / "session.log").read_text()
    m = re.search(r"start=(\d+)", log)
    if not m:
        raise ValueError(f"{session}: node 4's session.log states no start")
    return int(m.group(1))


def join_problems(session: Path, n: int, probes: list[tuple[int, str]],
                  states: list[dict[str, Any]], cell: str) -> list[str]:
    """Why join n of a J1 session is unusable; empty if it is usable."""
    meta, bad = join_meta(session, n), []
    if not meta:
        return ["no join record"]
    if meta.get("bssid", "").startswith(OWN_CELL) or meta.get("bssid") != cell:
        bad.append(f"cell {meta.get('bssid')} (session's {cell})")
    if not str(meta.get("rate_ctl", "")).startswith(RATE_CTL):
        bad.append(f"rate_ctl {meta.get('rate_ctl')}")
    if sorted(meta.get("peers_reachable", [])) != [1, 2, 3]:
        bad.append(f"peers {meta.get('peers_reachable')}")
    first_open = session_start(session) + probes[0][0] * SLOT_S if probes else 0
    if float(meta.get("t_done", math.inf)) >= first_open:
        bad.append("rejoin not done before its first window opened")
    dirs = hs.node_dirs(session)
    for (_, tag), st in zip(probes, states, strict=True):
        for s, sent in st["sent"].items():
            if sent < SENT_SHARE * 125 * (MEASURE_S - 3):
                bad.append(f"{tag}: node {s} sent {sent}")
        for s in (1, 2, 3, 4):
            ctr = _json(dirs[s] / f"ctr_node{s}_{tag}.json")
            if not ctr:
                bad.append(f"{tag}: node {s} has no ctr record")
                continue
            if {ctr.get("throttled_before"), ctr.get("throttled_after")} != {"0x0"}:
                bad.append(f"{tag}: node {s} throttled")
            if s == TPLINK:
                if not ctr.get("boot_before") == ctr.get("boot_after") == meta.get("boot"):
                    bad.append(f"{tag}: node 4 boot changed")
                rate = str(ctr.get("rate_ctl", ""))
                if ctr.get("bssid") != cell or not rate.startswith(RATE_CTL):
                    bad.append(f"{tag}: node 4 cell/rate {ctr.get('bssid')} {rate}")
        if st["map_sd_max_us"] > ho.MAP_SD_MAX_US:
            bad.append(f"{tag}: clock map SD {st['map_sd_max_us']:.1f} µs")
    return bad


def score_session(session: Path, plan: str) -> list[dict[str, Any]]:
    """One row per probe window: its join, state and readouts, the driver's medians, and whether
    the join is usable."""
    copy = session / PLAN.name
    if copy.exists() and copy.read_text() != plan:
        raise ValueError(f"{session}: its plan copy is not the registered plan")
    reads = drv_reads(hs.node_dirs(session)[TPLINK] / "drv_node4.jsonl")
    cell = join_meta(session, 0).get("bssid", "")
    rows = []
    for n, probes in enumerate(join_blocks(plan)):
        states = [window_state(session, tag) for _, tag in probes]
        problems = join_problems(session, n, probes, states, cell)
        jstate = join_state([s["state"] for s in states])
        for (_, tag), st in zip(probes, states, strict=True):
            med = window_medians(reads.get(tag, {}))
            rows.append({"session": session.name, "join": n, "window": tag,
                         "window_state": st["state"], "join_state": jstate,
                         "usable": int(not problems), "problems": "; ".join(problems),
                         **{k: v for k, v in st.items() if k != "sent"},
                         **{f"drv_{k}": med.get(k, math.nan) for k in NAMED}})
    return rows


def verdicts(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The level verdict and each named setting's tracking, over the usable joins."""
    usable = [r for r in rows if r["usable"]]
    by_session: dict[str, dict[int, str]] = {}
    for r in usable:
        by_session.setdefault(r["session"], {})[r["join"]] = r["join_state"]
    out: dict[str, Any] = {
        "level": level_verdict({s: list(j.values()) for s, j in by_session.items()}),
        "joins": {s: dict(sorted(j.items())) for s, j in by_session.items()},
        "changed_joins": sum(x == "changed" for j in by_session.values() for x in j.values()),
    }
    classed = [r for r in usable if r["join_state"] in ("low", "high")]
    out["tracking"] = {name: tracks([(f"{r['session']}/{r['join']}", r["join_state"],
                                      r[f"drv_{name}"]) for r in classed]) for name in NAMED}
    out["settings_tested"] = len(NAMED)
    return out


def _write(path: Path, rows: list[dict[str, Any]], run: str) -> None:
    buf = io.StringIO()
    config = {"low_below": LOW_BELOW, "min_waiting": MIN_WAITING, "rejoins": REJOINS,
              "min_usable_joins": MIN_USABLE_JOINS, "min_joins_per_state": MIN_JOINS_PER_STATE,
              "sent_share": SENT_SHARE, "gap_max_us": GAP_MAX_US, "named": NAMED,
              "perm_seed": PERM_SEED, "powers": POWERS}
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
    what.add_argument("--plan", action="store_true")
    what.add_argument("--windows", nargs="+", type=Path, metavar="SESSION")
    what.add_argument("--score", nargs="+", type=Path, metavar="SESSION")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if a.plan:
        PLAN.write_text(plan_text())
        print(PLAN.read_text(), end="")
    elif a.windows:
        for s in a.windows:
            for tag in ho.tags(s, PROBE):
                st = window_state(s, tag)
                print(f"{s.name} {tag} {st['state']:9s} share_b {st['share_b']:.3f} "
                      f"({st['same_b']}/{st['waiting_b']}) share_a {st['share_a']:.3f} "
                      f"gap p10/p50 {st['gap_p10_us']:.1f}/{st['gap_p50_us']:.1f} µs")
    else:
        if a.out is None:
            sys.exit("--score needs --out")
        plan = PLAN.read_text()
        rows = [r for s in a.score for r in score_session(s, plan)]
        _write(a.out, rows, " ".join(s.name for s in a.score))
        print(json.dumps(verdicts(rows), indent=1, default=str))
        print(f"{len(rows)} rows -> {a.out}")


if __name__ == "__main__":
    main()

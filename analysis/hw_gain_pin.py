#!/usr/bin/env python3
"""J2 (predictions/J2.md): does the TP-Link's receive gain set its late-start state (F149)?

F149 (J1, post hoc): in the 4 of 18 joins in which the TP-Link's gain 0xC50 (set by the driver's
DIG) read 59, it deferred to pi-B's immediate re-sends in 17–37 % of the cases per window, against
2–12 % at 56–58. The gain equalled the weakest peer's signal percentage in all 36 windows, so the
natural data cannot say whether the gain or the signal levels set the shift. J2 holds the gain at
56 and at 59 inside one join (DIG paused through the driver's phydm console, node 4's runner
`hw/channel/run_window_plan_tplink_pi.sh`), the signals unchanged.

* **What a pin moves:** the gain **and the EDCCA thresholds 0xC4C**, which phydm sets from the gain
  (L2H = 70 − gain in J1's joins). J2 tests the two together: "the driver's gain setting, with the
  threshold tied to it" against "the signal levels".
* **The window measure** (`window_measure`): the TP-Link's deferral share at pi-B's immediate
  re-sends, `deferred_b / waiting_b` from `hw_join_state.window_state`, unchanged.
* **The effect** (`effect`), over the valid pinned windows:
  * d = mean over P59 windows − mean over P56 windows, pooled over sessions;
  * a one-sided permutation p, the labels permuted within each session: exhaustive up to 200 000
    relabellings, else 20 000 seeded draws; the mirror p for a reversed effect;
  * a 95 % bootstrap interval, windows resampled within each session and value (10 000 seeded).
* **The verdict** (`verdict`):
  * **"the gain sets the shift"**: d ≥ 0.10 and p ≤ 0.01. 0.10 is half of J1's natural contrast
    (0.199, `effect` on J1's windows grouped by gain 59 against 56–58);
  * **"reversed"**: d ≤ −0.10 and the mirror p ≤ 0.01;
  * **"the gain does not set it"**: the interval's upper end below 0.10;
  * otherwise **"not decided"**; fewer than 12 valid windows at either value: **no verdict**.
* **Validity, per window** (`window_problems`):
  * a pinned window's three gain reads (6, 13, 19 s) all equal its pin;
  * every board sent ≥ 99 % of 125 fps × 22 s;
  * node 4 in the session's Pi cell (not its own, 02:11:87:…), `rate_ctl` FIXED CCK_1M, its boot
    ID the join's; every board read `0x0`;
  * clock maps' SD ≤ 100 µs; at least 60 waiting cases;
  * the session's join: recorded, in a Pi cell, the three Pis answered its pings, done before the
    first window opened.
* **Reported, not decided on** (`reported`), per value and for the two natural G31 windows:
  per-session d; start-gap p10/p50; the same-slot share and J1's low/high class (any window in
  W1aa's low state is flagged); TP-Link–pi-B same-slot per 1 000; the RSSI the TP-Link reports;
  0xC4C, 0xA0A and the CCK false-alarm counters 0xA58/0xA5C; every sender's loss and the spread.

    python analysis/hw_gain_pin.py --plan
    python analysis/hw_gain_pin.py --score SESSION [SESSION ...] --out CSV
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
import hw_join_state as js  # noqa: E402
import hw_overlap as ho  # noqa: E402
import hw_session as hs  # noqa: E402

from authbc.bench import provenance  # noqa: E402

PLAN = REPO / "experiments" / "channel24" / "plan_j2.txt"
POWERS = js.POWERS                              # J1's, untouched
LOW, HIGH = 56, 59                               # J1's natural gains: 56-58 normal, 59 late
ORDER = "ABBABAABABBABAAB"                       # A = LOW, B = HIGH: balanced against linear drift
NATURAL = js.PROBE                               # "G31": DIG free
LOAD = "125 145 1,2,3,4"                         # G31's: 125 fps, 145 B, all four senders
READS = ("6s", "13s", "19s")                     # the runner's in-window driver reads
D_MIN = 0.10
ALPHA = 0.01
MIN_WINDOWS = 12
EXHAUSTIVE_MAX = 200_000
PERM_DRAWS, PERM_SEED = 20_000, 20261209
BOOT_DRAWS, BOOT_SEED = 10_000, 20261210
REPORT_REGS = ("0xc4c", "0xa0a", "0xa58", "0xa5c")


# ---- the plan ------------------------------------------------------------------------------
def plan_text(powers: str = POWERS) -> str:
    arm = {"A": f"P{LOW}", "B": f"P{HIGH}"}
    lines = ["# nodes: 1,2,3",
             "# J2 (predictions/J2.md): R1-R4 at J1's powers; two G31 windows with DIG free; then "
             f"16 windows at G31's load with the TP-Link's gain held at {LOW} (P{LOW}) or {HIGH} "
             f"(P{HIGH}), {' '.join(ORDER[i:i + 4] for i in range(0, 16, 4))}",
             f"R1 600 145 1 25 {powers}", "R2 600 145 2", "R3 600 145 3", "R4 600 145 4",
             f"{NATURAL} {LOAD}", f"{NATURAL} {LOAD}"]
    lines += [f"{arm[c]} {LOAD}" for c in ORDER]
    return "\n".join(lines) + "\n"


def pinned_value(label: str) -> int | None:
    """The gain a window's label holds (P<v>, v decimal), or None if DIG is free."""
    m = re.fullmatch(r"P(\d+)", label)
    return int(m.group(1)) if m else None


def scored_windows(text: str) -> list[tuple[str, int | None]]:
    """(tag, pin) for the natural and pinned windows, in plan order."""
    return [(js.tag_of(k, label, rate), pinned_value(label))
            for k, (label, rate) in enumerate(js.plan_windows(text))
            if label == NATURAL or pinned_value(label) is not None]


# ---- the effect and the verdict -------------------------------------------------------------
def _d(x: np.ndarray, high: np.ndarray) -> np.ndarray:
    """Pooled mean of the high-labelled windows minus that of the others, per row of `high`."""
    k = high.sum(axis=-1)
    return np.asarray((high * x).sum(axis=-1) / k - (~high * x).sum(axis=-1) / (x.size - k))


def effect(windows: list[tuple[str, int, float]]) -> dict[str, Any]:
    """windows: (session, pinned value, measure). d, its permutation p's and bootstrap interval."""
    sessions = sorted({s for s, _, _ in windows})
    x = np.array([m for _, _, m in windows], dtype=float)
    high = np.array([v == HIGH for _, v, _ in windows], dtype=bool)
    n_high, n_low = int(high.sum()), int((~high).sum())
    out: dict[str, Any] = {"n_low": n_low, "n_high": n_high, "d": math.nan, "p": math.nan,
                           "p_mirror": math.nan, "ci_lo": math.nan, "ci_hi": math.nan}
    if not n_high or not n_low:
        return out
    d_obs = float(_d(x, high))
    out["d"] = d_obs
    idx = {s: np.array([i for i, (t, _, _) in enumerate(windows) if t == s]) for s in sessions}
    k = {s: int(high[idx[s]].sum()) for s in sessions}
    total = math.prod(math.comb(len(idx[s]), k[s]) for s in sessions)
    if total <= EXHAUSTIVE_MAX:
        rows = []
        for pick in itertools.product(*(itertools.combinations(idx[s], k[s]) for s in sessions)):
            m = np.zeros(x.size, dtype=bool)
            for c in pick:
                m[list(c)] = True
            rows.append(m)
        ds = _d(x, np.array(rows))
        out["p"] = float(np.mean(ds >= d_obs - 1e-12))
        out["p_mirror"] = float(np.mean(ds <= d_obs + 1e-12))
        out["perm_kind"] = f"exhaustive {total}"
    else:
        rng = np.random.default_rng(PERM_SEED)
        m = np.zeros((PERM_DRAWS, x.size), dtype=bool)
        for s in sessions:
            order = rng.random((PERM_DRAWS, len(idx[s]))).argsort(axis=1)[:, :k[s]]
            m[np.arange(PERM_DRAWS)[:, None], idx[s][order]] = True
        ds = _d(x, m)
        out["p"] = float((np.sum(ds >= d_obs - 1e-12) + 1) / (PERM_DRAWS + 1))
        out["p_mirror"] = float((np.sum(ds <= d_obs + 1e-12) + 1) / (PERM_DRAWS + 1))
        out["perm_kind"] = f"{PERM_DRAWS} draws"
    rng = np.random.default_rng(BOOT_SEED)
    sums = {True: np.zeros(BOOT_DRAWS), False: np.zeros(BOOT_DRAWS)}
    for s in sessions:
        for arm in (True, False):
            cell = x[idx[s]][high[idx[s]] == arm]
            if cell.size:
                sums[arm] += cell[rng.integers(0, cell.size, (BOOT_DRAWS, cell.size))].sum(axis=1)
    lo, hi = np.percentile(sums[True] / n_high - sums[False] / n_low, [2.5, 97.5])
    out["ci_lo"], out["ci_hi"] = float(lo), float(hi)
    return out


def verdict(e: dict[str, Any]) -> str:
    if min(e["n_low"], e["n_high"]) < MIN_WINDOWS:
        return (f"no verdict: {e['n_low']} valid P{LOW} and {e['n_high']} valid P{HIGH} windows "
                f"(< {MIN_WINDOWS} at either)")
    if e["d"] >= D_MIN and e["p"] <= ALPHA:
        return "the gain sets the shift"
    if e["d"] <= -D_MIN and e["p_mirror"] <= ALPHA:
        return "reversed"
    if e["ci_hi"] < D_MIN:
        return "the gain does not set it"
    return "not decided"


VERDICT_WORDS = {
    "the gain sets the shift":
        f"the driver's gain setting, with the EDCCA threshold tied to it, sets the late-start "
        f"shift: held at {HIGH} the TP-Link defers more than held at {LOW}, the signals unchanged",
    "the gain does not set it":
        f"the driver's gain setting, with the EDCCA threshold tied to it, does not set the shift "
        f"(d below {D_MIN} at 95 %); the signal levels remain the candidate",
    "reversed":
        f"held at {HIGH} the TP-Link defers less than held at {LOW}: the setting matters, against "
        "J1's direction",
    "not decided": "neither the setting nor the signal levels is shown",
}


# ---- one session ---------------------------------------------------------------------------
def window_measure(st: dict[str, Any]) -> float:
    return st["deferred_b"] / st["waiting_b"] if st["waiting_b"] else math.nan


def drv_lines(path: Path) -> dict[str, list[dict[str, Any]]]:
    """drv_node4.jsonl's lines by tag, in file order."""
    out: dict[str, list[dict[str, Any]]] = {}
    if path.exists():
        for raw in path.read_text().splitlines():
            if raw.strip():
                line = json.loads(raw)
                out.setdefault(str(line["tag"]), []).append(line)
    return out


def _hex(v: Any) -> float:
    try:
        return float(int(str(v), 16))
    except ValueError:
        return math.nan


def _median(v: list[float]) -> float:
    return float(np.nanmedian(v)) if np.isfinite(v).any() else math.nan


def in_window(lines: list[dict[str, Any]], reg: str) -> list[float]:
    """A register's reads at 6, 13 and 19 s, in that order (NaN for a missing read)."""
    by = {str(ln.get("when")): ln for ln in lines}
    return [_hex(by[w].get("regs", {}).get(reg, "")) if w in by else math.nan for w in READS]


def rssi_mid(path: Path) -> dict[str, dict[int, float]]:
    """{tag: {Pi: dBm}} from rssi_node4.jsonl's mid-window lines."""
    out: dict[str, dict[int, float]] = {}
    if path.exists():
        for raw in path.read_text().splitlines():
            if not raw.strip():
                continue
            line = json.loads(raw)
            for ip, v in line.get("peers", {}).items():
                try:
                    dbm = float(v["rssi"])
                except (ValueError, KeyError, TypeError):    # "error: no reading"
                    dbm = math.nan
                out.setdefault(str(line["tag"]), {})[int(ip.rsplit(".", 1)[1])] = dbm
    return out


def join_problems(session: Path, meta: dict[str, Any]) -> list[str]:
    """Why the session's one join makes every window invalid; empty if it does not."""
    if not meta:
        return ["no join record"]
    bad = []
    if str(meta.get("bssid", "")).startswith(js.OWN_CELL):
        bad.append(f"join in its own cell {meta.get('bssid')}")
    if not str(meta.get("rate_ctl", "")).startswith(js.RATE_CTL):
        bad.append(f"join rate_ctl {meta.get('rate_ctl')}")
    if sorted(meta.get("peers_reachable", [])) != [1, 2, 3]:
        bad.append(f"join peers {meta.get('peers_reachable')}")
    if float(meta.get("t_done", math.inf)) >= js.session_start(session):
        bad.append("join not done before the first window opened")
    return bad


def window_problems(session: Path, tag: str, pin: int | None, st: dict[str, Any],
                    meta: dict[str, Any], gains: list[float]) -> list[str]:
    """Why one window is invalid; empty if it is valid."""
    bad = []
    if pin is not None and gains != [float(pin)] * len(READS):
        bad.append(f"gain reads {gains} (pin {pin})")
    for s, sent in st["sent"].items():
        if sent < js.SENT_SHARE * 125 * (js.MEASURE_S - 3):
            bad.append(f"node {s} sent {sent}")
    dirs = hs.node_dirs(session)
    for s in (1, 2, 3, 4):
        ctr = js._json(dirs[s] / f"ctr_node{s}_{tag}.json")
        if not ctr:
            bad.append(f"node {s} has no ctr record")
            continue
        if {ctr.get("throttled_before"), ctr.get("throttled_after")} != {"0x0"}:
            bad.append(f"node {s} throttled")
        if s == js.TPLINK:
            if not ctr.get("boot_before") == ctr.get("boot_after") == meta.get("boot"):
                bad.append("node 4 boot changed")
            rate = str(ctr.get("rate_ctl", ""))
            if ctr.get("bssid") != meta.get("bssid") or not rate.startswith(js.RATE_CTL):
                bad.append(f"node 4 cell/rate {ctr.get('bssid')} {rate}")
    if st["map_sd_max_us"] > ho.MAP_SD_MAX_US:
        bad.append(f"clock map SD {st['map_sd_max_us']:.1f} µs")
    if st["waiting_b"] < js.MIN_WAITING:
        bad.append(f"{st['waiting_b']} waiting cases")
    return bad


def score_session(session: Path, plan: str) -> list[dict[str, Any]]:
    """One row per natural or pinned window: its measure, validity and the reported readouts."""
    copy = session / PLAN.name
    if copy.exists() and copy.read_text() != plan:
        raise ValueError(f"{session}: its plan copy is not the registered plan")
    node4 = hs.node_dirs(session)[js.TPLINK]
    drv = drv_lines(node4 / "drv_node4.jsonl")
    rssi = rssi_mid(node4 / "rssi_node4.jsonl")
    meta = js.join_meta(session, 0)
    session_bad = join_problems(session, meta)
    losses: dict[str, dict[int, float]] = {}
    for label in (NATURAL, f"P{LOW}", f"P{HIGH}"):
        losses.update(ho.window_losses(session, label))
    rows = []
    for tag, pin in scored_windows(plan):
        st = js.window_state(session, tag)
        lines = drv.get(tag, [])
        gains = in_window(lines, "0xc50")
        bad = session_bad + window_problems(session, tag, pin, st, meta, gains)
        loss = losses.get(tag, {})
        complete = len(loss) == 4 and min(loss.values()) > 0
        rows.append({
            "session": session.name, "window": tag, "pin": "" if pin is None else pin,
            "valid": int(not bad), "problems": "; ".join(bad), "measure": window_measure(st),
            **{k: v for k, v in st.items() if k != "sent"},
            **{f"c50_{w}": g for w, g in zip(READS, gains, strict=True)},
            "pin_reads": sum(str(ln.get("when")) == "pin" for ln in lines),
            **{f"drv_{r}": _median(in_window(lines, r)) for r in REPORT_REGS},
            **{f"rssi_{p}": rssi.get(tag, {}).get(p, math.nan) for p in (1, 2, 3)},
            **{f"loss_{s}": loss.get(s, math.nan) for s in (1, 2, 3, 4)},
            "spread": max(loss.values()) / min(loss.values()) if complete else math.nan,
        })
    return rows


# ---- the verdict over sessions ---------------------------------------------------------------
def pinned(rows: list[dict[str, Any]]) -> list[tuple[str, int, float]]:
    """(session, value, measure) for the valid pinned windows."""
    return [(r["session"], int(r["pin"]), float(r["measure"]))
            for r in rows if r["valid"] and r["pin"] != ""]


def reported(rows: list[dict[str, Any]]) -> dict[str, Any]:
    """The readouts reported, not decided on: per value (and the natural windows) the mean, min and
    max of each over valid windows, the low-state windows, and per-session d."""
    cols = ["measure", "share_b", "gap_p10_us", "gap_p50_us", "same_slot_tp_b_per_1000",
            *(f"drv_{r}" for r in REPORT_REGS), "rssi_1", "rssi_2", "rssi_3",
            "loss_1", "loss_2", "loss_3", "loss_4", "spread", "c50_13s"]
    out: dict[str, Any] = {}
    for arm in ("", LOW, HIGH):
        sel = [r for r in rows if r["valid"] and r["pin"] == arm]
        name = f"P{arm}" if arm != "" else f"{NATURAL} (DIG free)"
        out[name] = {"windows": len(sel), "low_state": [f"{r['session']}/{r['window']}"
                                                         for r in sel if r["state"] == "low"]}
        for c in cols:
            v = np.array([float(r[c]) for r in sel], dtype=float)
            v = v[np.isfinite(v)]
            out[name][c] = ([round(float(v.mean()), 4), round(float(v.min()), 4),
                             round(float(v.max()), 4)] if v.size else None)
    per = {}
    for s in sorted({r["session"] for r in rows}):
        e = effect([w for w in pinned(rows) if w[0] == s])
        per[s] = {"d": e["d"], "n_low": e["n_low"], "n_high": e["n_high"]}
    out["per_session_d"] = per
    return out


def summary(rows: list[dict[str, Any]]) -> dict[str, Any]:
    e = effect(pinned(rows))
    v = verdict(e)
    return {"verdict": v, "words": VERDICT_WORDS.get(v, v), "effect": e,
            "invalid": {f"{r['session']}/{r['window']}": r["problems"]
                        for r in rows if not r["valid"]},
            "reported": reported(rows)}


def _write(path: Path, rows: list[dict[str, Any]], run: str) -> None:
    buf = io.StringIO()
    config = {"low": LOW, "high": HIGH, "order": ORDER, "d_min": D_MIN, "alpha": ALPHA,
              "min_windows": MIN_WINDOWS, "perm": [PERM_DRAWS, PERM_SEED, EXHAUSTIVE_MAX],
              "boot": [BOOT_DRAWS, BOOT_SEED], "min_waiting": js.MIN_WAITING,
              "sent_share": js.SENT_SHARE, "powers": POWERS}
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
    what.add_argument("--score", nargs="+", type=Path, metavar="SESSION")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if a.plan:
        PLAN.write_text(plan_text())
        print(PLAN.read_text(), end="")
        return
    if a.out is None:
        sys.exit("--score needs --out")
    plan = PLAN.read_text()
    rows = [r for s in a.score for r in score_session(s, plan)]
    _write(a.out, rows, " ".join(s.name for s in a.score))
    print(json.dumps(summary(rows), indent=1, default=str))
    print(f"{len(rows)} rows -> {a.out}")


if __name__ == "__main__":
    main()

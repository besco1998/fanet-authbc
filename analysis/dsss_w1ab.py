#!/usr/bin/env python3
"""W1ab: the TP-Link as node 4 on the Pi 3 B+, at the start timing T70 (option 2): a mechanism
check in fresh joins (Part A), then W1aa's session after a power tuning (Part B).

predictions/W1ab.md; docs/revision/2026-12-08_option2_plan.md §4; Stage B in docs/LOGBOOK.md
(2026-12-09). Every window of every plan here gives node 4 the timing T70 through the runner's
"# timing" lines (`hw/channel/run_window_plan_tplink_pi.sh`): Turbo EDCA off, the slot 0x51B at
0x14 (20 µs) and the BE word 0x508 at 0x0000a43c (AIFS 60 µs, ECWmin 4, ECWmax 10, TXOP 0). Stage
B measured the TP-Link's start after another station's frame at p50 91.7-93.7 µs at T70.

* **Part A** (`plan_a`, `score_a`): J1's plan (R1-R4, then six joins of two G31 windows each), all
  timed. Per window, the measures of `hw_timing.window_measures`; per join, J1's usability rules
  (`hw_join_state.join_problems`). Claims A1-A4 and the verdict PROCEED / STOP (`claims_a`).
* **Part B, the tuning** (`tune_plan`, `step`): W1aa's preflight (`dsss_w1aa.preflight`) read at
  W1m's 1.25x, plus the timing row; on a spread-only failure, W1m's 1 dB rule with its TP-Link
  clause (`dsss_w1m.next_powers`).
* **Part B, the long run** (`plan`, `score`): W1h's 52 windows, all timed; W1aa's scorer with the
  timing row added to the validity and reading (c)'s band moved to T70's predicted cycle. The gate
  is W1t's, on the run's own four G31 windows.

    python analysis/dsss_w1ab.py --plan-a [--out FILE]
    python analysis/dsss_w1ab.py --tune-plan [--powers P] [--out FILE]
    python analysis/dsss_w1ab.py --plan [--powers P] [--out FILE]
    python analysis/dsss_w1ab.py --score-a SESSION_DIR          -> exit 0 PROCEED, 3 STOP
    python analysis/dsss_w1ab.py --step DIR --powers P
        -> exit 0 TUNED, 4 RETRY, 5 ADJUST (prints POWERS=...), 3 STOP or NO-GO
    python analysis/dsss_w1ab.py --score SESSION_DIR --powers P -> exit 0 gate GO, 6 gate ABORT
"""
from __future__ import annotations

import argparse
import csv
import io
import math
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import dsss_w1aa as w1aa  # noqa: E402
import dsss_w1m as w1m  # noqa: E402
import hw_join_state as js  # noqa: E402
import hw_session as hs  # noqa: E402
import hw_timing as ht  # noqa: E402

from authbc.bench import provenance  # noqa: E402

w1t, w1g, w1d = w1aa.w1t, w1aa.w1g, w1aa.w1d
Powers = w1aa.Powers
PLANS = w1d.PLANS
PLAN_A = PLANS / "plan_w1ab_a.txt"
TUNE_PLAN = PLANS / "plan_w1ab_tune.txt"
PLAN = PLANS / "plan_w1ab.txt"
TPLINK = w1aa.TPLINK
START_POWERS = w1aa.REGISTERED_POWERS     # the layout's tuned powers: W1aa, J1, J2 and Stage B's
TARGET_US = 70                            # Mohamed's choice, 2026-12-09, after Stage B (post hoc)
OFFSET_US = 10                            # Stage B run 1: round(52.93 - 43)
TIMING = (ht.SLOT_20, ht.be_word(TARGET_US - OFFSET_US))      # (0x14, 0x0000a43c)
# Part A's claims, every threshold from Stage B's T70 windows (91.7-93.7 µs, share_b 0-0.006,
# same-slot against pi-A and pi-B 0.025-0.043)
P50_US, P50_TOL = 93.0, 6.0               # A2: the TP-Link's start-after p50
OUTSIDE_MAX = 1                           # A2: at most one usable window outside
SHARE_B_MAX = 0.15                        # A3: the plan's, against J1's default state 0.66-0.94
SAME_MAX = 0.10                           # A3: same-slot share against pi-A and against pi-B
SAME_AGAINST = (1, 2)                     # the Pi 3 B's same-slot cases are never timed: unresolved
# A4: the plan's join-state test on the per-join deferral share 1 - share_b. Stage B's T70: 0.994-1;
# 1.05 is a join with ~5 % same-slot re-sends against ~0 elsewhere (J1's three untimed sessions:
# 1.94-3.87x)
DEFER_RATIO_MAX = 1.05
MIN_JOINS = 5                             # Part A valid with at least 5 of its 6 joins usable
CYCLE_US = (2097, 2137)                   # reading (c): B1b's 2099.9 µs + 17 µs of AIFS, ± 20
ATTEMPTS = 3                              # K: long runs at the tuned powers, each a fresh join
EXIT_A = {"PROCEED": 0, "STOP": 3}
EXIT_STEP = {"TUNED": 0, "RETRY": 4, "ADJUST": 5, "STOP": 3, "NO-GO": 3}
A_HEADER = ["# nodes: 1,2,3",
            "# W1ab Part A (predictions/W1ab.md): J1's plan, every window at node 4's timing T70"
            " (run_window_plan_tplink_pi.sh); each rejoin is J J, node 4 rejoining in the first"]
TUNE_HEADER = ["# nodes: 1,2,3",
               "# W1ab tuning step (predictions/W1ab.md): W1aa's preflight windows, every window at"
               " node 4's timing T70 (run_window_plan_tplink_pi.sh)"]
RUN_HEADER = ["# nodes: 1,2,3",
              "# W1ab long run (predictions/W1ab.md): W1h's 52 windows verbatim, every window at"
              " node 4's timing T70 (run_window_plan_tplink_pi.sh); the powers set before the first"
              " window hold until the revert"]


# ------------------------------------------------------------------------------------- plans
def _windows(lines: list[str]) -> list[str]:
    return [ln for ln in lines if ln.strip() and not ln.startswith("#")]


def _timed(header: list[str], windows: list[str]) -> list[str]:
    """The header, then T70 for every label in order of first use (a rejoin has none), then the
    windows. Every label timed means no untimed window ever follows a timed one."""
    labels = dict.fromkeys(ln.split()[0] for ln in windows if ln.split()[0] != js.REJOIN)
    return header + [ht.timing_line(lab, *TIMING) for lab in labels] + windows


def plan_a() -> list[str]:
    return _timed(A_HEADER, _windows(js.plan_text(w1m.format_powers(START_POWERS)).splitlines()))


def tune_plan(powers: Powers = START_POWERS) -> list[str]:
    return _timed(TUNE_HEADER, _windows(w1aa.tune_plan(powers)))


def plan(powers: Powers = START_POWERS) -> list[str]:
    return _timed(RUN_HEADER, _windows(w1aa.plan(powers)))


def text_of(lines: list[str]) -> str:
    return "\n".join(lines) + "\n"


def check_copy(session: Path, name: str, lines: list[str]) -> None:
    """A session's plan copy must be the plan generated for it (W1aa's s2 ran a stale plan)."""
    copy = session / name
    if copy.exists() and copy.read_text() != text_of(lines):
        raise ValueError(f"{session}: {name} is not the plan generated for these powers")


# ----------------------------------------------------------------------------- the timing row
def timing_row(session: Path, lines: list[str]) -> dict:
    """In every window, node 4's reads of 0x51B, 0x508 and Turbo EDCA equal T70 (A1; validity)."""
    reads = js.drv_reads(hs.node_dirs(session)[TPLINK] / "drv_node4.jsonl")
    tags = [tag for tag, label, _ in ht.plan_rows(text_of(lines)) if label != js.REJOIN]
    bad = [tag for tag in tags if ht.reads_match(reads.get(tag, {}), TIMING) is not True]
    return w1t._row("node 4's timing read back in every window (A1)",
                    f"slot 0x{TIMING[0]:02x}, BE 0x{TIMING[1]:08x}, Turbo EDCA off",
                    f"{len(tags) - len(bad)}/{len(tags)}"
                    + (f" not: {' '.join(bad)}" if bad else ""),
                    bool(tags) and not bad)


# ---------------------------------------------------------------------------------- Part A
def _num(x: object) -> float:
    return float(x) if isinstance(x, (int, float)) else math.nan


def joins_a(session: Path, text: str) -> list[dict[str, Any]]:
    """Per join: its two G31 windows, J1's usability, and the TP-Link's pooled start-after p50."""
    cell = js.join_meta(session, 0).get("bssid", "")
    out = []
    for n, probes in enumerate(js.join_blocks(text)):
        states = [js.window_state(session, tag) for _, tag in probes]
        problems = js.join_problems(session, n, probes, states, cell)
        tags = [tag for _, tag in probes]
        out.append({"join": n, "windows": " ".join(tags), "usable": not problems,
                    "problems": "; ".join(problems),
                    "tp_p50": round(ht.pooled_tp_p50(session, tags), 1)})
    return out


def window_a3(w: dict[str, Any]) -> bool:
    """A3 in one window: pi-B's re-send share and the same-slot shares against pi-A and pi-B,
    each over enough cases to be read (J1's 60 waiting, Stage B's 50 both-waiting)."""
    ok = _num(w["waiting_b"]) >= js.MIN_WAITING and _num(w["share_b"]) <= SHARE_B_MAX
    for y in SAME_AGAINST:
        both, same = _num(w[f"both{y}"]), _num(w[f"same{y}"])
        ok = ok and both >= ht.MIN_BOTH and same / both <= SAME_MAX
    return ok


def deferral(windows: list[dict[str, Any]], join: int) -> float:
    """1 - pi-B's re-send share, pooled over one join's G31 windows; NaN under J1's 60 cases."""
    mine = [w for w in windows if w["label"] == js.PROBE and w["join"] == join]
    waiting = sum(_num(w["waiting_b"]) for w in mine)
    same = sum(_num(w["same_b"]) for w in mine)
    return 1 - same / waiting if waiting >= js.MIN_WAITING else math.nan


def claims_a(windows: list[dict[str, Any]], joins: list[dict[str, Any]],
             means: dict[int, float]) -> tuple[list[dict], str]:
    """A1-A4, the readings, and the verdict: PROCEED to Part B only if A1 held, Part A is valid
    and A3 held."""
    usable = [j for j in joins if j["usable"]]
    probe = [w for w in windows if w["label"] == js.PROBE and joins[w["join"]]["usable"]]
    a1 = all(w["reads_ok"] is True for w in windows)
    valid = len(usable) >= MIN_JOINS
    lo, hi = P50_US - P50_TOL, P50_US + P50_TOL
    outside = [w["window"] for w in probe if not lo <= _num(w["sa4_p50"]) <= hi]
    a3_bad = [w["window"] for w in probe if not window_a3(w)]
    defer = [d for d in (deferral(windows, j["join"]) for j in usable) if math.isfinite(d)]
    ratio = max(defer) / min(defer) if len(defer) == len(usable) and min(defer, default=0) > 0 \
        else math.nan
    p50s = [j["tp_p50"] for j in usable]
    span = max(p50s) - min(p50s) if p50s else math.nan

    a3 = bool(probe) and not a3_bad

    def scored(row: dict) -> dict:
        return row if valid else row | {"held": f"void (Part A): {row['held']}"}

    rows = [w1t._row("Part A", "valid" if valid else "VOID", f"{len(usable)}/{len(joins)} joins",
                     valid, band_lo=MIN_JOINS, windows=len(probe)),
            w1t._row("node 4's timing in every window (A1)", "all windows",
                     f"{sum(w['reads_ok'] is True for w in windows)}/{len(windows)}", a1),
            scored(w1t._row("TP-Link start-after p50 within 93 ± 6 µs (A2)", "usable G31 windows",
                            f"{len(probe) - len(outside)}/{len(probe)}"
                            + (f" not: {' '.join(outside)}" if outside else ""),
                            bool(probe) and len(outside) <= OUTSIDE_MAX, band_lo=lo, band_hi=hi)),
            scored(w1t._row("pi-B's re-send share <= 0.15, same slot vs pi-A and pi-B <= 0.10 (A3)",
                            "every usable G31 window",
                            f"{len(probe) - len(a3_bad)}/{len(probe)}"
                            + (f" not: {' '.join(a3_bad)}" if a3_bad else ""), a3)),
            scored(w1t._row("per-join deferral share 1 - share_b, max/min <= 1.05 (A4)",
                            "usable joins", " ".join(f"{d:.4f}" for d in defer)
                            + (f" ratio {ratio:.4f}" if math.isfinite(ratio) else ""),
                            math.isfinite(ratio) and ratio <= DEFER_RATIO_MAX,
                            band_hi=DEFER_RATIO_MAX))]
    r4 = [w["cycle_us"] for w in windows if w["label"] == "R4" and w["cycle_us"] != ""]
    spread = max(means.values()) / min(means.values()) if means else math.nan
    rows += [w1t._row("TP-Link rate check (reading c, first look)", "R4",
                      " | ".join(f"{c:.1f}" for c in r4), False,
                      band_lo=CYCLE_US[0], band_hi=CYCLE_US[1]) | {"held": "reported"},
             w1t._row("G31 loss per sender, all twelve windows pooled (reported)", "G31",
                      " ".join(f"{s}:{100 * v:.2f}%" for s, v in sorted(means.items()))
                      + f" spread {spread:.3f}", False) | {"held": "reported"},
             w1t._row("TP-Link start-after p50 per join, its span (reported)", "usable joins",
                      " ".join(f"{x:.1f}" for x in p50s)
                      + (f" span {span:.1f}" if math.isfinite(span) else ""), False)
             | {"held": "reported"}]
    go = a1 and valid and a3
    why = ("" if go else " (the timing drifted: a Failure Report)" if not a1
           else " (Part A void)" if not valid else " (A3 failed)")
    return rows, ("PROCEED" if go else "STOP") + why


def score_a(session: Path) -> tuple[list[dict], list[dict], list[dict]]:
    """Part A's windows (each with its join), its joins, then its claim rows and verdict."""
    lines = plan_a()
    check_copy(session, PLAN_A.name, lines)
    text = text_of(lines)
    joins = joins_a(session, text)
    join_of = {tag: n for n, probes in enumerate(js.join_blocks(text)) for _, tag in probes}
    windows = [w | {"join": join_of.get(w["window"], "")} for w in ht.score_session(session, text)]
    rows, verdict = claims_a(windows, joins, w1g.sender_means(session, js.PROBE))
    return windows, joins, rows + [w1t._row("verdict", verdict, "", verdict == "PROCEED")]


# ---------------------------------------------------------------------------------- Part B
def step(folder: Path, powers: Powers) -> tuple[str, dict[int, int | None], list[dict]]:
    """One tuning step: W1aa's preflight at 1.25x plus the timing row, then W1m's rule."""
    lines = tune_plan(powers)
    check_copy(folder, TUNE_PLAN.name, lines)
    rows, _ = w1aa.preflight(folder, powers, w1m.TUNE_TARGET)
    rows.append(timing_row(folder, lines) | {"check": 3})
    verdict = w1aa.decide(rows)
    if verdict == "GO":
        return "TUNED", dict(powers), rows
    if verdict in ("RETRY", "NO-GO"):
        return verdict, dict(powers), rows
    new, action = w1m.next_powers(w1g.sender_means(folder, w1aa.GATE_LABEL), powers)
    return ("STOP" if action.startswith("STOP") else "ADJUST"), new, rows + [
        w1t._row(action, w1m.format_powers(new), "", not action.startswith("STOP"), check="tune")]


def _w1ab(row: dict) -> dict:
    """W1aa's rows under W1ab's names; reading (b) is reported with no prediction here."""
    row = row | {"what": str(row["what"]).replace("W1aa-", "W1ab-")}
    if str(row["what"]).startswith("capture pair"):
        row |= {"predicted": "", "held": "reported"}
    return row


def score(session: Path, powers: Powers) -> tuple[list[dict], list[dict]]:
    """W1aa's score with the timing row in the validity and reading (c) at T70's band."""
    lines = plan(powers)
    check_copy(session, PLAN.name, lines)
    windows, rows = w1aa.score(session, powers, extra_setup=(timing_row(session, lines),),
                               cycle_band=CYCLE_US)
    return windows, [_w1ab(r) for r in rows]


# ----------------------------------------------------------------------------------- output
def _write(path: Path, rows: list[dict], run: str) -> None:
    buf = io.StringIO()
    config = {"timing": [TIMING[0], TIMING[1]], "target_us": TARGET_US, "offset_us": OFFSET_US,
              "p50_us": P50_US, "p50_tol": P50_TOL, "outside_max": OUTSIDE_MAX,
              "share_b_max": SHARE_B_MAX, "same_max": SAME_MAX, "same_against": SAME_AGAINST,
              "defer_ratio_max": DEFER_RATIO_MAX, "min_joins": MIN_JOINS,
              "min_waiting": js.MIN_WAITING,
              "min_both": ht.MIN_BOTH, "cut_us": ht.CUT_US, "same_us": ht.SAME_US,
              "cycle_us": CYCLE_US, "tune_target": w1m.TUNE_TARGET, "max_steps": w1m.MAX_STEPS,
              "attempts": ATTEMPTS, "start_powers": START_POWERS,
              "spread_max": w1aa.SPREAD_MAX}
    for k, v in {**provenance.env_block(), "run": run,
                 "config_hash": provenance.config_hash(config)}.items():
        buf.write(f"# {k}={v}\n")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    w = csv.DictWriter(buf, fieldnames=fields, restval="", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(buf.getvalue())


def _print(rows: list[dict]) -> None:
    for r in rows:
        print("  " + "  ".join(f"{k}={v}" for k, v in r.items() if v != ""))


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--plan-a", action="store_true")
    what.add_argument("--tune-plan", action="store_true")
    what.add_argument("--plan", action="store_true")
    what.add_argument("--score-a", type=Path, metavar="SESSION_DIR")
    what.add_argument("--step", type=Path, metavar="PREFLIGHT_DIR")
    what.add_argument("--score", type=Path, metavar="SESSION_DIR")
    ap.add_argument("--powers", metavar="1:600,2:auto,3:900,4:auto")
    ap.add_argument("--out", type=Path, help="where a plan is written (default: tracked)")
    args = ap.parse_args()
    powers = w1m.parse_powers(args.powers) if args.powers else dict(START_POWERS)
    try:
        w1aa.check_powers(powers)
    except ValueError as e:
        ap.error(str(e))
    if args.plan_a or args.tune_plan or args.plan:
        lines, default = ((plan_a(), PLAN_A) if args.plan_a else (tune_plan(powers), TUNE_PLAN)
                          if args.tune_plan else (plan(powers), PLAN))
        w1t._write_plan(lines, args.out or default)
        return
    if args.score_a is not None:
        sys.exit(_run_score_a(args.score_a))
    if args.step is not None:
        sys.exit(_run_step(args.step, powers))
    sys.exit(_run_score(args.score, powers))


def _run_score_a(session: Path) -> int:
    windows, joins, rows = score_a(session)
    _write(w1d.HW / f"{session.name}_windows.csv", windows, "w1ab_a_windows")
    _write(w1d.RAW / f"w1ab_a_{session.name}.csv", joins + rows, "w1ab_a")
    _print(joins + rows)
    verdict = str(rows[-1]["group"])
    print(verdict)
    return EXIT_A[verdict.split()[0]]


def _run_step(folder: Path, powers: Powers) -> int:
    verdict, new, rows = step(folder, powers)
    _write(folder / "tune.csv", rows, "w1ab_tune")
    for r in rows:
        print(f"  [{r['check']}] {'ok ' if r['held'] else 'NO '} {r['what']} | {r['group']} | "
              f"{r['measured']} {('| ' + str(r['note'])) if r.get('note') else ''}")
    print(f"{verdict} POWERS={w1m.format_powers(new)} SPREAD={w1aa.spread_of(rows)}")
    return EXIT_STEP[verdict]


def _run_score(session: Path, powers: Powers) -> int:
    windows, rows = score(session, powers)
    _write(w1d.HW / f"{session.name}_windows.csv", windows, "w1ab_windows")
    _write(w1d.RAW / f"w1ab_{session.name}.csv", rows, "w1ab")
    _print(rows)
    return 0 if rows[0]["held"] is True else 6


if __name__ == "__main__":
    main()

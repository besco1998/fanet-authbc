#!/usr/bin/env python3
"""W1ad: W1ac's session again, with node 4's timing T70 and the start powers fixed before any
window.

predictions/W1ad.md; the plan is docs/revision/2026-12-09_W1ad_HS2_plan.md §4. W1ac
(predictions/W1ac.md) was valid at ratio 3.2806, but two of its settings were chosen after losses
had been seen: T70 after Stage B, and its start powers after W1ab's tuning. W1ad fixes both in its
registration, so the four-radio ratio with T70 gets an out-of-sample check. Everything else is
W1ac's, unchanged: the live stop and the departure rule, W1m's tuning at 1.25x (six steps), W1h's
52 windows, W1t's gate (1.5x), K = 3 long runs, W1ac's validity with the timing row, and W1f's
predictions for rows 1-5. Two things are new:

* **the start powers** are W1ac's session powers `1:800,2:auto,3:auto,4:auto`;
* **W1ad-6** asks the ratio to repeat W1ac's 3.2806 within +-5 % (3.117-3.445), in place of W1ac's
  row against W1j's 3.280. A pooled ratio over the valid four-radio sessions is reported.

`dsss_w1ac` checks its own plan copy by name inside its step and score, so those two functions are
restated here over the same parts (`_step`, `_score`), with W1ad's plans; `dsss_w1ac` is unchanged.

    python analysis/dsss_w1ad.py --tune-plan [--powers P] [--out FILE]
    python analysis/dsss_w1ad.py --plan [--powers P] [--out FILE]
    python analysis/dsss_w1ad.py --step DIR --powers P
        -> exit 0 TUNED, 4 RETRY, 5 ADJUST (prints POWERS=...), 3 STOP or NO-GO
    python analysis/dsss_w1ad.py --score SESSION_DIR --powers P
        -> exit 0 gate GO, 6 gate ABORT, 7 STOPPED (node 4 left the cell)
"""
from __future__ import annotations

import argparse
import csv
import io
import statistics as st
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import dsss_w1aa as w1aa  # noqa: E402
import dsss_w1ab as ab  # noqa: E402
import dsss_w1ac as ac  # noqa: E402
import dsss_w1m as w1m  # noqa: E402

from authbc.bench import provenance  # noqa: E402

w1t, w1f, w1d = w1aa.w1t, w1aa.w1f, w1aa.w1d
Powers = w1aa.Powers
TUNE_PLAN = w1d.PLANS / "plan_w1ad_tune.txt"
PLAN = w1d.PLANS / "plan_w1ad.txt"
START_POWERS: Powers = {1: 800, 2: None, 3: None, 4: None}   # W1ac's session powers, fixed here
ATTEMPTS = ac.ATTEMPTS
EXIT_STEP = ac.EXIT_STEP
EXIT_SCORE = ac.EXIT_SCORE
W1AC_RATIO = 3.2806                      # W1ac's measured ratio (predictions/W1ac.md, Outcome)
REPEAT_TOL = w1t.REPEAT_TOL              # +-5 %, as W1m-6 ... W1ac-6, not widened
TUNE_HEADER = ["# nodes: 1,2,3", ac.WATCH,
               "# W1ad tuning step (predictions/W1ad.md): W1ac's tuning windows, every window at"
               " node 4's timing T70; node 4 watched (the live stop)"]
RUN_HEADER = ["# nodes: 1,2,3", ac.WATCH,
              "# W1ad long run (predictions/W1ad.md): W1h's 52 windows verbatim, every window at"
              " node 4's timing T70; node 4 watched (the live stop); the powers set before the"
              " first window hold until the revert"]
# The valid four-radio sessions before W1ad, each checked valid in its own file (W1n s1 is void).
EARLIER = {"W1j": w1d.RAW / "w1i_w1j_2026-11-06_run.csv",
           "W1k": w1d.RAW / "w1i_w1k_2026-11-06_run.csv",
           "W1n-s2": w1d.RAW / "w1i_w1n_2026-11-08_s2_run.csv",
           "W1ac": w1d.RAW / "w1ac_w1ac_2026-12-09_run1.csv"}


# ------------------------------------------------------------------------------------- plans
def tune_plan(powers: Powers = START_POWERS) -> list[str]:
    return ab._timed(TUNE_HEADER, ab._windows(w1aa.tune_plan(powers)))


def plan(powers: Powers = START_POWERS) -> list[str]:
    return ab._timed(RUN_HEADER, ab._windows(w1aa.plan(powers)))


# ------------------------------------------------------------------------- W1ad-6, pooled
def repeat_band() -> tuple[float, float]:
    return round(W1AC_RATIO * (1 - REPEAT_TOL), 3), round(W1AC_RATIO * (1 + REPEAT_TOL), 3)


def repeatability(ratio: dict, valid: bool) -> dict:
    """W1ad-6: the ratio within +-5 % of W1ac's 3.2806; void with the session, as every scored
    row."""
    lo, hi = repeat_band()
    got = ratio["measured"]
    held: object = (lo <= got <= hi) if got != "" else "not determined"
    if not valid:
        held = f"void (session): {held}"
    return {"what": "repeatability (W1ad-6)", "group": f"ratio vs W1ac's {W1AC_RATIO}",
            "measured": got, "predicted": W1AC_RATIO, "band_lo": lo, "band_hi": hi,
            "held": held, "windows": ""}


def _ratio_of(path: Path) -> float:
    """A committed session's ratio, refused unless that file's own session row says valid."""
    with path.open(encoding="utf-8") as fh:
        rows = list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))
    session = next(r for r in rows if r["what"] == "session")
    if session["group"] != "valid" or session["held"] != "True":
        raise ValueError(f"{path.name}: not a valid session ({session['group']})")
    return float(next(r for r in rows if r["what"] == "ratio")["measured"])


def earlier_ratios() -> dict[str, float]:
    return {name: _ratio_of(path) for name, path in EARLIER.items()}


def pooled_row(this: object, valid: bool) -> dict:
    """Reported, never scored: the mean ratio over the valid four-radio sessions, with W1ad's only
    if its session is valid (a void session's ratio is never quoted as measured)."""
    vals = earlier_ratios()
    why = ""
    if not valid:
        why = "; W1ad void: not pooled"
    elif this == "":
        why = "; W1ad's ratio not determined: not pooled"
    else:
        vals["W1ad"] = float(str(this))
    v = list(vals.values())
    note = (f"{', '.join(vals)}: SD {st.stdev(v):.4f}, range {min(v):.4f}-{max(v):.4f}{why}")
    return w1t._row("pooled ratio (reported)", "valid four-radio sessions", round(st.mean(v), 4),
                    False, windows=len(v), note=note) | {"held": "reported"}


# ------------------------------------------------------------------------- step and score
def _step(folder: Path, powers: Powers, lines: list[str],
          name: str) -> tuple[str, Powers, list[dict]]:
    """W1ac's step (`dsss_w1ac.step_verdict`) on the plan `lines`, whose copy is `name`."""
    ab.check_copy(folder, name, lines)
    dep = ac.departure(folder)
    if dep is not None:
        return "RETRY", dict(powers), [ac.departure_row(dep) | {"check": "d"}]
    rows, _ = w1aa.preflight(folder, powers, w1m.TUNE_TARGET)
    rows.append(ab.timing_row(folder, lines) | {"check": 3})
    verdict = w1aa.decide(rows)
    tail = [ac.departure_row(None) | {"check": "d"}]
    if verdict == "GO":
        return "TUNED", dict(powers), rows + tail
    if verdict in ("RETRY", "NO-GO"):
        return verdict, dict(powers), rows + tail
    new, action = w1m.next_powers(w1aa.w1g.sender_means(folder, w1aa.GATE_LABEL), powers)
    return ("STOP" if action.startswith("STOP") else "ADJUST"), new, rows + [
        w1t._row(action, w1m.format_powers(new), "", not action.startswith("STOP"),
                 check="tune")] + tail


def step_verdict(folder: Path, powers: Powers) -> tuple[str, Powers, list[dict]]:
    return _step(folder, powers, tune_plan(powers), TUNE_PLAN.name)


def _w1ad(row: dict) -> dict:
    row = ac._w1ac(row)
    return row | {"what": str(row["what"]).replace("W1ac-", "W1ad-")}


def _score(session: Path, powers: Powers, lines: list[str],
           name: str) -> tuple[list[dict], list[dict]]:
    """W1ac's score (`dsss_w1ac.score_rows`) on the plan `lines`, whose copy is `name`; W1ad-6 in
    place of the repeatability row against W1j, and the pooled ratio after it."""
    ab.check_copy(session, name, lines)
    dep = ac.departure(session)
    if dep is not None:
        return w1aa.window_rows(session), [
            w1t._row("verdict (void: node 4 left the cell, the next run follows)", "STOPPED",
                     dep["window"], False),
            ac.departure_row(dep)]
    windows, rows = w1aa.score(session, powers, extra_setup=(ab.timing_row(session, lines),),
                               cycle_band=ab.CYCLE_US)
    rows = [_w1ad(r) for r in rows]
    valid = next(r for r in rows if r["what"] == "session")["group"] == "valid"
    ratio = next(r for r in rows if r["what"] == "ratio")
    i = next(k for k, r in enumerate(rows) if str(r["what"]).startswith("repeatability"))
    rows[i:i + 1] = [repeatability(ratio, valid), pooled_row(ratio["measured"], valid)]
    return windows, rows + [ac.departure_row(None)]


def score_rows(session: Path, powers: Powers) -> tuple[list[dict], list[dict]]:
    return _score(session, powers, plan(powers), PLAN.name)


def exit_of(rows: list[dict]) -> int:
    return ac.exit_of(rows)


# ----------------------------------------------------------------------------------- output
def _write(path: Path, rows: list[dict], run: str) -> None:
    buf = io.StringIO()
    config = {"timing": [ab.TIMING[0], ab.TIMING[1]], "cycle_us": ab.CYCLE_US,
              "tune_target": w1m.TUNE_TARGET, "max_steps": w1m.MAX_STEPS,
              "attempts": ATTEMPTS, "start_powers": START_POWERS, "watch": ac.TPLINK,
              "own_cell": w1f.OWN_CELL, "spread_max": w1aa.SPREAD_MAX,
              "exit_score": EXIT_SCORE, "w1ac_ratio": W1AC_RATIO, "repeat_tol": REPEAT_TOL,
              "earlier": list(EARLIER)}
    for k, v in {**provenance.env_block(), "run": run,
                 "config_hash": provenance.config_hash(config)}.items():
        buf.write(f"# {k}={v}\n")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    w = csv.DictWriter(buf, fieldnames=fields, restval="", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(buf.getvalue())


def _run_step(folder: Path, powers: Powers) -> int:
    verdict, new, rows = step_verdict(folder, powers)
    _write(folder / "tune.csv", rows, "w1ad_tune")
    for r in rows:
        print(f"  [{r['check']}] {'ok ' if r['held'] else 'NO '} {r['what']} | {r['group']} | "
              f"{r['measured']} {('| ' + str(r['note'])) if r.get('note') else ''}")
    spread = "" if verdict == "RETRY" and rows[0]["check"] == "d" else w1aa.spread_of(rows)
    print(f"{verdict} POWERS={w1m.format_powers(new)} SPREAD={spread}")
    return EXIT_STEP[verdict]


def _run_score(session: Path, powers: Powers) -> int:
    windows, rows = score_rows(session, powers)
    _write(w1d.HW / f"{session.name}_windows.csv", windows, "w1ad_windows")
    _write(w1d.RAW / f"w1ad_{session.name}.csv", rows, "w1ad")
    for r in rows:
        print("  " + "  ".join(f"{k}={v}" for k, v in r.items() if v != ""))
    return exit_of(rows)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--tune-plan", action="store_true")
    what.add_argument("--plan", action="store_true")
    what.add_argument("--step", type=Path, metavar="STEP_DIR")
    what.add_argument("--score", type=Path, metavar="SESSION_DIR")
    ap.add_argument("--powers", metavar="1:800,2:auto,3:auto,4:auto")
    ap.add_argument("--out", type=Path, help="where a plan is written (default: tracked)")
    args = ap.parse_args()
    powers = w1m.parse_powers(args.powers) if args.powers else dict(START_POWERS)
    try:
        w1aa.check_powers(powers)
    except ValueError as e:
        ap.error(str(e))
    if args.tune_plan or args.plan:
        lines, default = (tune_plan(powers), TUNE_PLAN) if args.tune_plan else (plan(powers), PLAN)
        w1t._write_plan(lines, args.out or default)
        return
    if args.step is not None:
        sys.exit(_run_step(args.step, powers))
    sys.exit(_run_score(args.score, powers))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""W1ac: W1ab's session again at the start timing T70, with the live stop when node 4 (the TP-Link
on the Pi 3 B+) leaves the Pis' cell.

predictions/W1ac.md; W1ab's registration and outcome in predictions/W1ab.md. W1ab's long run read
gate GO and then went void: node 4 left the cell 10.3 s into window 27 and never came back. W1ac is
W1ab's Part B unchanged (T70 in every window, W1m's tuning at 1.25x, W1h's 52 windows, W1t's gate,
W1ab's validity with the timing row, W1f's predictions), except:

* **the live stop** (the kit): every plan carries "# watch: 4". Node 4 stops its windows and reverts
  when the BSSID its window record holds is empty or the driver's own cell
  (`run_window_plan_tplink_pi.sh left-cell`); each Pi stops when node 4 sent in the previous window
  and it received none of those frames (`chip_check.sh`'s third argument);
* **the departure rule** (`departure`): node 4 left the cell if a window record of its holds such a
  BSSID, or its log holds a LIVE STOP. In a tuning step that is a RETRY (the same P, not a step); in
  a long run the run is void whatever its gate (STOPPED, exit 7), and the next run at the same P
  follows, counted with the gate ABORTs in K = 3 (Mohamed, 2026-12-09);
* **the tuning starts at W1ab's tuned powers** (Mohamed, 2026-12-09, after W1ab: post hoc);
* **reading (d)**, reported: each step's and run's departure window and the minutes from the join
  to its opening.

    python analysis/dsss_w1ac.py --tune-plan [--powers P] [--out FILE]
    python analysis/dsss_w1ac.py --plan [--powers P] [--out FILE]
    python analysis/dsss_w1ac.py --step DIR --powers P
        -> exit 0 TUNED, 4 RETRY, 5 ADJUST (prints POWERS=...), 3 STOP or NO-GO
    python analysis/dsss_w1ac.py --score SESSION_DIR --powers P
        -> exit 0 gate GO, 6 gate ABORT, 7 STOPPED (node 4 left the cell)
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import re
import sys
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import dsss_w1aa as w1aa  # noqa: E402
import dsss_w1ab as ab  # noqa: E402
import dsss_w1m as w1m  # noqa: E402
import hw_join_state as js  # noqa: E402
import hw_session as hs  # noqa: E402

from authbc.bench import provenance  # noqa: E402

w1t, w1g, w1f, w1d = w1aa.w1t, w1aa.w1g, w1aa.w1f, w1aa.w1d
Powers = w1aa.Powers
TUNE_PLAN = w1d.PLANS / "plan_w1ac_tune.txt"
PLAN = w1d.PLANS / "plan_w1ac.txt"
TPLINK = w1aa.TPLINK
START_POWERS: Powers = {1: 700, 2: None, 3: 1400, 4: None}   # W1ab's TUNED (step 6, 1.217x)
WATCH = f"# watch: {TPLINK}"
ATTEMPTS = ab.ATTEMPTS                    # K = 3 long runs, departures and gate ABORTs together
EXIT_STEP = ab.EXIT_STEP
EXIT_SCORE = {"GO": 0, "ABORT": 6, "STOPPED": 7}
LIVE_STOP = re.compile(r"LIVE STOP after window (\S+): (.*?); node 4 runs no more windows")
START_LOG = re.compile(r"deadman armed: .*?\bstart=(\d+)")
TUNE_HEADER = ["# nodes: 1,2,3", WATCH,
               "# W1ac tuning step (predictions/W1ac.md): W1ab's tuning windows, every window at"
               " node 4's timing T70; node 4 watched (the live stop)"]
RUN_HEADER = ["# nodes: 1,2,3", WATCH,
              "# W1ac long run (predictions/W1ac.md): W1h's 52 windows verbatim, every window at"
              " node 4's timing T70; node 4 watched (the live stop); the powers set before the"
              " first window hold until the revert"]


# ------------------------------------------------------------------------------------- plans
def tune_plan(powers: Powers = START_POWERS) -> list[str]:
    return ab._timed(TUNE_HEADER, ab._windows(w1aa.tune_plan(powers)))


def plan(powers: Powers = START_POWERS) -> list[str]:
    return ab._timed(RUN_HEADER, ab._windows(w1aa.plan(powers)))


# --------------------------------------------------------------------------------- departure
def left_cell(bssid: str) -> str:
    """The runner's `left-cell` rule: the reason node 4 is out of the Pis' cell, or ""."""
    b = bssid.lower()
    if not b:
        return "no BSSID"
    return "the driver's own cell" if b.startswith(w1f.OWN_CELL) else ""


def _index(tag: str) -> int:
    return int(tag.split("_")[0])


def _minutes(d4: Path, tag: str, join: int) -> float | None:
    """From the join's end to the opening of window `tag` (30 s slots from the logged start)."""
    log = d4 / "session.log"
    meta = d4 / ("meta_node4_join.json" if join == 0 else f"meta_node4_join{join}.json")
    m = START_LOG.search(log.read_text()) if log.exists() else None
    if m is None or not meta.exists():
        return None
    t_done = float(json.loads(meta.read_text())["t_done"])
    return (int(m.group(1)) + _index(tag) * js.SLOT_S - t_done) / 60


def departure(session: Path) -> dict[str, Any] | None:
    """The first window after which node 4 was out of the Pis' cell, or None. From its window
    records (the BSSID each holds) and its log (a LIVE STOP); the earlier window wins."""
    d4 = hs.node_dirs(session).get(TPLINK)
    if d4 is None:
        return None
    found: list[dict[str, Any]] = []
    for p in sorted(d4.glob("ctr_node4_*.json"), key=lambda q: _index(q.name[len("ctr_node4_"):])):
        r = json.loads(p.read_text())
        why = left_cell(r["bssid"]) if "bssid" in r else ""
        if why:
            found.append({"window": r["tag"], "source": "record", "why": why,
                          "join": int(r.get("join", 0))})
            break
    log = d4 / "session.log"
    m = LIVE_STOP.search(log.read_text()) if log.exists() else None
    if m is not None:
        found.append({"window": m.group(1), "source": "log", "why": m.group(2), "join": 0})
    if not found:
        return None
    first = min(found, key=lambda f: (_index(f["window"]), f["source"] != "record"))
    return first | {"minutes": _minutes(d4, first["window"], first["join"])}


def departure_row(dep: dict[str, Any] | None) -> dict:
    """Reading (d), reported, never scored."""
    what = "node 4 left the cell (reading d)"
    if dep is None:
        return w1t._row(what, "none", "", False) | {"held": "reported"}
    minutes = "" if dep["minutes"] is None else round(dep["minutes"], 2)
    return w1t._row(what, dep["window"], minutes, False,
                    note=f"{dep['why']} ({dep['source']}); minutes from the join to the window's"
                    " opening") | {"held": "reported"}


# ------------------------------------------------------------------------- step and score
def step_verdict(folder: Path, powers: Powers) -> tuple[str, Powers, list[dict]]:
    """A departure is a RETRY; otherwise W1ab's step (W1aa's preflight at 1.25x, the timing row,
    W1m's rule), on W1ac's plan. Reading (d) last."""
    lines = tune_plan(powers)
    ab.check_copy(folder, TUNE_PLAN.name, lines)
    dep = departure(folder)
    if dep is not None:
        return "RETRY", dict(powers), [departure_row(dep) | {"check": "d"}]
    rows, _ = w1aa.preflight(folder, powers, w1m.TUNE_TARGET)
    rows.append(ab.timing_row(folder, lines) | {"check": 3})
    verdict = w1aa.decide(rows)
    tail = [departure_row(None) | {"check": "d"}]
    if verdict == "GO":
        return "TUNED", dict(powers), rows + tail
    if verdict in ("RETRY", "NO-GO"):
        return verdict, dict(powers), rows + tail
    new, action = w1m.next_powers(w1g.sender_means(folder, w1aa.GATE_LABEL), powers)
    return ("STOP" if action.startswith("STOP") else "ADJUST"), new, rows + [
        w1t._row(action, w1m.format_powers(new), "", not action.startswith("STOP"),
                 check="tune")] + tail


def _w1ac(row: dict) -> dict:
    row = ab._w1ab(row)
    return row | {"what": str(row["what"]).replace("W1ab-", "W1ac-")}


def score_rows(session: Path, powers: Powers) -> tuple[list[dict], list[dict]]:
    """The windows, then the rows. A departure: the verdict STOPPED and reading (d), nothing scored.
    Otherwise W1ab's score (the gate first), then reading (d)."""
    lines = plan(powers)
    ab.check_copy(session, PLAN.name, lines)
    dep = departure(session)
    if dep is not None:
        return w1aa.window_rows(session), [
            w1t._row("verdict (void: node 4 left the cell, the next run follows)", "STOPPED",
                     dep["window"], False),
            departure_row(dep)]
    windows, rows = w1aa.score(session, powers, extra_setup=(ab.timing_row(session, lines),),
                               cycle_band=ab.CYCLE_US)
    return windows, [_w1ac(r) for r in rows] + [departure_row(None)]


def exit_of(rows: list[dict]) -> int:
    if rows[0]["group"] == "STOPPED":
        return EXIT_SCORE["STOPPED"]
    return EXIT_SCORE["GO"] if rows[0]["held"] is True else EXIT_SCORE["ABORT"]


# ----------------------------------------------------------------------------------- output
def _write(path: Path, rows: list[dict], run: str) -> None:
    buf = io.StringIO()
    config = {"timing": [ab.TIMING[0], ab.TIMING[1]], "cycle_us": ab.CYCLE_US,
              "tune_target": w1m.TUNE_TARGET, "max_steps": w1m.MAX_STEPS,
              "attempts": ATTEMPTS, "start_powers": START_POWERS, "watch": TPLINK,
              "own_cell": w1f.OWN_CELL, "slot_s": js.SLOT_S, "spread_max": w1aa.SPREAD_MAX,
              "exit_score": EXIT_SCORE}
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
    _write(folder / "tune.csv", rows, "w1ac_tune")
    for r in rows:
        print(f"  [{r['check']}] {'ok ' if r['held'] else 'NO '} {r['what']} | {r['group']} | "
              f"{r['measured']} {('| ' + str(r['note'])) if r.get('note') else ''}")
    spread = "" if verdict == "RETRY" and rows[0]["check"] == "d" else w1aa.spread_of(rows)
    print(f"{verdict} POWERS={w1m.format_powers(new)} SPREAD={spread}")
    return EXIT_STEP[verdict]


def _run_score(session: Path, powers: Powers) -> int:
    windows, rows = score_rows(session, powers)
    _write(w1d.HW / f"{session.name}_windows.csv", windows, "w1ac_windows")
    _write(w1d.RAW / f"w1ac_{session.name}.csv", rows, "w1ac")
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
    ap.add_argument("--powers", metavar="1:700,2:auto,3:1400,4:auto")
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

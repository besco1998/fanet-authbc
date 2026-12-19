#!/usr/bin/env python3
"""The runs of U-W1 and U-T1 (predictions/UW1.md, predictions/UT1.md), as registered, through
`ns3/run_unified.py`'s cells and the audit twin.

* **U-W1:** each cell at its three node counts, its seeds from 1, traced (`--traceMac`). Every
  trace is classified by `unified_c1.diagnose` and deleted; results/raw/uw1_runs.csv keeps the
  three shares of every run.
* **U-T1:** the four (design, source) cells on their registered grids, seeds 1-200, one
  results/raw/ut1_<cell>_runs.csv each.

Both are resumable: a run already on file is not repeated.

    python ns3/run_uw1_ut1.py [--workers 12] [--list]
"""
from __future__ import annotations

import argparse
import csv
import sys
import tempfile
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "ns3"), str(REPO / "analysis"), str(REPO / "src")]

import run_unified as ru  # noqa: E402
import unified_c1  # noqa: E402
import ut1  # noqa: E402
import uw1  # noqa: E402

UW1_PATH = ru.RAW / "uw1_runs.csv"
UW1_FIELDS = ["cell", "standard", "n_nodes", "seed", "sim_time_s", "tx_frames", "delivered_frac",
              *uw1.PARTS]
Task = tuple[str, str, int, int]                    # campaign, cell, N, seed


def uw1_run(cell: str, n: int, seed: int) -> dict[str, str]:
    with tempfile.TemporaryDirectory() as td:
        row = ru.run_one(cell, n, seed, Path(td), ("--traceMac=1",))
        trace = Path(td) / f"{cell}_n{n}_s{seed}_mac.csv"
        diag = unified_c1.diagnose(*unified_c1.read_trace(trace))
    return {**{k: row[k] for k in UW1_FIELDS if k in row},
            **{k: f"{v:.8f}" for k, v in uw1.regroup(diag).items()}}


def do(task: Task) -> tuple[Task, dict[str, str]]:
    campaign, cell, n, seed = task
    if campaign == "uw1":
        return task, uw1_run(cell, n, seed)
    return task, ru.run_one(cell, n, seed, None, ())


def ut1_path(cell: str) -> Path:
    return ru.RAW / f"ut1_{cell.lower()}_runs.csv"


def tasks() -> list[Task]:
    """Every registered run, the costliest first (receptions ~ N² · rate)."""
    todo = [("uw1", c.name, n, s) for c, _eps, n in uw1.loads() for s in range(1, c.seeds + 1)]
    todo += [("ut1", d.cell(src), n, s) for d in ut1.DESIGNS for src in ut1.SOURCES
             for n in d.grid for s in range(1, ut1.SEEDS + 1)]
    return sorted(todo, key=lambda t: -(t[2] ** 2) * ru.CELLS[t[1]].fps)


def on_file() -> set[Task]:
    out = {("uw1", r["cell"], int(r["n_nodes"]), int(r["seed"])) for r in ru.read_runs(UW1_PATH)}
    for d in ut1.DESIGNS:
        for src in ut1.SOURCES:
            out |= {("ut1", r["cell"], int(r["n_nodes"]), int(r["seed"]))
                    for r in ru.read_runs(ut1_path(d.cell(src)))}
    return out


def append_uw1(row: dict[str, str]) -> None:
    new = not UW1_PATH.exists()
    with UW1_PATH.open("a", encoding="utf-8", newline="") as fh:
        if new:
            fh.write(ru._header("uw1_runs", {"cells": [str(c) for c in uw1.CELLS]}))
        w = csv.DictWriter(fh, fieldnames=UW1_FIELDS, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerow(row)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workers", type=int, default=12)
    ap.add_argument("--list", action="store_true", help="count the runs and stop")
    args = ap.parse_args()
    done = on_file()
    todo = [t for t in tasks() if t not in done]
    print(f"{len(done)} runs on file, {len(todo)} to do, {args.workers} at a time", flush=True)
    if args.list:
        return
    with ProcessPoolExecutor(args.workers) as pool:
        futures = [pool.submit(do, t) for t in todo]
        for k, fut in enumerate(as_completed(futures), 1):
            (campaign, cell, _n, _s), row = fut.result()
            if campaign == "uw1":
                append_uw1(row)
            else:
                ru.append_runs(ut1_path(cell), [row], f"ut1_{cell.lower()}")
            if k % 100 == 0 or k == len(futures):
                print(f"  {k}/{len(futures)} done", flush=True)


if __name__ == "__main__":
    main()

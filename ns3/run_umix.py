#!/usr/bin/env python3
"""U-MIX runs (predictions/UMIX.md): the mixed-swarm scenario `authbc-links-mixed.cc` (gate:
`ns3/verify_mixed_twin.py`). Per cell, a pilot of 5 seeds on seven node counts at ±5 % steps
around the registered root, then 30 seeds (1–30) on seven node counts by U-C2's rule around the
pilot's crossing (centre rounded, step max(1, round(2 % of the centre))), as U-G25H.

Each class keeps the designated source: a jitter of one of its own periods. The heavy count at N
is round(h·N). Raw runs: results/raw/umix_<cell>_runs.csv (with per-class delivery from the
scenario's per-node file); summary results/raw/umix_<cell>.csv with UG25's crossing rule
(`run_unified.summarise`). Resumable.

    python ns3/run_umix.py [workers] [cell ...]
"""
from __future__ import annotations

import csv
import io
import os
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "ns3"))
sys.path.insert(0, str(REPO / "analysis"))

import umix  # noqa: E402
from mixed_event import split  # noqa: E402
from ns3_paths import ns3_root  # noqa: E402
from run_unified import _header, one_period_ms, run_checked, summarise  # noqa: E402

from authbc.bench.stats import interpolated_crossing  # noqa: E402

RAW = REPO / "results" / "raw"
SIM_TIME = 20.0
FIELDS = ["cell", "standard", "share_heavy", "n_nodes", "n_heavy", "seed", "sim_time_s",
          "tx_frames", "rx_frames", "delivered_frac", "heavy_tx", "heavy_rx_copies",
          "heavy_delivered", "light_tx", "light_rx_copies", "light_delivered"]


def args_for(c: umix.MixCell, n: int, seed: int, prefix: Path) -> list[str]:
    nh, _ = split(n, c.share_heavy)
    a = [f"--nNodes={n}", f"--simTime={SIM_TIME}", f"--seed={seed}", f"--outPrefix={prefix}",
         f"--frameSize={umix.LIGHT[0]}", f"--framesPerSec={umix.LIGHT[1]!r}",
         f"--txJitterMs={one_period_ms(umix.LIGHT[1])!r}", "--perNode=1"]
    if nh > 0:
        a += [f"--nHeavy={nh}", f"--heavyFrameSize={umix.HEAVY[0]}",
              f"--heavyFramesPerSec={umix.HEAVY[1]!r}",
              f"--heavyJitterMs={one_period_ms(umix.HEAVY[1])!r}"]
    if c.standard == "80211b":
        a += ["--standard=80211b", "--dataMode=DsssRate1Mbps"]
    return a


def run_one(cell: str, n: int, seed: int) -> dict[str, str]:
    c = umix.CELLS[cell]
    exe = ns3_root() / "build" / "scratch" / "ns3.48-authbc-links-mixed-optimized"
    env = {**os.environ, "LD_LIBRARY_PATH": str(ns3_root() / "build" / "lib")}
    nh, _ = split(n, c.share_heavy)
    with tempfile.TemporaryDirectory() as td:
        prefix = Path(td) / f"{cell}_n{n}_s{seed}"
        run_checked([str(exe), *args_for(c, n, seed, prefix)], env)
        kv = dict(csv.reader(Path(f"{prefix}.csv").read_text().splitlines()[1:]))
        with open(f"{prefix}_nodes.csv", encoding="utf-8") as fh:
            nodes = list(csv.DictReader(fh))
    cls = {"heavy": [0, 0], "light": [0, 0]}
    for r in nodes:
        k = "heavy" if int(r["node"]) < nh else "light"
        cls[k][0] += int(r["tx_frames"])
        cls[k][1] += int(r["rx_copies"])
    out = {"cell": cell, "standard": c.standard, "share_heavy": repr(c.share_heavy),
           "n_nodes": str(n), "n_heavy": str(nh), "seed": str(seed), "sim_time_s": repr(SIM_TIME),
           "tx_frames": kv["tx_frames"], "rx_frames": kv["rx_frames"],
           "delivered_frac": kv["delivered_frac"]}
    for k, (tx, rx) in cls.items():
        out[f"{k}_tx"], out[f"{k}_rx_copies"] = str(tx), str(rx)
        out[f"{k}_delivered"] = f"{rx / (tx * (n - 1)):.6f}" if tx else ""
    return out


def _read(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))


def drive(cell: str, stem: str, ns: list[int], seeds: int, workers: int) -> list[dict[str, str]]:
    path = RAW / f"{stem}_runs.csv"
    done = {(int(r["n_nodes"]), int(r["seed"])) for r in _read(path)}
    todo = [(n, s) for n in ns for s in range(1, seeds + 1) if (n, s) not in done]
    print(f"{stem}: {len(done)} on file, {len(todo)} to do", flush=True)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futs = [pool.submit(run_one, cell, n, s) for n, s in todo]
        for k, f in enumerate(as_completed(futs), 1):
            row = f.result()
            new = not path.exists()
            with path.open("a", encoding="utf-8", newline="") as fh:
                if new:
                    fh.write(_header(f"{stem}_runs", {"cell": str(umix.CELLS[cell]),
                                                      "sim_time": SIM_TIME}))
                w = csv.DictWriter(fh, fieldnames=FIELDS, lineterminator="\n")
                if new:
                    w.writeheader()
                w.writerow(row)
            if k % 20 == 0 or k == len(futs):
                print(f"  {k}/{len(futs)}", flush=True)
    return [r for r in _read(path) if int(r["n_nodes"]) in ns]


def main() -> int:
    workers = int(sys.argv[1]) if len(sys.argv) > 1 else 4
    names = sys.argv[2:] or list(umix.CELLS)
    pred = {r["cell"]: r for r in umix.predict()}
    for name in names:
        c = umix.CELLS[name]
        level = round(1 - c.eps, 6)
        root = float(pred[name]["root_mixed_g25"])  # type: ignore[arg-type]
        step = max(1, round(root * 0.05))
        pilot_ns = [max(2, round(root) + k * step) for k in range(-3, 4)]
        runs = drive(name, f"umix_pilot_{name.lower()}", pilot_ns, 5, workers)
        by: dict[int, list[float]] = {}
        for r in runs:
            by.setdefault(int(r["n_nodes"]), []).append(float(r["delivered_frac"]))
        x = interpolated_crossing({n: sum(v) / len(v) for n, v in by.items() if len(v) >= 5},
                                  level)
        centre = round(x if x is not None else root)
        st = max(1, round(0.02 * centre))
        ns = [centre + k * st for k in range(-3, 4)]
        print(f"{name}: pilot crossing {x} -> N {ns}", flush=True)
        runs = drive(name, f"umix_{name.lower()}", ns, 30, workers)
        summary = summarise(runs, 30, (level,))
        buf = io.StringIO(_header(f"umix_{name.lower()}", {"seeds": 30, "levels": [level]}))
        w = csv.DictWriter(buf, fieldnames=list(summary[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(summary)
        (RAW / f"umix_{name.lower()}.csv").write_text(buf.getvalue())
        print([r for r in summary if str(r["n_nodes"]).startswith("CROSSING")], flush=True)
    print("all U-MIX runs done", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

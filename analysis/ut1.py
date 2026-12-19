#!/usr/bin/env python3
"""U-T1: the capacity ratio at 802.11b when the senders' timers are strict (predictions/UT1.md).

ns-3's designated source draws every frame's instant anew in its period. A telemetry timer keeps
its phase. With about ten stations the event simulation `access_rule_sim.c` (the standard's access
rule) predicts that this matters: the crossing of per-record signing rises and the ratio falls.
U-T1 tests that in ns-3 with two sources: FZ, strictly periodic with frozen phases, and J01, the
same with every frame delayed by U(0, 0.1 ms).

    python analysis/ut1.py --predict   -> results/raw/ut1_predictions.csv (needs a C compiler)
    python analysis/ut1.py             -> the registration's table
    python analysis/ut1.py --score     -> results/raw/ut1_scored.csv
"""
from __future__ import annotations

import csv
import io
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from authbc.bench import provenance  # noqa: E402
from authbc.bench.stats import interpolated_crossing  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402

RAW = REPO / "results" / "raw"
SIM_C = REPO / "analysis" / "access_rule_sim.c"
LEVEL = 0.95
TOL = 0.03                      # on each crossing and on the ratio
SEEDS = 200
RESAMPLES = 10_000
SOURCES = {"FZ": (3, 0.0), "J01": (4, 0.1)}        # the C simulation's source, ns-3's jitter (ms)
REDRAWN = 0                                         # the C simulation's designated source
PRED_STREAMS, PRED_RUNS, PRED_S = 12, 400, 20.0


@dataclass(frozen=True)
class Design:
    name: str
    frame_bytes: int
    fps: float
    grid: tuple[int, ...]
    stored: str                 # the same frame and rate, designated source (unified_d1_runs.csv)

    @property
    def tf_s(self) -> float:
        return uc.airtime_s(phy.DSSS_1M, self.frame_bytes)

    def cell(self, source: str) -> str:
        return f"T{self.frame_bytes}{source}"


DESIGNS = (Design("per-record", 146, 50.0, (9, 10, 11), "Pb1B"),
           Design("AUTHBC", 173, 12.5, (28, 30, 32, 34), "Pb1D"))


def compile_sim(into: Path) -> Path:
    exe = into / "access_rule_sim"
    subprocess.run(["cc", "-O2", "-o", str(exe), str(SIM_C), "-lm"], check=True)
    return exe


def loss_of(exe: Path, d: Design, n: int, source: int, stream: int, runs: int) -> float:
    """Mean frame loss over `runs` runs of PRED_S seconds in one random stream."""
    acc = uc.A80211B
    args = (n, d.fps, d.tf_s, acc.slot_s, acc.difs_s, acc.w, acc.delta_s, source,
            1000 * stream + 1, runs, PRED_S)
    out = subprocess.run([str(exe), *map(str, args)], capture_output=True, text=True, check=True)
    return float(out.stdout.split()[0])


def predict() -> list[dict[str, object]]:
    """Each source's two crossings and their ratio in the event simulation."""
    rows: list[dict[str, object]] = []
    with tempfile.TemporaryDirectory() as td, ThreadPoolExecutor(14) as pool:
        exe = compile_sim(Path(td))
        for name, src in (("redrawn", REDRAWN), *((k, v[0]) for k, v in SOURCES.items())):
            cross = []
            for d in DESIGNS:
                means = {}
                for n in d.grid:
                    got = pool.map(lambda j, n=n, d=d, src=src: loss_of(exe, d, n, src, j,
                                                                             PRED_RUNS),
                                   range(PRED_STREAMS))
                    means[n] = 1 - sum(got) / PRED_STREAMS
                x = interpolated_crossing(means, LEVEL)
                if x is None:
                    raise ValueError(f"{name} {d.name}: the grid does not bracket the crossing")
                cross.append(x)
            rows.append({"source": name, "per_record": cross[0], "authbc": cross[1],
                         "ratio": cross[1] / cross[0]})
    return rows


def read(path: Path) -> list[dict[str, str]]:
    return list(csv.DictReader(ln for ln in path.read_text().splitlines()
                               if not ln.startswith("#")))


def by_n(rows: list[dict[str, str]], cell: str) -> dict[int, list[float]]:
    out: dict[int, list[float]] = {}
    for r in rows:
        if r["cell"] == cell:
            out.setdefault(int(r["n_nodes"]), []).append(float(r["delivered_frac"]))
    return out


def crossings(per_n: dict[int, list[float]], seed: int) -> tuple[float, np.ndarray]:
    """The crossing of the mean, and its bootstrap replicates over seeds (NaN: not bracketed)."""
    point = interpolated_crossing({n: float(np.mean(v)) for n, v in per_n.items()}, LEVEL)
    if point is None:
        raise ValueError("the grid does not bracket the crossing: stop and ask (registration)")
    rng = np.random.default_rng(seed)
    cols = {n: np.asarray(v)[rng.integers(0, len(v), (RESAMPLES, len(v)))].mean(axis=1)
            for n, v in per_n.items()}
    reps = [interpolated_crossing({n: float(c[i]) for n, c in cols.items()}, LEVEL)
            for i in range(RESAMPLES)]
    return point, np.array([np.nan if x is None else x for x in reps])


def interval(x: np.ndarray) -> tuple[float, float]:
    lo, hi = np.nanpercentile(x, [2.5, 97.5])
    return float(lo), float(hi)


def score(runs: list[dict[str, str]], base: list[dict[str, str]],
          pred: list[dict[str, str]]) -> list[dict[str, object]]:
    """T1, T2: each crossing within 3 %; T3: the ratio within 3 %; T4: its difference from the
    designated source's stored ratio has a 95 % interval wholly below zero."""
    want = {r["source"]: r for r in pred}
    b = [crossings(by_n(base, d.stored), 10 + i) for i, d in enumerate(DESIGNS)]
    base_ratio, base_reps = b[1][0] / b[0][0], b[1][1] / b[0][1]
    out: list[dict[str, object]] = []
    for s, source in enumerate(SOURCES):
        got = []
        for i, d in enumerate(DESIGNS):
            per_n = by_n(runs, d.cell(source))
            if sorted(per_n) != list(d.grid) or {len(v) for v in per_n.values()} != {SEEDS}:
                raise ValueError(f"{d.cell(source)}: not {SEEDS} seeds at each of {d.grid}")
            got.append(crossings(per_n, 20 + 2 * s + i))
        ratio, reps = got[1][0] / got[0][0], got[1][1] / got[0][1]
        for claim, what, value, rep, p in (
                ("T1", "per-record crossing", *got[0], want[source]["per_record"]),
                ("T2", "AUTHBC crossing", *got[1], want[source]["authbc"]),
                ("T3", "ratio", ratio, reps, want[source]["ratio"])):
            lo, hi = interval(rep)
            err = value / float(p) - 1
            out.append({"source": source, "claim": claim, "what": what, "predicted": float(p),
                        "ns3": value, "ci_lo": lo, "ci_hi": hi, "err_pct": 100 * err,
                        "bracketed": float(np.mean(~np.isnan(rep))), "held": abs(err) <= TOL})
        lo, hi = interval(reps - base_reps)
        out.append({"source": source, "claim": "T4", "what": "ratio minus designated source's",
                    "predicted": float(want[source]["ratio"]) - float(want["redrawn"]["ratio"]),
                    "ns3": ratio - base_ratio, "ci_lo": lo, "ci_hi": hi, "err_pct": "",
                    "bracketed": float(np.mean(~np.isnan(reps - base_reps))), "held": hi < 0})
    return out


def write(path: Path, rows: list[dict[str, object]]) -> None:
    buf = io.StringIO()
    cfg = {"tol": TOL, "seeds": SEEDS, "designs": [str(d) for d in DESIGNS],
           "prediction": [PRED_STREAMS, PRED_RUNS, PRED_S]}
    for k, v in {**provenance.env_block(), "run": path.stem,
                 "config_hash": provenance.config_hash(cfg)}.items():
        buf.write(f"# {k}={v}\n")
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in r.items()}
                for r in rows)
    path.write_text(buf.getvalue())


def main() -> None:
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--predict":
        write(RAW / "ut1_predictions.csv", predict())
    if arg == "--score":
        rows = score([r for d in DESIGNS for s in SOURCES
                      for r in read(RAW / f"ut1_{d.cell(s).lower()}_runs.csv")],
                     read(RAW / "unified_d1_runs.csv"), read(RAW / "ut1_predictions.csv"))
        write(RAW / "ut1_scored.csv", rows)
        for r in rows:
            print({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()})
        return
    print("| source | per-record signing | AUTHBC | ratio |\n|---|---|---|---|")
    for r in read(RAW / "ut1_predictions.csv"):
        print(f"| {r['source']} | {float(r['per_record']):.2f} | {float(r['authbc']):.2f} | "
              f"{float(r['ratio']):.3f} |")


if __name__ == "__main__":
    main()

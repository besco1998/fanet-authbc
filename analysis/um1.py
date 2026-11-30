#!/usr/bin/env python3
"""U-M1: the hardware-matched model's fixed form against the event simulation on new cells
(`predictions/UM1.md`), registered before any of its runs (Mohamed, 2026-11-30: the 45 desk-check
cells were development evidence; the fixed form is registered and tested on new cells before C2
and V1b).

Four readings of the radios' rule (`analysis/matched_check.radios`): the draw (H-post, H-all) ×
the countdown (legacy, early). The model is `authbc.models.matched_station`, the simulation
`authbc.sim.dcf_matched`; they share no code. Only C1's calibration shapes enter.

    python analysis/um1.py --scan       -> development cells at a U-M1 cell's stations, rate, frame
    python analysis/um1.py --markdown   -> the registration's predictions table
    python analysis/um1.py --run        -> results/raw/um1_runs.csv (run it under scripts/capped.sh)
    python analysis/um1.py --score      -> results/raw/um1_scored.csv
    python analysis/um1.py --fresh      -> results/raw/um1_fresh.csv (two cells, seeds 181–240)
"""

from __future__ import annotations

import csv
import io
import statistics as st
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src"), str(REPO / "analysis")]

import matched_check as mc  # noqa: E402

from authbc.bench import provenance  # noqa: E402
from authbc.models import matched_station as ms  # noqa: E402
from authbc.models import periodic_capacity as pc  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402
from authbc.sim import dcf_matched as dm  # noqa: E402

RAW = REPO / "results" / "raw"
READINGS = ("H-post", "H-all", "H-post early", "H-all early")
SEEDS = range(121, 181)  # none of them used by the development check
SIM_S = 120.0
TOL = 0.10  # Mohamed, 2026-11-30: ±10 % per cell, not widened
HEADERS_B = 28  # UDP and IP: 145 B of payload is a 173 B frame


@dataclass(frozen=True)
class M1Cell:
    name: str
    form: str  # "few" or "many"
    types: tuple[str, ...]
    fps: float
    payload: int = 145

    @property
    def tf_s(self) -> float:
        return uc.airtime_s(phy.DSSS_1M, self.payload + HEADERS_B)

    @property
    def n(self) -> int:
        return len(self.types)

    @property
    def occupancy(self) -> float:
        return self.n * self.fps * self.tf_s

    def limit(self, reading: str) -> str:
        """The limits stated before U-M1 (DECISIONS 2026-11-30), where a cell lies in one: H-all's
        many-station miss as Mohamed recorded it (10–30 stations, either countdown), and the
        three-station miss at u ≥ 0.45 (u to three decimals)."""
        u = round(self.occupancy, 3)
        if self.form == "many" and reading.startswith("H-all"):
            where = "" if self.n <= 30 else ", measured at 10-30 stations only"
            return f"H-all many-station: optimistic by up to 8 %{where}"
        if self.n == 3 and u >= 0.45:
            return "three stations, u >= 0.45: optimistic by up to 14 %"
        if self.n == 3 and u >= 0.43:
            return "at the edge of the three-station limit (u >= 0.45)"
        return ""


def _rate(n: int, u: float, payload: int = 145, digits: int = 2) -> float:
    return round(u / (n * uc.airtime_s(phy.DSSS_1M, payload + HEADERS_B)), digits)


PI4, PI3 = "pi4", "pi3"
CELLS: list[M1Cell] = [
    M1Cell("M1TRIO61", "few", (PI4, PI4, PI3), 61.0),
    M1Cell("M1TRIO78", "few", (PI4, PI4, PI3), 78.0),
    M1Cell("M1F4U35", "few", (PI4,) * 4, _rate(4, 0.35)),
    M1Cell("M1F4U45", "few", (PI4,) * 4, _rate(4, 0.45)),
    M1Cell("M1F5U35", "few", (PI4,) * 5, _rate(5, 0.35)),
    M1Cell("M1F5U45", "few", (PI4,) * 5, _rate(5, 0.45)),
    M1Cell("M1MIX4U40", "few", (PI4, PI4, PI3, PI3), _rate(4, 0.40)),
    M1Cell("M1F4B300U40", "few", (PI4,) * 4, _rate(4, 0.40, payload=300), payload=300),
    M1Cell("M1M15U35", "many", (PI4,) * 15, _rate(15, 0.35)),
    M1Cell("M1M15U45", "many", (PI4,) * 15, _rate(15, 0.45)),
    M1Cell("M1M25U35", "many", (PI4,) * 25, _rate(25, 0.35)),
    M1Cell("M1M25U45", "many", (PI4,) * 25, _rate(25, 0.45)),
    M1Cell("M1M40U35", "many", (PI4,) * 40, _rate(40, 0.35)),
    M1Cell("M1M40U45", "many", (PI4,) * 40, _rate(40, 0.45)),
    M1Cell("M1MIX15U40", "many", (PI4,) * 10 + (PI3,) * 5, _rate(15, 0.40)),
    M1Cell("M1MIX30U40", "many", (PI4,) * 20 + (PI3,) * 10, _rate(30, 0.40)),
]


def model_loss(cell: M1Cell, reading: str) -> float:
    """The model's loss of the cell's frames, pooled over its stations."""
    rad = mc.radios(reading)
    stations = [rad[t][0] for t in cell.types]
    if cell.form == "few":
        return ms.mean_loss_few(stations, cell.fps, cell.tf_s, mc.SLOT, mc.DELTA)
    shares: dict[ms.Radio, float] = {}
    for r in stations:
        shares[r] = shares.get(r, 0.0) + 1 / cell.n
    kr = lambda rho: pc.r_bb(cell.n - 1, rho)  # noqa: E731
    nu = (cell.n - 1) * cell.fps
    return sum(
        x * ms.loss_many(nu, cell.tf_s, shares, r, mc.SLOT, mc.DELTA, k_ratio=kr)
        for r, x in shares.items()
    )


def predictions() -> list[dict[str, object]]:
    return [
        {
            "cell": c.name,
            "form": c.form,
            "stations": c.n,
            "pi3": c.types.count(PI3),
            "fps": c.fps,
            "payload": c.payload,
            "tf_us": round(c.tf_s * 1e6),
            "u": round(c.occupancy, 3),
            "reading": rd,
            "model": model_loss(c, rd),
            "limit": c.limit(rd),
        }
        for c in CELLS
        for rd in READINGS
    ]


def scan_prior() -> list[tuple[str, str]]:
    """Development cells at a U-M1 cell's (stations, Pi 3 count, rate, frame): none may exist."""
    dev = {(len(t), t.count(PI3), f, 145) for _l, t, f in [*mc.FEW, *mc.MANY]}
    return [
        (c.name, "development") for c in CELLS if (c.n, c.types.count(PI3), c.fps, c.payload) in dev
    ]


def markdown() -> str:
    head = (
        "| cell | form | stations (Pi 3) | frames/s | frame | T_f (µs) | u | reading | "
        "**model loss (%)** | stated limit |"
    )
    lines = [head, "|" + "---|" * 10]
    for r in predictions():
        lines.append(
            f"| {r['cell']} | {r['form']} | {r['stations']} ({r['pi3']}) | {r['fps']:g} | "
            f"{r['payload']} B | {r['tf_us']} | {float(str(r['u'])):.3f} | {r['reading']} | "
            f"**{100 * float(str(r['model'])):.3f}** | {r['limit'] or '—'} |"
        )
    return "\n".join(lines)


def _sim(job: tuple[str, str, int]) -> tuple[str, str, int, int, int]:
    name, reading, seed = job
    cell = next(c for c in CELLS if c.name == name)
    rules = [mc.radios(reading)[t][1] for t in cell.types]
    r = dm.run(
        rules, cell.fps, cell.tf_s, slot_s=mc.SLOT, delta_s=mc.DELTA, seed=seed, sim_time_s=SIM_S
    )
    return name, reading, seed, r.frames, r.lost


def _write(path: Path, rows: list[dict[str, object]], run: str) -> None:
    buf = io.StringIO()
    config = {
        "cells": [(c.name, c.types, c.fps, c.payload) for c in CELLS],
        "readings": READINGS,
        "seeds": list(SEEDS),
        "sim_s": SIM_S,
        "tol": TOL,
        "slot": mc.SLOT,
        "delta": mc.DELTA,
        "c1": mc.c1_shapes(),
    }
    for k, v in {
        **provenance.env_block(),
        "run": run,
        "config_hash": provenance.config_hash(config),
    }.items():
        buf.write(f"# {k}={v}\n")
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.write_text(buf.getvalue())


def run() -> None:
    jobs = [(c.name, rd, s) for c in CELLS for rd in READINGS for s in SEEDS]
    with ProcessPoolExecutor(6) as ex:
        res = list(ex.map(_sim, jobs, chunksize=4))
    rows: list[dict[str, object]] = [
        {"cell": n, "reading": rd, "seed": s, "frames": f, "lost": lo} for n, rd, s, f, lo in res
    ]
    _write(RAW / "um1_runs.csv", rows, "um1_runs")


def score() -> list[dict[str, object]]:
    runs = [
        r
        for r in csv.DictReader(
            ln for ln in (RAW / "um1_runs.csv").open() if not ln.startswith("#")
        )
    ]
    out = []
    for p in predictions():
        mine = [
            int(r["lost"]) / int(r["frames"])
            for r in runs
            if r["cell"] == p["cell"] and r["reading"] == p["reading"]
        ]
        sim = st.mean(mine)
        ratio = float(str(p["model"])) / sim
        held = abs(ratio - 1) <= TOL
        side = "" if held else ("optimistic" if ratio < 1 else "pessimistic")
        out.append(
            {
                **p,
                "seeds": len(mine),
                "sim": sim,
                "sim_se": st.stdev(mine) / len(mine) ** 0.5,
                "sim_min": min(mine),
                "sim_max": max(mine),
                "model_over_sim": ratio,
                "held": int(held),
                "side": side,
            }
        )
    return out


FRESH = (("M1TRIO78", "H-post early"), ("M1F4U35", "H-post"))  # the closest call; the hand check
FRESH_SEEDS = range(181, 241)


def fresh() -> list[dict[str, object]]:
    """Two cells again on fresh seeds, after the run: the one that held closest to the line, and
    the one recomputed by hand. A check of the verdicts' sampling, not a re-score."""
    jobs = [(n, rd, s) for n, rd in FRESH for s in FRESH_SEEDS]
    with ProcessPoolExecutor(6) as ex:
        res = list(ex.map(_sim, jobs, chunksize=4))
    out: list[dict[str, object]] = []
    for name, reading in FRESH:
        mine = [lo / f for n, rd, _s, f, lo in res if n == name and rd == reading]
        cell = next(c for c in CELLS if c.name == name)
        sim = st.mean(mine)
        out.append(
            {
                "cell": name,
                "reading": reading,
                "seeds": f"{FRESH_SEEDS.start}-{FRESH_SEEDS.stop - 1}",
                "model": model_loss(cell, reading),
                "sim": sim,
                "sim_se": st.stdev(mine) / len(mine) ** 0.5,
                "model_over_sim": model_loss(cell, reading) / sim,
            }
        )
    return out


def main() -> None:
    if "--scan" in sys.argv:
        print(scan_prior() or "no development cell at any U-M1 cell")
    elif "--markdown" in sys.argv:
        print(markdown())
    elif "--run" in sys.argv:
        run()
    elif "--fresh" in sys.argv:
        rows = fresh()
        _write(RAW / "um1_fresh.csv", rows, "um1_fresh")
        for r in rows:
            print(r)
    elif "--score" in sys.argv:
        rows = score()
        _write(RAW / "um1_scored.csv", rows, "um1_scored")
        held = sum(int(str(r["held"])) for r in rows)
        print(f"held {held} of {len(rows)}")
        for r in rows:
            print(
                f"{r['cell']:12s} {r['reading']:12s} model {100 * float(str(r['model'])):.3f}"
                f" sim {100 * float(str(r['sim'])):.3f} ratio {float(str(r['model_over_sim'])):.3f}"
                f" {'held' if r['held'] else 'FAILED ' + str(r['side'])} {r['limit']}"
            )
    else:
        print(__doc__)


if __name__ == "__main__":
    main()

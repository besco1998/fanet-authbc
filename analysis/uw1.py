#!/usr/bin/env python3
"""U-W1: the loss expression's collisions sorted by who had waited (predictions/UW1.md).

U-C1 sorted ns-3's collisions by the time between their starts, and the expression's three terms
failed one by one. Sorted instead by which of the colliding frames had drawn a backoff, the same
expression is, term for term,

    both waited      a K/(W + K)
    one waited       a (4 d nu + 2 gamma/W)
    neither waited   2 d nu (1 - a) + gamma^2

with the symbols of (G5) and K corrected by (G25). On the stored traces of U-C1 (802.11a) that sort
agreed and on those of U-D's D3 (802.11b) it did not; both were read after the fact. U-W1 tests it
on four cells never simulated. The rule is `unified_c1.diagnose`'s: a group counts as "both" if
every frame in it drew a backoff, "neither" if none did, "one" otherwise.

    python analysis/uw1.py            -> the registration's table
    python analysis/uw1.py --scan     -> stored CSV rows at a cell's (bytes, frames/s)
    python analysis/uw1.py --stored   -> results/raw/uw1_stored.csv: the two earlier campaigns
    python analysis/uw1.py --score    -> results/raw/uw1_scored.csv
"""
from __future__ import annotations

import csv
import io
import statistics as st
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import ug25  # noqa: E402

from authbc.bench import provenance  # noqa: E402
from authbc.bench.stats import bootstrap_ci  # noqa: E402
from authbc.models import periodic_capacity as pc  # noqa: E402

RAW = REPO / "results" / "raw"
PARTS = ("both", "one", "neither")
TOL = 0.10                                  # U-C1's tolerance, unchanged
NEED = 16                                   # of the 18 values of one standard
LEVELS = {"80211a": (0.02, 0.05, 0.10), "80211b": (0.02, 0.035, 0.05)}


@dataclass(frozen=True)
class WCell:
    name: str
    frame: ug25.G25Cell
    seeds: int


CELLS = (WCell("WA400F20", ug25.G25Cell("80211a", 400, 20.0), 20),
         WCell("WA1100F25", ug25.G25Cell("80211a", 1100, 25.0), 80),
         WCell("WB130F16", ug25.G25Cell("80211b", 130, 16.0), 60),
         WCell("WB250F15", ug25.G25Cell("80211b", 250, 15.0), 100))


def parts(n: int, c: ug25.G25Cell) -> dict[str, float]:
    """The three parts at the expression's fixed point for n stations, and their sum p."""
    acc, nu = c.access, (n - 1) * c.fps
    p = pc.loss_periodic(n, c.fps, c.tf_s, acc)
    a = nu * (c.tf_s - acc.delta_s) * (1 - p / 2)
    gam, eta = nu * acc.difs_s, nu * acc.slot_s * (acc.w - 1) / 2
    k = pc.r_bb(n - 1, a + gam) * a * (1 + gam + 2 * eta) / (1 - gam - a)
    return {"both": a * k / (acc.w + k),
            "one": a * (4 * acc.delta_s * nu + 2 * gam / acc.w),
            "neither": 2 * acc.delta_s * nu * (1 - a) + gam * gam, "p": p}


def loads() -> list[tuple[WCell, float, int]]:
    """Each cell at the node counts nearest its root at the three loss levels."""
    return [(c, eps, round(pc.n_root_periodic(c.frame.fps, c.frame.tf_s, eps, c.frame.access)))
            for c in CELLS for eps in LEVELS[c.frame.standard]]


def regroup(diag: dict[str, float]) -> dict[str, float]:
    """`unified_c1.diagnose`'s six shares, summed over the start spread."""
    return {part: diag[f"instant_{who}"] + diag[f"spread_{who}"]
            for part, who in zip(PARTS, ("all", "mixed", "none"), strict=True)}


def judge(predicted: float, values: list[float]) -> dict[str, float | bool]:
    """U-C1's rule: held within 10 % of the mean or inside its bootstrap 95 % interval."""
    mean = st.mean(values)
    lo, hi = bootstrap_ci(values, seed=1, statistic=np.mean)
    return {"predicted": predicted, "measured": mean, "ci_lo": lo, "ci_hi": hi,
            "err_pct": 100 * (predicted / mean - 1),
            "held": abs(predicted - mean) <= TOL * mean or lo <= predicted <= hi}


def read(path: Path) -> list[dict[str, str]]:
    return list(csv.DictReader(ln for ln in path.read_text().splitlines()
                               if not ln.startswith("#")))


def score(runs: list[dict[str, str]]) -> list[dict[str, object]]:
    out: list[dict[str, object]] = []
    for c, eps, n in loads():
        mine = [r for r in runs if r["cell"] == c.name and int(r["n_nodes"]) == n]
        if sorted(int(r["seed"]) for r in mine) != list(range(1, c.seeds + 1)):
            raise ValueError(f"{c.name} N={n}: not exactly seeds 1..{c.seeds}")
        want = parts(n, c.frame)
        for part in (*PARTS, "p"):
            vals = [float(r[part]) if part in PARTS else sum(float(r[q]) for q in PARTS)
                    for r in mine]
            out.append({"cell": c.name, "standard": c.frame.standard, "eps": eps, "n_nodes": n,
                        "seeds": len(mine), "part": part, "scored": part in PARTS,
                        **judge(want[part], vals)})
    return out


def verdict(rows: list[dict[str, object]], standard: str) -> tuple[int, int, bool]:
    """(held, of, the claim of the registration) for one standard."""
    mine = [r for r in rows if r["standard"] == standard and r["scored"]]
    held = sum(bool(r["held"]) for r in mine)
    return held, len(mine), held >= NEED


def stored() -> list[dict[str, object]]:
    """The two campaigns read before the registration, under the same three parts. They kept
    means over seeds, no per-seed values, so there is an error but no interval."""
    out: list[dict[str, object]] = []
    for stem, std in (("unified_c1_diagnostic", "80211a"), ("unified_d3_diagnostic", "80211b")):
        for r in read(RAW / f"{stem}.csv"):
            size, fps = (146, 50.0) if r["cell"] in ("C", "Pb1B") else (173, 12.5)
            n = int(r["n_nodes"])
            want = parts(n, ug25.G25Cell(std, size, fps))
            got = regroup({k: float(v) for k, v in r.items() if k.startswith(("inst", "spr"))})
            got["p"] = sum(got.values())
            out += [{"campaign": stem, "cell": r["cell"], "standard": std, "n_nodes": n,
                     "part": part, "predicted": want[part], "measured": got[part],
                     "err_pct": 100 * (want[part] / got[part] - 1)} for part in (*PARTS, "p")]
    return out


def write(path: Path, rows: list[dict[str, object]]) -> None:
    buf = io.StringIO()
    for k, v in {**provenance.env_block(), "run": path.stem,
                 "config_hash": provenance.config_hash(
                     {"tol": TOL, "cells": [str(c) for c in CELLS]})}.items():
        buf.write(f"# {k}={v}\n")
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in r.items()}
                for r in rows)
    path.write_text(buf.getvalue())


def scan() -> list[tuple[str, str, int, float]]:
    saved = ug25.CELLS
    ug25.CELLS = {c.name: c.frame for c in CELLS}
    try:
        return [h for h in ug25.scan_prior() if "uw1_" not in h[1]]
    finally:
        ug25.CELLS = saved


def main() -> None:
    arg = sys.argv[1] if len(sys.argv) > 1 else ""
    if arg == "--scan":
        print(f"{len(scan())} stored rows at a cell's (bytes, frames/s)", scan())
    elif arg == "--stored":
        rows = stored()
        write(RAW / "uw1_stored.csv", rows)
        for std in ("80211a", "80211b"):
            e = [float(str(r["err_pct"])) for r in rows
                 if r["standard"] == std and r["part"] in PARTS]
            print(f"{std}: {sum(abs(x) <= 10 for x in e)} of {len(e)} within 10 %, "
                  f"{min(e):+.1f} .. {max(e):+.1f} %")
    elif arg == "--score":
        rows = score(read(RAW / "uw1_runs.csv"))
        write(RAW / "uw1_scored.csv", rows)
        for r in rows:
            print(f"{r['cell']:10s} N={r['n_nodes']:3d} {r['part']:8s} {r['predicted']:.5f} / "
                  f"{r['measured']:.5f} [{r['ci_lo']:.5f}, {r['ci_hi']:.5f}] "
                  f"{r['err_pct']:+6.1f} %  {'held' if r['held'] else 'MISSED'}")
        for std in ("80211a", "80211b"):
            held, of, ok = verdict(rows, std)
            print(f"{std}: {held} of {of} held; the claim {'HOLDS' if ok else 'FAILS'}")
    else:
        print("| cell | frame | frames/s | seeds | loss level | N | occupancy | both waited | "
              "one waited | neither waited | p |\n|" + "---|" * 11)
        for c, eps, n in loads():
            w = parts(n, c.frame)
            occ = n * c.frame.fps * c.frame.tf_s
            print(f"| {c.name} | {c.frame.frame_bytes} B | {c.frame.fps:g} | {c.seeds} | "
                  f"{100 * eps:g} % | {n} | {occ:.2f} | {w['both']:.5f} | {w['one']:.5f} | "
                  f"{w['neither']:.5f} | {w['p']:.5f} |")


if __name__ == "__main__":
    main()

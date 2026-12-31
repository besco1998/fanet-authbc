#!/usr/bin/env python3
"""The trial's figure (docs/revision/2026-12-31_fixed_hw_simulation_trial.md): the simulation's
error against the radios, before and after F144's fixes, from results/raw/hw_sim_fixed.csv.

    python analysis/figure_hw_sim_fixed.py OUT.png"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

CSV = Path(__file__).resolve().parents[1] / "results" / "raw" / "hw_sim_fixed.csv"


def main() -> None:
    with CSV.open() as fh:
        rows = list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))
    trio = sorted((r for r in rows if r["session"][:3] in ("v1a", "v1b")),
                  key=lambda r: float(r["hw_loss"]))
    pairs = [r for r in rows if r["session"].startswith("w1r") and r["point"] != "ABC"]
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.6), sharey=True,
                             gridspec_kw={"width_ratios": [19, 9]}, layout="constrained")
    for ax, pts, q, hw, title in (
            (axes[0], trio, "loss", "hw_loss", "Three boards sending (sessions of the diagnosis)"),
            (axes[1], pairs, "C", "hw_C", "Two boards sending (not in the diagnosis)")):
        for i, r in enumerate(pts):
            m = float(r[hw])
            lo, hi, old = (100 * (float(r[f"{q}_{v}"]) / m - 1) for v in ("d4", "d15", "old"))
            ci = 100 * float(r[f"{hw}_ci95"]) / m
            ax.bar(i, 2 * ci, bottom=-ci, width=0.8, color="#dcdcdc", zorder=1,
                   label="Radios, 95 % interval" if i == 0 else None)
            ax.plot([i, i], [lo, hi], color="#1f5fa8", lw=5, solid_capstyle="butt", zorder=2,
                    label="Fixed simulation, 4 to 15 µs" if i == 0 else None)
            ax.plot(i, old, "x", color="#c4501b", ms=7, mew=2, zorder=3,
                    label="Simulation before the fixes" if i == 0 else None)
        ax.axhline(0, color="black", lw=0.8, zorder=2)
        ax.set_xticks(range(len(pts)), [f"{r['point']} {float(r['fps_per_board']):.0f}"
                                        for r in pts], rotation=90, fontsize=8)
        ax.set_title(title, fontsize=10)
        ax.set_xlabel("Point and frames/s per board")
        ax.spines[["top", "right"]].set_visible(False)
    axes[0].set_ylabel("Simulated loss relative to measured (%)")
    axes[0].legend(frameon=False, fontsize=9, loc="upper right")
    fig.savefig(sys.argv[1], dpi=200, metadata={"Software": None})


if __name__ == "__main__":
    main()

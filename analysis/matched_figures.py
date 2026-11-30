#!/usr/bin/env python3
"""The hardware-matched model document's figures (docs/reports/2026-11-29_matched_model/figures/),
drawn from the stored results only, in the model report's style (`report_figures`): one y-axis per
panel, at most three series, each with its own marker as well as its hue.

    python analysis/matched_figures.py
"""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "analysis"))

import report_figures as rf  # noqa: E402  (sets the shared matplotlib style on import)

plt = rf.plt
RAW = REPO / "results" / "raw"
FIG = REPO / "docs" / "reports" / "2026-11-29_matched_model" / "figures"
SERIES = (("standard", rf.BLUE, "o"), ("H-post", rf.ORANGE, "s"), ("H-all", rf.AQUA, "^"))


def _label(r: dict[str, str]) -> str:
    who = "trio" if r["case"].startswith("trio") else r["case"].split(" ")[0]
    return f"{who}\n{float(r['occupancy']):.1f}"


def _frame(ax: plt.Axes, n: int) -> None:
    ax.axhspan(0.9, 1.1, color=rf.BAND, zorder=0, lw=0)
    ax.axhline(1.0, color=rf.GREY, lw=0.8, zorder=1)
    ax.set_xlim(-0.6, n - 0.4)


def fig_check() -> None:
    chk = rf.rows(RAW / "matched_check.csv")
    fig, axes = plt.subplots(
        1, 2, figsize=(rf.WIDTH, 2.6), sharey=True, gridspec_kw={"width_ratios": [9, 6]}
    )
    for ax, form, title in zip(
        axes, ("few", "many"), ("(a) few-station form", "(b) many-station form"), strict=True
    ):
        cells = [r for r in chk if r["form"] == form and r["hypothesis"] == "standard"]
        _frame(ax, len(cells))
        for i, (hyp, colour, marker) in enumerate(SERIES):
            mine = [r for r in chk if r["form"] == form and r["hypothesis"] == hyp]
            xs = [k + (i - 1) * 0.18 for k in range(len(mine))]
            ax.plot(
                xs,
                [float(r["model_over_sim"]) for r in mine],
                ls="none",
                marker=marker,
                ms=5,
                color=colour,
                label=hyp,
                zorder=3,
            )
        ax.set_xticks(range(len(cells)), [_label(r) for r in cells])
        ax.set_title(title, loc="left")
        ax.set_xlabel("stations / occupancy $u$")
    axes[0].set_ylabel("model / simulation")
    axes[0].set_ylim(0.8, 1.3)
    axes[1].legend(loc="upper right", ncols=3)
    fig.savefig(FIG / "fig_check.pdf")
    plt.close(fig)


def fig_hall() -> None:
    chk = [r for r in rf.rows(RAW / "matched_check.csv") if r["hypothesis"] == "H-all"]
    old = {
        (r["form"], r["case"], r["fps"]): float(r["model"])
        for r in rf.rows(RAW / "matched_check_unsplit.csv")
        if r["hypothesis"] == "H-all"
    }
    fig, ax = plt.subplots(figsize=(rf.WIDTH, 2.6))
    _frame(ax, len(chk))
    xs = range(len(chk))
    first = [old[(r["form"], r["case"], r["fps"])] / float(r["sim"]) for r in chk]
    ax.plot(xs, first, ls="none", marker="s", ms=5, color=rf.ORANGE, label="first form", zorder=3)
    ax.plot(
        xs,
        [float(r["model_over_sim"]) for r in chk],
        ls="none",
        marker="^",
        ms=5,
        color=rf.AQUA,
        label="with the two kinds of co-waiter",
        zorder=3,
    )
    ax.plot(
        xs,
        [float(r["mean_only_over_sim"]) for r in chk],
        ls="none",
        marker="o",
        ms=5,
        color=rf.BLUE,
        label="mean only (geometric draw)",
        zorder=3,
    )
    ax.axvline(8.5, color=rf.GREY, lw=0.6, ls=":")
    ax.text(4, 1.34, "few-station form", ha="center", color=rf.GREY, fontsize=7.5)
    ax.text(12, 1.34, "many-station form", ha="center", color=rf.GREY, fontsize=7.5)
    ax.set_xticks(list(xs), [_label(r) for r in chk])
    ax.set_xlabel("stations / occupancy $u$")
    ax.set_ylabel("model / simulation (H-all)")
    ax.set_ylim(0.45, 1.4)
    ax.legend(loc="lower left", ncols=3)
    fig.savefig(FIG / "fig_hall.pdf")
    plt.close(fig)


def fig_early() -> None:
    """The two readings with the early countdown (Mohamed's amendment (b), 2026-11-30)."""
    chk = rf.rows(RAW / "matched_check.csv")
    series = (("H-post early", rf.ORANGE, "s"), ("H-all early", rf.AQUA, "^"))
    fig, axes = plt.subplots(
        1, 2, figsize=(rf.WIDTH, 2.6), sharey=True, gridspec_kw={"width_ratios": [9, 6]}
    )
    for ax, form, title in zip(
        axes, ("few", "many"), ("(a) few-station form", "(b) many-station form"), strict=True
    ):
        cells = [r for r in chk if r["form"] == form and r["hypothesis"] == "standard"]
        _frame(ax, len(cells))
        for i, (hyp, colour, marker) in enumerate(series):
            mine = [r for r in chk if r["form"] == form and r["hypothesis"] == hyp]
            xs = [k + (i - 0.5) * 0.2 for k in range(len(mine))]
            ax.plot(
                xs,
                [float(r["model_over_sim"]) for r in mine],
                ls="none",
                marker=marker,
                ms=5,
                color=colour,
                label=hyp.replace(" early", ", early countdown"),
                zorder=3,
            )
        ax.set_xticks(range(len(cells)), [_label(r) for r in cells])
        ax.set_title(title, loc="left")
        ax.set_xlabel("stations / occupancy $u$")
    axes[0].set_ylabel("model / simulation")
    axes[0].set_ylim(0.8, 1.3)
    axes[1].legend(loc="upper right")
    fig.savefig(FIG / "fig_early.pdf")
    plt.close(fig)


def main() -> None:
    FIG.mkdir(parents=True, exist_ok=True)
    fig_check()
    fig_hall()
    fig_early()


if __name__ == "__main__":
    main()

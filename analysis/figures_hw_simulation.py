#!/usr/bin/env python3
"""Compare hardware and matched 802.11b NS-3 results (docs/02 §6g; W1b, W1j, W1k, W1n).

The delivery plot shows the observed capacity-equivalent points and the 30-seed NS-3 curve.
The crossing plot compares the V=0.95 capacities from the registered model, NS-3, and each
valid hardware session. W1n session 1 is excluded because its registered validity check failed.
"""
from __future__ import annotations

import argparse
import csv
import math
import re
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import figstyle  # noqa: E402, I001
from authbc.bench.stats import (  # noqa: E402
    interpolated_crossing,
    interpolated_crossing_ci,
    t_interval,
)

RAW = REPO / "results" / "raw"
V_TARGET = 0.95
SEEDS = 30
BOOTSTRAP_SEED = 0

DESIGNS = {
    "Pb1B": "Per-record (146 B)",
    "Pb1D": "AUTHBC (173 B)",
}
SESSIONS = (
    ("W1j", "w1i_w1j_2026-11-06_run.csv"),
    ("W1k", "w1i_w1k_2026-11-06_run.csv"),
    ("W1n-s2", "w1i_w1n_2026-11-08_s2_run.csv"),
)
COLORS = {
    "NS-3": "#2166ac",
    "W1j": "#b2182b",
    "W1k": "#e08214",
    "W1n-s2": "#018571",
    "model": "#555555",
}
MARKERS = {"NS-3": "s", "W1j": "o", "W1k": "D", "W1n-s2": "^", "model": "s"}
SAVE = {**figstyle.SAVE, "dpi": 300}
PDF_SAVE = {
    **SAVE,
    "metadata": {"Creator": None, "Producer": None, "CreationDate": None, "ModDate": None},
}


@dataclass(frozen=True)
class DeliveryPoint:
    design: str
    equivalent_nodes: float
    value: float
    low: float | None
    high: float | None
    series: str
    samples: int


@dataclass(frozen=True)
class CrossingPoint:
    design: str
    series: str
    value: float
    low: float | None
    high: float | None


@dataclass(frozen=True)
class FigureData:
    simulation: tuple[DeliveryPoint, ...]
    hardware: tuple[DeliveryPoint, ...]
    crossings: tuple[CrossingPoint, ...]


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(line for line in stream if not line.startswith("#")))
    if not rows:
        raise ValueError(f"No data rows in {path}")
    return rows


def _finite(row: dict[str, str], field: str, path: Path) -> float:
    value = float(row[field])
    if not math.isfinite(value):
        raise ValueError(f"{path}: non-finite {field}={row[field]!r}")
    return value


def _simulation_data() -> tuple[list[DeliveryPoint], list[CrossingPoint]]:
    per_n: dict[str, dict[int, list[float]]] = {
        design: defaultdict(list) for design in DESIGNS.values()
    }
    run_path = RAW / "ns3_links_w1b_runs.csv"
    cell_design = {cell: design for cell, design in DESIGNS.items()}
    prediction_path = RAW / "w1b_predictions.csv"
    prediction_rows = _rows(prediction_path)
    split_cells = {
        row["cell"] for row in prediction_rows if row["what"] == "split"
    }
    for row in _rows(run_path):
        cell = row["cell"]
        if cell not in cell_design:
            if cell in split_cells:
                continue
            raise ValueError(f"{run_path}: unexpected cell {cell!r}")
        n = int(row["n_nodes"])
        value = _finite(row, "delivered_frac", run_path)
        if not 0.0 <= value <= 1.0:
            raise ValueError(f"{run_path}: delivery fraction outside [0, 1]: {value}")
        per_n[cell_design[cell]][n].append(value)

    simulation_points: list[DeliveryPoint] = []
    means_by_design: dict[str, dict[int, float]] = {}
    for design, observations in per_n.items():
        means: dict[int, float] = {}
        for n, samples in sorted(observations.items()):
            if len(samples) != SEEDS:
                raise ValueError(
                    f"{run_path}: expected {SEEDS} seeds for {design}, N={n}; "
                    f"found {len(samples)}"
                )
            mean = sum(samples) / len(samples)
            low, high = t_interval(samples)
            means[n] = mean
            simulation_points.append(
                DeliveryPoint(design, float(n), mean, low, high, "NS-3", len(samples))
            )
        means_by_design[design] = means

    predictions = {
        row["cell"]: row
        for row in prediction_rows
        if row["what"] == "crossing"
    }
    scored_path = RAW / "w1b.csv"
    scored = {
        row["cell"]: row
        for row in _rows(scored_path)
        if row["what"] == "crossing"
    }

    crossing_points: list[CrossingPoint] = []
    for cell, design in DESIGNS.items():
        curve = means_by_design[design]
        center = interpolated_crossing(curve, V_TARGET)
        interval = interpolated_crossing_ci(
            per_n[design], threshold=V_TARGET, seed=BOOTSTRAP_SEED
        )
        if center is None or interval is None:
            raise ValueError(f"{cell}: NS-3 grid does not bracket V={V_TARGET}")
        low, high, bracketed = interval
        if bracketed != 1.0:
            raise ValueError(f"{cell}: only {bracketed:.1%} of crossing resamples are bracketed")
        reported = _finite(scored[cell], "ns3", scored_path)
        if abs(center - reported) > 0.01:
            raise ValueError(
                f"{cell}: recomputed NS-3 crossing {center:.4f} differs from "
                f"the scored result {reported:.4f}"
            )
        model = _finite(predictions[cell], "model", prediction_path)
        crossing_points.extend(
            (
                CrossingPoint(design, "Model", model, None, None),
                CrossingPoint(design, "NS-3", center, low, high),
            )
        )
    return simulation_points, crossing_points


def _hardware_data() -> tuple[list[DeliveryPoint], list[CrossingPoint]]:
    session_points: list[DeliveryPoint] = []
    crossing_points: list[CrossingPoint] = []
    for session, summary_name in SESSIONS:
        summary_path = RAW / summary_name
        rows = _rows(summary_path)
        status = next((row for row in rows if row["what"] == "session"), None)
        if status is None or status["group"] != "valid" or status["held"] != "True":
            raise ValueError(f"{summary_path}: only a valid hardware session may be plotted")

        capacity_rows = [row for row in rows if row["what"] == "capacity-equivalent"]
        if len(capacity_rows) != 8:
            raise ValueError(f"{summary_path}: expected 8 capacity-equivalent points")
        if any(row["held"] != "scored" or row["windows"] != "4/4" for row in capacity_rows):
            raise ValueError(f"{summary_path}: capacity point is not scored from four windows")

        for row in capacity_rows:
            label = row["group"]
            if label.startswith("A"):
                design = DESIGNS["Pb1D"]
            elif label.startswith("P"):
                design = DESIGNS["Pb1B"]
            else:
                raise ValueError(f"{summary_path}: unknown capacity point {label!r}")
            try:
                equivalent_nodes = float(label[1:])
            except ValueError as exc:
                raise ValueError(f"{summary_path}: malformed capacity point {label!r}") from exc
            value = _finite(row, "measured", summary_path)
            if not 0.0 <= value <= 1.0:
                raise ValueError(f"{summary_path}: delivery fraction outside [0, 1]: {value}")
            session_points.append(
                DeliveryPoint(design, equivalent_nodes, value, None, None, session, 4)
            )

        for design, group in ((DESIGNS["Pb1B"], "per-record"), (DESIGNS["Pb1D"], "AUTHBC")):
            row = next(
                (item for item in rows if item["what"] == "crossing" and item["group"] == group),
                None,
            )
            if row is None or row["held"] != "True":
                raise ValueError(f"{summary_path}: missing valid {group} crossing")
            value = _finite(row, "measured", summary_path)
            match = re.search(r"95% CI\s+([0-9.]+)-([0-9.]+)", row["windows"])
            if match is None or "100% bracketed" not in row["windows"]:
                raise ValueError(f"{summary_path}: missing fully bracketed 95% CI for {group}")
            low, high = map(float, match.groups())
            if not low <= value <= high:
                raise ValueError(f"{summary_path}: crossing estimate is outside its CI")
            crossing_points.append(CrossingPoint(design, session, value, low, high))

    by_point: dict[tuple[str, float], list[DeliveryPoint]] = defaultdict(list)
    for point in session_points:
        by_point[(point.design, point.equivalent_nodes)].append(point)
    delivery_points = []
    for (design, equivalent_nodes), points in sorted(by_point.items()):
        if len(points) != len(SESSIONS):
            raise ValueError(
                f"{design} at N_eq={equivalent_nodes:g}: expected {len(SESSIONS)} "
                f"valid sessions, found {len(points)}"
            )
        values = [point.value for point in points]
        delivery_points.append(
            DeliveryPoint(
                design,
                equivalent_nodes,
                sum(values) / len(values),
                min(values),
                max(values),
                "Hardware (3 sessions)",
                len(points),
            )
        )
    return delivery_points, crossing_points


def load_data() -> FigureData:
    simulation, sim_crossings = _simulation_data()
    hardware, hw_crossings = _hardware_data()
    return FigureData(tuple(simulation), tuple(hardware), tuple(sim_crossings + hw_crossings))


def _save_delivery_figure(data: FigureData, output: Path) -> Path:
    output.mkdir(parents=True, exist_ok=True)
    with matplotlib.rc_context({**figstyle.RC, "figure.constrained_layout.use": False}):
        fig, axes = plt.subplots(2, 1, figsize=(figstyle.WIDTH, 5.7), sharey=True)
        for ax, design, panel in zip(
            axes, (DESIGNS["Pb1B"], DESIGNS["Pb1D"]), ("a", "b"), strict=True
        ):
            sim = [point for point in data.simulation if point.design == design]
            hardware = [point for point in data.hardware if point.design == design]
            ax.errorbar(
                [point.equivalent_nodes for point in sim],
                [point.value for point in sim],
                yerr=[
                    [point.value - point.low for point in sim if point.low is not None],
                    [point.high - point.value for point in sim if point.high is not None],
                ],
                fmt=MARKERS["NS-3"],
                color=COLORS["NS-3"],
                markerfacecolor="white",
                capsize=2,
                linewidth=0.8,
                markersize=4,
                label="NS-3 (30 seeds)" if panel == "a" else None,
                zorder=3,
            )
            ax.errorbar(
                [point.equivalent_nodes for point in hardware],
                [point.value for point in hardware],
                yerr=[
                    [point.value - point.low for point in hardware if point.low is not None],
                    [point.high - point.value for point in hardware if point.high is not None],
                ],
                fmt="o",
                color=COLORS["W1j"],
                markerfacecolor=COLORS["W1j"],
                capsize=2,
                linewidth=0.9,
                markersize=4,
                label="Hardware (3 sessions)" if panel == "a" else None,
                zorder=4,
            )
            ax.axhline(V_TARGET, color="#666666", linestyle=":", linewidth=0.9)
            ax.text(
                0.02,
                0.96,
                f"({panel}) {design}",
                transform=ax.transAxes,
                va="top",
                ha="left",
                fontsize=figstyle.NOTE,
            )
            ax.set_ylim(0.70, 1.01)
            ax.set_yticks((0.70, 0.80, 0.90, 0.95, 1.00))
            ax.set_xlabel("Equivalent stations, $N_{eq}$")
            ax.grid(axis="y", alpha=0.22)
        axes[0].set_ylabel("Delivery fraction")
        axes[1].set_ylabel("Delivery fraction")
        axes[0].set_xlim(5.5, 13.5)
        axes[1].set_xlim(20, 42)
        fig.legend(
            loc="lower center",
            bbox_to_anchor=(0.5, 0.055),
            ncol=2,
            frameon=False,
            fontsize=figstyle.LEGEND,
        )
        fig.suptitle("Four-radio 802.11b validation", y=0.995, fontsize=figstyle.FONT)
        fig.text(
            0.5,
            0.026,
            "NS-3: 30-seed mean and 95% t interval; hardware: background-corrected means.",
            ha="center",
            fontsize=figstyle.NOTE,
        )
        fig.text(
            0.5,
            0.005,
            "Hardware whiskers span the three valid session means (not a confidence interval).",
            ha="center",
            fontsize=figstyle.NOTE,
        )
        fig.subplots_adjust(left=0.18, right=0.97, top=0.94, bottom=0.20, hspace=0.24)
        path = output / "w1_hardware_vs_ns3_delivery"
        fig.savefig(path.with_suffix(".pdf"), **PDF_SAVE)
        fig.savefig(path.with_suffix(".png"), **SAVE)
        plt.close(fig)
    return path


def _save_crossing_figure(data: FigureData, output: Path) -> Path:
    output.mkdir(parents=True, exist_ok=True)
    labels = ("W1n-s2", "W1k", "W1j", "NS-3", "Model")
    y_positions = {label: index for index, label in enumerate(labels)}
    with matplotlib.rc_context({**figstyle.RC, "figure.constrained_layout.use": False}):
        fig, axes = plt.subplots(2, 1, figsize=(figstyle.WIDTH, 4.8))
        for ax, design, panel in zip(
            axes, (DESIGNS["Pb1B"], DESIGNS["Pb1D"]), ("a", "b"), strict=True
        ):
            points = [point for point in data.crossings if point.design == design]
            for point in points:
                xerr = None
                if point.low is not None and point.high is not None:
                    xerr = [[point.value - point.low], [point.high - point.value]]
                ax.errorbar(
                    point.value,
                    y_positions[point.series],
                    xerr=xerr,
                    fmt=MARKERS.get(point.series, "o"),
                    color=COLORS.get(point.series, COLORS["model"]),
                    markerfacecolor="white" if point.series == "NS-3" else COLORS.get(
                        point.series, COLORS["model"]
                    ),
                    capsize=2,
                    linewidth=0.9,
                    markersize=4,
                    zorder=3,
                )
            ax.set_yticks(range(len(labels)), labels)
            ax.invert_yaxis()
            ax.grid(axis="x", alpha=0.22)
            ax.text(
                0.02,
                0.98,
                f"({panel}) {design}",
                transform=ax.transAxes,
                va="top",
                ha="left",
                fontsize=figstyle.NOTE,
            )
        axes[0].set_xlim(8.5, 10.1)
        axes[1].set_xlim(28.0, 32.5)
        axes[0].set_xlabel("Crossing, equivalent stations ($V=0.95$)")
        axes[1].set_xlabel("Crossing, equivalent stations ($V=0.95$)")
        fig.suptitle("Four-radio 802.11b validation", y=0.995, fontsize=figstyle.FONT)
        fig.text(
            0.5,
            0.005,
            "Hardware and NS-3 bars are 95% CIs; W1n-s1 was void and is excluded.",
            ha="center",
            fontsize=figstyle.NOTE,
        )
        fig.subplots_adjust(left=0.28, right=0.97, top=0.94, bottom=0.10, hspace=0.43)
        path = output / "w1_hardware_vs_ns3_crossings"
        fig.savefig(path.with_suffix(".pdf"), **PDF_SAVE)
        fig.savefig(path.with_suffix(".png"), **SAVE)
        plt.close(fig)
    return path


def _save_ratio_figure(data: FigureData, output: Path) -> Path:
    output.mkdir(parents=True, exist_ok=True)
    per_record = {
        point.series: point.value
        for point in data.crossings
        if point.design == DESIGNS["Pb1B"]
    }
    authbc = {
        point.series: point.value
        for point in data.crossings
        if point.design == DESIGNS["Pb1D"]
    }
    labels = ("W1n-s2", "W1k", "W1j", "NS-3", "Model")
    ratios = {
        label: authbc[label] / per_record[label]
        for label in labels
    }
    y_positions = {label: index for index, label in enumerate(labels)}

    with matplotlib.rc_context({**figstyle.RC, "figure.constrained_layout.use": False}):
        fig, ax = plt.subplots(figsize=(figstyle.WIDTH, 3.3))
        for label in labels:
            ax.plot(
                ratios[label],
                y_positions[label],
                marker=MARKERS.get(label, "o"),
                color=COLORS.get(label, COLORS["model"]),
                markerfacecolor="white" if label == "NS-3" else COLORS.get(
                    label, COLORS["model"]
                ),
                markersize=5,
                linewidth=0,
                zorder=3,
            )
        ax.axvline(3.304, color="#777777", linestyle=":", linewidth=0.9)
        ax.set_yticks(range(len(labels)), labels)
        ax.invert_yaxis()
        ax.set_xlim(3.15, 3.36)
        ax.set_xticks((3.15, 3.20, 3.25, 3.30, 3.35))
        ax.set_xlabel("AUTHBC / per-record capacity ratio")
        ax.grid(axis="x", alpha=0.22)
        ax.text(
            0.02,
            0.96,
            "Capacity ratio",
            transform=ax.transAxes,
            va="top",
            ha="left",
            fontsize=figstyle.NOTE,
        )
        fig.suptitle("Relative hardware gain", y=0.995, fontsize=figstyle.FONT)
        fig.text(
            0.5,
            0.02,
            "Model ratio shown as dotted reference; NS-3 ratio is its crossing ratio.",
            ha="center",
            fontsize=figstyle.NOTE,
        )
        fig.subplots_adjust(left=0.28, right=0.97, top=0.86, bottom=0.22)
        path = output / "w1_hardware_vs_ns3_ratio"
        fig.savefig(path.with_suffix(".pdf"), **PDF_SAVE)
        fig.savefig(path.with_suffix(".png"), **SAVE)
        plt.close(fig)
    return path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=REPO / "results" / "presentation" / "hardware_simulation",
    )
    args = parser.parse_args()
    data = load_data()
    delivery = _save_delivery_figure(data, args.output)
    crossings = _save_crossing_figure(data, args.output)
    ratio = _save_ratio_figure(data, args.output)
    print(f"Wrote {delivery}.pdf/.png")
    print(f"Wrote {crossings}.pdf/.png")
    print(f"Wrote {ratio}.pdf/.png")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Build slide-ready NS-3 plots from results/presentation/ns3 (PROJECT_GUIDE.md §8).

Each figure is saved as both a high-resolution PNG and a vector PDF. The presentation CSVs
remain the source of plotted values. Numeric sweeps also export shape-preserving PCHIP curve
samples to interpolated_curve_data.csv; these are labeled as visual interpolation, not new runs.
Captions distinguish simulated results, model checks, and seed ranges from confidence intervals.
"""

from __future__ import annotations

import argparse
import csv
import math
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import MaxNLocator
from scipy.interpolate import PchipInterpolator

REPO = Path(__file__).resolve().parents[1]
DATA = REPO / "results" / "presentation" / "ns3"
OUTPUT = DATA / "figures"

BASE = "#b2182b"
DESIGN = "#2166ac"
INLINE = "#e08214"
GREEN = "#4d9221"
TEAL = "#018571"
PURPLE = "#762a83"
GRAY = "#666666"
LIGHT_GRAY = "#bdbdbd"
CURVE_NOTE = (
    "PCHIP curves (solid lines) use shape-preserving interpolation between shown data points; "
    "they are visual guides, not additional NS-3 runs."
)
CURVE_SAMPLES = 101
CURVE_FIELDS = (
    "figure", "series", "x", "x_unit", "value", "value_unit", "point_type", "source_csv",
)

POLICY_COLORS = {
    "adaptive": DESIGN,
    "adaptive-m20": PURPLE,
    "fixed1": GRAY,
    "fixed4": INLINE,
    "oracle": "#222222",
    "predict": TEAL,
}


class CurveData:
    def __init__(self) -> None:
        self.rows: list[dict[str, str]] = []

    def add(
        self,
        ax: plt.Axes,
        figure: str,
        series: str,
        x: list[float],
        y: list[float],
        color: str,
        source_csv: str,
        x_unit: str,
        value_unit: str,
    ) -> None:
        if len(x) != len(y) or len(x) < 2:
            raise ValueError(f"{figure}/{series} needs at least two paired points")
        points = sorted(zip(x, y, strict=True))
        xs, ys = [point[0] for point in points], [point[1] for point in points]
        if any(not math.isfinite(value) for value in (*xs, *ys)):
            raise ValueError(f"{figure}/{series} contains non-finite data")
        if any(right <= left for left, right in zip(xs[:-1], xs[1:], strict=True)):
            raise ValueError(f"{figure}/{series} x values must be unique")

        self._record(
            figure, series, xs, ys, "observed", source_csv, x_unit, value_unit,
        )
        grid = [
            xs[0] + (xs[-1] - xs[0]) * index / (CURVE_SAMPLES - 1)
            for index in range(CURVE_SAMPLES)
        ]
        values = PchipInterpolator(xs, ys, extrapolate=False)(grid)
        curve_y = [float(value) for value in values]
        if any(not math.isfinite(value) for value in curve_y):
            raise ValueError(f"{figure}/{series} interpolation produced non-finite data")
        ax.plot(grid, curve_y, color=color, linewidth=2, zorder=2)
        self._record(
            figure, series, grid, curve_y, "pchip_interpolated", source_csv, x_unit, value_unit,
        )

    def _record(
        self,
        figure: str,
        series: str,
        x: list[float],
        y: list[float],
        point_type: str,
        source_csv: str,
        x_unit: str,
        value_unit: str,
    ) -> None:
        self.rows.extend(
            {
                "figure": figure,
                "series": series,
                "x": f"{x_value:.12g}",
                "x_unit": x_unit,
                "value": f"{y_value:.12g}",
                "value_unit": value_unit,
                "point_type": point_type,
                "source_csv": source_csv,
            }
            for x_value, y_value in zip(x, y, strict=True)
        )

    def write(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=CURVE_FIELDS)
            writer.writeheader()
            writer.writerows(self.rows)


RC = {
    "font.family": "DejaVu Sans",
    "font.size": 11,
    "axes.titlesize": 12,
    "axes.labelsize": 11,
    "xtick.labelsize": 9.5,
    "ytick.labelsize": 9.5,
    "legend.fontsize": 9.5,
    "figure.titlesize": 18,
    "axes.spines.top": False,
    "axes.spines.right": False,
    "axes.grid": True,
    "grid.alpha": 0.22,
    "grid.linewidth": 0.7,
    "savefig.facecolor": "white",
    "figure.facecolor": "white",
}


def read_rows(filename: str) -> list[dict[str, str]]:
    path = DATA / filename
    with path.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    if not rows:
        raise ValueError(f"No data rows in {path}")
    return rows


def number(row: dict[str, str], field: str) -> float:
    value = float(row[field])
    if not math.isfinite(value):
        raise ValueError(f"Non-finite {field} in row: {row}")
    return value


def rows_for(
    rows: list[dict[str, str]], campaign: str, metric: str
) -> list[dict[str, str]]:
    result = [
        row for row in rows
        if row["campaign"] == campaign and row["metric"] == metric
    ]
    if not result:
        raise ValueError(f"Missing {campaign!r} / {metric!r} rows")
    return result


def styled_axes(ax: plt.Axes) -> None:
    ax.set_axisbelow(True)
    ax.grid(axis="y", color=LIGHT_GRAY)
    ax.grid(axis="x", visible=False)


def save_figure(
    fig: plt.Figure,
    name: str,
    title: str,
    caption: str,
    sources: str,
    output: Path,
    left: float = 0.09,
    hspace: float = 0.2,
    top: float = 0.84,
    bottom: float = 0.22,
) -> None:
    output.mkdir(parents=True, exist_ok=True)
    fig.suptitle(title, x=0.07, y=0.96, ha="left", fontweight="bold")
    fig.text(
        0.07, 0.075, caption, ha="left", va="bottom", fontsize=9.2,
        color="#333333", wrap=True,
    )
    fig.text(
        0.07, 0.035, f"Source: {sources}", ha="left", va="bottom",
        fontsize=8.2, color="#555555",
    )
    fig.subplots_adjust(
        left=left, right=0.97, top=top, bottom=bottom, hspace=hspace,
    )
    png = output / f"{name}.png"
    pdf = output / f"{name}.pdf"
    fig.savefig(png, dpi=220, metadata={"Title": title, "Subject": caption})
    fig.savefig(pdf, metadata={"Title": title, "Subject": caption})
    plt.close(fig)
    print(f"wrote {png} and {pdf}")


def plot_wifi(output: Path, curves: CurveData) -> None:
    rows = read_rows("01_wifi_saturation.csv")
    means = rows_for(rows, "Saturated Wi-Fi model validation", "mean_goodput")
    fig, ax = plt.subplots(figsize=(11, 6.2))
    for mode, color, label, marker in (
        ("broadcast", DESIGN, "No-ACK broadcast", "o"),
        ("unicast", BASE, "ACKed unicast", "s"),
    ):
        points = sorted(
            (row for row in means if f"mode={mode}" in row["scenario"]),
            key=lambda row: int(re.search(r"N=(\d+)", row["scenario"]).group(1)),
        )
        x = [int(re.search(r"N=(\d+)", row["scenario"]).group(1)) for row in points]
        y = [number(row, "value") for row in points]
        yerr = [
            [value - number(row, "lower") for value, row in zip(y, points, strict=True)],
            [number(row, "upper") - value for value, row in zip(y, points, strict=True)],
        ]
        curves.add(
            ax, "01_wifi_saturation", mode, x, y, color, "01_wifi_saturation.csv",
            "stations", "Mb/s",
        )
        ax.errorbar(
            x, y, yerr=yerr, color=color, marker=marker, markersize=6,
            linestyle="none", capsize=3, label=label,
        )
    ax.set_xlabel("Simultaneously active stations, N")
    ax.set_ylabel("Aggregate goodput (Mb/s)")
    ax.xaxis.set_major_locator(MaxNLocator(integer=True, nbins=8))
    ax.legend(frameon=False, loc="best")
    styled_axes(ax)
    save_figure(
        fig, "01_wifi_saturation", "Saturated Wi-Fi: goodput versus station count",
        "802.11a at 6 Mb/s with 1,400-byte payloads. Points are 30-seed means; whiskers show "
        "observed seed minima and maxima, not confidence intervals. Broadcast and unicast use "
        f"Broadcast and unicast use different MAC exchange models. {CURVE_NOTE}",
        "01_wifi_saturation.csv; interpolated_curve_data.csv",
        output,
    )


def plot_model_checks(output: Path, curves: CurveData) -> None:
    rows = read_rows("01_wifi_saturation.csv")
    residuals = rows_for(rows, "Saturated Wi-Fi model validation", "analytic_vs_NS3_goodput_gap")
    fig, axes = plt.subplots(1, 3, figsize=(14, 6.2))

    ax = axes[0]
    for mode, color, label, marker in (
        ("broadcast", DESIGN, "Broadcast", "o"),
        ("unicast", BASE, "Unicast", "s"),
    ):
        points = sorted(
            (row for row in residuals if f"mode={mode}" in row["scenario"]),
            key=lambda row: int(re.search(r"N=(\d+)", row["scenario"]).group(1)),
        )
        x = [int(re.search(r"N=(\d+)", row["scenario"]).group(1)) for row in points]
        y = [number(row, "value") for row in points]
        curves.add(
            ax, "02_model_validation", mode, x, y, color, "01_wifi_saturation.csv",
            "stations", "%",
        )
        ax.scatter(x, y, marker=marker, color=color, label=label, zorder=3)
    ax.axhline(0, color="#222222", linewidth=1)
    ax.set_xlabel("Stations, N")
    ax.set_ylabel("Signed model/NS-3 goodput gap (%)")
    ax.set_title("Analytical model versus NS-3")
    ax.legend(frameon=False)
    styled_axes(ax)

    for ax, metric, title, unit in (
        (
            axes[1], "maximum_goodput_difference",
            "Ma–Chen broadcast goodput", "%",
        ),
        (
            axes[2], "maximum_success_probability_difference",
            "Trace-derived success probability", "%",
        ),
    ):
        check = rows_for(rows, "Saturated Wi-Fi model validation", metric)[0]
        value = number(check, "value")
        ax.barh([0], [value], height=0.38, color=GREEN)
        ax.scatter([value], [0], color="#222222", s=32, zorder=3)
        ax.text(value, 0.25, f"{value:g}{unit}", ha="center", va="bottom", fontsize=11)
        ax.set_xlim(0, value * 1.5)
        ax.set_yticks([])
        ax.set_xlabel("Maximum reported difference (%)")
        ax.set_title(title)
        styled_axes(ax)

    save_figure(
        fig, "02_model_validation", "Wi-Fi model checks against NS-3",
        "Left: signed analytical-to-simulation goodput gaps by station count. Right: reported "
        "maximum differences for two distinct validation metrics; do not compare these "
        f"percentages directly. Left-panel {CURVE_NOTE}",
        "01_wifi_saturation.csv; interpolated_curve_data.csv",
        output,
    )

    burst = rows_for(rows, "Frame-loss validation", "mean_loss_burst_length")[0]
    observed = number(burst, "value")
    expected = 1.055
    fig, ax = plt.subplots(figsize=(8, 5.2))
    ax.axvline(
        expected, color=GRAY, linestyle="--", linewidth=2,
        label="Independent-loss expectation",
    )
    ax.scatter([observed], [0], color=DESIGN, s=100, zorder=3, label="NS-3 trace mean")
    ax.annotate(f"NS-3 mean: {observed:.2f} frames", (observed, 0), xytext=(12, 14),
                textcoords="offset points", fontsize=10)
    ax.set_xlim(1.035, 1.075)
    ax.set_ylim(-0.5, 0.5)
    ax.set_yticks([])
    ax.set_xlabel("Mean consecutive lost-frame burst length (frames)")
    ax.set_title("Collision-loss burst length at capacity")
    ax.legend(frameon=False, loc="lower right")
    styled_axes(ax)
    save_figure(
        fig, "03_frame_loss_check", "Frame-loss assumption: trace check",
        "The traced mean (3,000 neighbour links) is close to the independent-loss expectation. "
        "This supports the approximation only for the tested simulated setting; it is not a "
        "bit-error or real-radio result.",
        "01_wifi_saturation.csv",
        output,
    )


def plot_v95_capacity(output: Path, curves: CurveData) -> None:
    rows = read_rows("02_drone_capacity.csv")
    points: dict[int, tuple[float, float, float, str]] = {}
    per_run: dict[int, float] = {}

    for row in rows:
        if row["metric"] == "interpolated_95_percent_crossing":
            batch = 1 if "per-record signing" in row["scenario"] else 4
            points[batch] = (
                number(row, "value"), number(row, "lower"), number(row, "upper"),
                BASE if batch == 1 else DESIGN,
            )
        elif row["metric"] == "per_run_95_percent_capacity":
            batch = 1 if "per-record signing" in row["scenario"] else 4
            per_run[batch] = number(row, "value")
        elif row["metric"] == "interpolated_capacity_at_V95":
            batch = int(re.search(r"batch=(\d+)", row["scenario"]).group(1))
            points[batch] = (
                number(row, "value"), number(row, "lower"), number(row, "upper"), DESIGN,
            )

    expected_batches = {1, 2, 3, 4, 8}
    if set(points) != expected_batches or set(per_run) != {1, 4}:
        raise ValueError(f"Unexpected capacity sweep: points={set(points)}, per-run={set(per_run)}")

    fig, ax = plt.subplots(figsize=(11, 6.2))
    design_batches = [batch for batch in sorted(points) if batch != 1]
    curves.add(
        ax,
        "04_capacity_v95",
        "AUTHBC batch sizes",
        [float(batch) for batch in design_batches],
        [points[batch][0] for batch in design_batches],
        DESIGN,
        "02_drone_capacity.csv",
        "records/frame",
        "drones",
    )
    for batch in sorted(points):
        value, low, high, color = points[batch]
        ax.errorbar(
            [batch], [value], yerr=[[value - low], [high - value]], fmt="o",
            color=color, markersize=8, capsize=4, linestyle="none", zorder=3,
        )
        ax.annotate(f"{value:.1f}", (batch, value), xytext=(0, 9),
                    textcoords="offset points", ha="center", fontsize=9)
    for batch, value in per_run.items():
        ax.scatter([batch], [value], marker="s", facecolors="none", edgecolors=BASE,
                   linewidths=1.8, s=75, zorder=4)
        ax.annotate(f"N = {value:g}", (batch, value), xytext=(9, -15),
                    textcoords="offset points", fontsize=8.5, color=BASE)
    ax.set_xticks(sorted(points), [str(batch) for batch in sorted(points)])
    ax.set_xlabel("Records per transmitted frame (batch size)")
    ax.set_ylabel("Capacity at mean delivery V = 0.95 (nodes)")
    ax.set_title("Batching and the simulated 95% delivery capacity")
    legend = [
        Line2D([0], [0], marker="o", color=BASE, linestyle="none",
               label="Per-record signing; mean-curve crossing"),
        Line2D([0], [0], marker="o", color=DESIGN, linestyle="none",
               label="Batched signing; mean-curve crossing"),
        Line2D([0], [0], marker="s", markerfacecolor="none", color=BASE,
               linestyle="none", label="Per-run criterion (b = 1 and 4)"),
    ]
    ax.legend(handles=legend, frameon=False, loc="upper left")
    styled_axes(ax)
    save_figure(
        fig, "04_capacity_v95", "Simulated capacity across batch sizes",
        "Circles are interpolated crossings of the mean delivery curve; whiskers are reported "
        "95% intervals. Hollow squares are the stricter per-run capacities for batches 1 and 4. "
        f"Other batch sizes are separate simulated follow-up cases. {CURVE_NOTE}",
        "02_drone_capacity.csv; interpolated_curve_data.csv",
        output,
    )


def plot_capacity_97(output: Path) -> None:
    rows = read_rows("02_drone_capacity.csv")
    actual = rows_for(rows, "Capacity at 97% delivery", "interpolated_capacity")
    predictions = rows_for(rows, "Capacity at 97% delivery", "model_prediction")
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.2))
    ax = axes[0]
    categories = ["C: per-record", "D: batch of four"]
    errors = []
    for index, (sim, model) in enumerate(zip(actual, predictions, strict=True)):
        if sim["scenario"] != model["scenario"]:
            raise ValueError("Capacity prediction and simulation rows are not aligned")
        x_sim, x_model = number(sim, "value"), number(model, "value")
        ax.plot([x_sim, x_model], [index, index], color=LIGHT_GRAY, linewidth=2)
        ax.scatter(x_sim, index - 0.08, color=DESIGN, s=70,
                   label="NS-3 crossing" if index == 0 else None)
        ax.scatter(x_model, index + 0.08, color=INLINE, marker="D", s=58,
                   label="Airtime model" if index == 0 else None)
        match = re.search(r"signed error is ([+-]?[\d.]+%)", model["comment"])
        if not match:
            raise ValueError(f"Missing model-error annotation: {model['comment']}")
        errors.append(float(match.group(1).rstrip("%")))
    ax.set_yticks(range(len(categories)), categories)
    ax.set_xlabel("Interpolated capacity at 97% delivery (nodes)")
    ax.set_title("Capacity estimates")
    ax.legend(frameon=False, loc="center")
    styled_axes(ax)

    error_ax = axes[1]
    for index, error in enumerate(errors):
        error_ax.scatter([error], [index], color=GREEN, s=75, zorder=3)
        error_ax.annotate(
            f"{error:+.2f}%", (error, index), xytext=(0, 10),
            textcoords="offset points", ha="center", fontsize=9,
        )
    error_ax.axvline(0, color="#222222", linewidth=1)
    error_ax.set_yticks(range(len(categories)), categories)
    error_ax.set_xlim(-1, 1)
    error_ax.set_xlabel("Signed model prediction error (%)")
    error_ax.set_title("Prediction error")
    styled_axes(error_ax)
    save_figure(
        fig, "05_capacity_v97_model", "Capacity model check at 97% delivery",
        "Left: paired interpolated capacities (C = 27.56 vs 27.53; D = 97.30 vs 97.89 nodes). "
        "Right: signed prediction errors as reported in the source data. These are interpolated "
        "crossings, not directly deployable integer fleet sizes.",
        "02_drone_capacity.csv",
        output,
        left=0.22,
    )


def plot_delay(output: Path, curves: CurveData) -> None:
    rows = read_rows("03_delay_under_load.csv")
    campaign = "Delay under offered load"
    metrics = (
        ("delivery_fraction", "Delivery fraction", "Fraction of offered frames delivered"),
        ("95th_percentile_end_to_end_delay", "95th-percentile delay", "End-to-end delay (ms)"),
        (
            "saturation_channel_utilisation",
            "Offered load / saturation capacity",
            "Utilisation ratio",
        ),
    )
    fig, axes = plt.subplots(1, 3, figsize=(14, 6.2))
    for ax, (metric, title, ylabel) in zip(axes, metrics, strict=True):
        points = rows_for(rows, campaign, metric)
        points.sort(key=lambda row: float(re.search(
            r"offered=([\d.]+) frames/s/node", row["scenario"]
        ).group(1)))
        x = [float(re.search(r"offered=([\d.]+) frames/s/node", row["scenario"]).group(1))
             for row in points]
        y = [number(row, "value") for row in points]
        unit = "fraction" if metric == "delivery_fraction" else (
            "ratio" if metric == "saturation_channel_utilisation" else "ms"
        )
        curves.add(
            ax, "06_delay_under_load", metric, x, y, DESIGN, "03_delay_under_load.csv",
            "frames/s/node", unit,
        )
        ax.scatter(x, y, color=DESIGN, marker="o", s=32, zorder=3)
        if metric == "delivery_fraction":
            ax.axhline(0.95, color=BASE, linestyle="--", linewidth=1.5, label="V = 0.95 target")
            ax.set_ylim(0.90, 1.01)
            ax.legend(frameon=False, loc="lower left")
        elif metric == "saturation_channel_utilisation":
            ax.axhline(1.0, color=BASE, linestyle="--", linewidth=1.5, label="Saturation boundary")
            ax.legend(frameon=False, loc="upper left")
        ax.set_xlabel("Offered traffic (frames/s/node)")
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        styled_axes(ax)
    save_figure(
        fig, "06_delay_under_load", "Delivery, delay, and load under offered traffic",
        "N = 50 broadcast nodes with 288-byte frames. Utilisation is offered load divided by "
        "model saturation capacity, not a delivery probability. Delay runs from MAC-queue handoff "
        f"to reception and includes queueing and channel access. {CURVE_NOTE}",
        "03_delay_under_load.csv; interpolated_curve_data.csv",
        output,
    )


def plot_age_freshness(output: Path) -> None:
    rows = read_rows("03_delay_under_load.csv")
    age = [
        ("mean_peak_age", "Mean peak age", 87.7, "ms"),
        ("updates_over_deadline", "Updates over deadline", 4.7, "%"),
    ]
    fig, axes = plt.subplots(1, 2, figsize=(10, 5.6))
    values = [number(rows_for(rows, "Age under loss", metric)[0], "value") for metric, *_ in age]
    axes[0].bar([0], [values[0]], color=DESIGN, width=0.48)
    axes[0].axhline(100, color=BASE, linestyle="--", linewidth=1.5, label="100 ms deadline")
    axes[0].text(0, values[0] + 4, f"{values[0]:.1f} ms", ha="center", fontsize=10)
    axes[0].set_xticks([0], ["Mean peak age"])
    axes[0].set_ylabel("Age (ms)")
    axes[0].set_title("Age under 5% frame loss")
    axes[0].set_ylim(0, 120)
    axes[0].legend(frameon=False, loc="upper right")
    styled_axes(axes[0])

    axes[1].bar([0], [values[1]], color=INLINE, width=0.48)
    axes[1].text(0, values[1] + 0.5, f"{values[1]:.1f}%", ha="center", fontsize=10)
    axes[1].set_xticks([0], ["Updates beyond 100 ms"])
    axes[1].set_ylabel("Updates (%)")
    axes[1].set_title("Deadline exceedance")
    axes[1].set_ylim(0, max(8, values[1] * 1.35))
    styled_axes(axes[1])
    save_figure(
        fig, "07_age_under_loss", "Freshness under loss: a mean can hide a tail",
        "At 100 records/s and a 100 ms deadline, the mean peak age was 87.7 ms, yet 4.7% of "
        "updates exceeded the deadline. The 100 ms line is a deadline reference, not a guarantee "
        "that every update meets it.",
        "03_delay_under_load.csv",
        output,
    )

    freshness_rows = [
        row for row in rows if row["campaign"] == "Freshness budget"
    ]
    if len(freshness_rows) != 3:
        raise ValueError(f"Expected three freshness budget points, got {len(freshness_rows)}")
    fig, ax = plt.subplots(figsize=(9, 5.5))
    labels = ["Batch of four\nmean", "Batch of four\nreported worst", "BLS\nreported total"]
    values = [number(row, "value") for row in freshness_rows]
    colors = [DESIGN, DESIGN, INLINE]
    ax.bar(range(len(values)), values, color=colors, width=0.55)
    ax.axhline(100, color=BASE, linestyle="--", linewidth=1.6, label="100 ms deadline")
    for index, value in enumerate(values):
        ax.text(index, value + 1.5, f"{value:.1f} ms", ha="center", fontsize=10)
    ax.set_xticks(range(len(labels)), labels)
    ax.set_ylabel("Reported end-to-end freshness (ms)")
    ax.set_ylim(0, 112)
    ax.set_title("Reported freshness budget at the 100 ms operating point")
    ax.legend(frameon=False, loc="upper left")
    styled_axes(ax)
    save_figure(
        fig, "08_freshness_budget", "Reported freshness budget",
        "The accounting combines simulated channel delay with measured verification time. "
        "It describes the tested operating point, not a deployment-wide worst-case guarantee.",
        "03_delay_under_load.csv",
        output,
    )


def plot_spatial(output: Path, curves: CurveData) -> None:
    rows = read_rows("04_spatial_mobility.csv")
    crossings = rows_for(rows, "Spatial and mobility capacity", "interpolated_V95_node_crossing")
    fig, axes = plt.subplots(1, 3, figsize=(15, 6.3))

    ax = axes[0]
    radius_rows: dict[str, list[tuple[int, dict[str, str]]]] = {}
    for row in crossings:
        match = re.fullmatch(r"s1-r(\d+); configuration=(\w+)", row["scenario"])
        if match:
            radius, config = int(match.group(1)), match.group(2)
            radius_rows.setdefault(config, []).append((radius, row))
    for config, color, label, marker in (
        ("base", BASE, "Per-record baseline", "s"),
        ("inline4", INLINE, "Four inline signatures", "D"),
        ("design", DESIGN, "AUTHBC design", "o"),
    ):
        points = sorted(radius_rows.get(config, []))
        if not points:
            raise ValueError(f"Missing spatial radius data for {config}")
        x = [radius for radius, _ in points]
        y = [number(row, "value") for _, row in points]
        curves.add(
            ax, "09_spatial_mobility", f"radius / {config}", x, y, color,
            "04_spatial_mobility.csv", "m", "drones",
        )
        yerr = [
            [value - number(row, "lower") for value, (_, row) in zip(y, points, strict=True)],
            [number(row, "upper") - value for value, (_, row) in zip(y, points, strict=True)],
        ]
        ax.errorbar(x, y, yerr=yerr, color=color, marker=marker, linestyle="none",
                    markersize=5, capsize=2, label=label, zorder=3)
    ax.set_xlabel("Disc radius (m)")
    ax.set_ylabel("Interpolated capacity at V = 0.95 (nodes)")
    ax.set_title("Spatial spread")
    ax.legend(frameon=False, fontsize=8, loc="upper left")
    styled_axes(ax)

    ax = axes[1]
    motion: dict[str, list[tuple[int, dict[str, str]]]] = {}
    for row in crossings:
        match = re.fullmatch(r"gm-r1000-v(\d+); configuration=(\w+)", row["scenario"])
        if match:
            speed, config = int(match.group(1)), match.group(2)
            motion.setdefault(config, []).append((speed, row))
    for config, color, label, marker in (
        ("base", BASE, "Per-record baseline", "s"),
        ("design", DESIGN, "AUTHBC design", "o"),
    ):
        points = sorted(motion.get(config, []))
        x = [speed for speed, _ in points]
        y = [number(row, "value") for _, row in points]
        curves.add(
            ax, "09_spatial_mobility", f"motion / {config}", x, y, color,
            "04_spatial_mobility.csv", "m/s", "drones",
        )
        yerr = [
            [value - number(row, "lower") for value, (_, row) in zip(y, points, strict=True)],
            [number(row, "upper") - value for value, (_, row) in zip(y, points, strict=True)],
        ]
        ax.errorbar(x, y, yerr=yerr, color=color, marker=marker, linestyle="none",
                    markersize=5, capsize=2, label=label, zorder=3)
    ax.set_xlabel("Gauss–Markov speed setting (m/s)")
    ax.set_ylabel("Interpolated capacity at V = 0.95 (nodes)")
    ax.set_title("Motion at 1 km radius")
    ax.legend(frameon=False, fontsize=8, loc="best")
    styled_axes(ax)

    ax = axes[2]
    unequal = rows_for(rows, "Unequal-power and capture capacity", "interpolated_V95_node_crossing")
    points = []
    for row in unequal:
        match = re.fullmatch(r"([CD]), (\d+) m", row["scenario"])
        if match:
            role, distance = match.group(1), int(match.group(2))
            points.append((distance, role, row))
    for role, color, label, marker in (
        ("C", BASE, "Per-record baseline", "s"),
        ("D", DESIGN, "AUTHBC design", "o"),
    ):
        selected = sorted(
            (distance, row) for distance, item_role, row in points if item_role == role
        )
        x = [distance for distance, _ in selected]
        y = [number(row, "value") for _, row in selected]
        curves.add(
            ax, "09_spatial_mobility", f"node separation / {role}", x, y, color,
            "04_spatial_mobility.csv", "m", "drones",
        )
        yerr = [
            [value - number(row, "lower") for value, (_, row) in zip(y, selected, strict=True)],
            [number(row, "upper") - value for value, (_, row) in zip(y, selected, strict=True)],
        ]
        ax.errorbar(x, y, yerr=yerr, color=color, marker=marker, linestyle="none",
                    markersize=6, capsize=3, label=label, zorder=3)
    ax.set_xlabel("Node separation (m)")
    ax.set_ylabel("Interpolated capacity at V = 0.95 (nodes)")
    ax.set_title("Near-field layouts")
    ax.legend(frameon=False, fontsize=8, loc="best")
    styled_axes(ax)

    save_figure(
        fig, "09_spatial_mobility", "Capacity under spatial spread, motion, and layout changes",
        "Points are interpolated NS-3 delivery crossings; whiskers are reported across-seed "
        "intervals. The 1 km panel shows total nodes, not only in-range neighbours. Mobility is "
        f"Gauss–Markov motion without Doppler or time-correlated fading. {CURVE_NOTE}",
        "04_spatial_mobility.csv; interpolated_curve_data.csv",
        output,
    )


def plot_adaptive(output: Path) -> None:
    rows = read_rows("05_adaptive_batching.csv")
    scenarios = ["merge", "mobile", "ramp"]
    metrics = (
        ("fraction_of_windows_with_V_at_least_0_95", "Windows meeting V ≥ 0.95", "Fraction"),
        (
            "mean_peak_age_p95_across_seeds",
            "Mean per-run 95th-percentile peak age",
            "Peak age (ms)",
        ),
    )
    fig, axes = plt.subplots(3, 2, figsize=(13, 11.5))
    for row_index, scenario in enumerate(scenarios):
        scenario_rows = [
            row for row in rows if row["scenario"].startswith(scenario + "; policy=")
        ]
        policies = sorted(
            {row["scenario"].split("; policy=", 1)[1] for row in scenario_rows},
            key=lambda policy: list(POLICY_COLORS).index(policy)
            if policy in POLICY_COLORS else len(POLICY_COLORS),
        )
        if not scenario_rows:
            raise ValueError(f"Missing adaptive-batching scenario {scenario}")
        for column, (metric, title, ylabel) in enumerate(metrics):
            ax = axes[row_index, column]
            points = []
            for policy in policies:
                row = next(
                    item for item in scenario_rows
                    if item["scenario"].endswith(f"policy={policy}") and item["metric"] == metric
                )
                points.append((policy, row))
            positions = list(range(len(points)))
            for position, (policy, row) in zip(positions, points, strict=True):
                value = number(row, "value")
                low, high = number(row, "lower"), number(row, "upper")
                ax.errorbar(
                    [position], [value], yerr=[[value - low], [high - value]],
                    fmt="o", color=POLICY_COLORS.get(policy, GRAY), markersize=6,
                    capsize=3, linewidth=1.3,
                )
            if metric == "fraction_of_windows_with_V_at_least_0_95":
                ax.axhline(0.95, color=BASE, linestyle="--", linewidth=1.2)
                ax.set_ylim(-0.04, 1.04)
            else:
                ax.axhline(100, color=BASE, linestyle="--", linewidth=1.2)
            ax.set_xticks(positions, [policy for policy, _ in points], fontsize=8.5)
            ax.set_ylabel(ylabel)
            ax.set_title(f"{scenario.title()}: {title}")
            styled_axes(ax)
    fig.set_size_inches(13, 11.5)
    fig.legend(
        handles=[
            Line2D([0], [0], color=POLICY_COLORS[policy], marker="o", linestyle="none",
                   label=policy)
            for policy in POLICY_COLORS
        ],
        frameon=False, loc="upper center", bbox_to_anchor=(0.52, 0.89), ncol=6,
    )
    save_figure(
        fig, "10_adaptive_batching", "Adaptive batching: delivery windows and peak age",
        "Each point is the across-seed summary; whiskers show the reported seed range. The dashed "
        "lines mark V = 0.95 and 100 ms. Peak-age percentiles can exceed the deadline even when "
        "most delivery windows meet the reliability target.",
        "05_adaptive_batching.csv",
        output,
        hspace=0.65,
        top=0.80,
        bottom=0.24,
    )


def plot_phy(output: Path, curves: CurveData) -> None:
    rows = read_rows("06_phy_and_schemes.csv")
    points = rows_for(rows, "Other PHY rates", "interpolated_V95_node_crossing")
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.2))
    for ax, standard, title in (
        (axes[0], "80211a", "802.11a"),
        (axes[1], "80211p", "802.11p"),
    ):
        for role, color, label, marker in (
            ("base", BASE, "Per-record baseline", "s"),
            ("design", DESIGN, "AUTHBC design", "o"),
        ):
            selected = []
            for row in points:
                match = re.fullmatch(
                    r"(80211[ap]) at ([\d.]+) Mb/s; (base|design); frame=(\d+) B",
                    row["scenario"],
                )
                if match and match.group(1) == standard and match.group(3) == role:
                    selected.append((float(match.group(2)), row))
            selected.sort(key=lambda item: item[0])
            x = [rate for rate, _ in selected]
            y = [number(row, "value") for _, row in selected]
            curves.add(
                ax, "11_phy_capacity", f"{standard} / {role}", x, y, color,
                "06_phy_and_schemes.csv", "Mb/s", "drones",
            )
            yerr = [
                [value - number(row, "lower") for value, (_, row) in zip(y, selected, strict=True)],
                [number(row, "upper") - value for value, (_, row) in zip(y, selected, strict=True)],
            ]
            ax.errorbar(x, y, yerr=yerr, color=color, marker=marker, linestyle="none",
                        markersize=6, capsize=3, label=label, zorder=3)
        ax.set_xlabel("PHY rate (Mb/s)")
        ax.set_ylabel("Interpolated capacity at V = 0.95 (nodes)")
        ax.set_title(title)
        ax.legend(frameon=False, loc="upper left")
        styled_axes(ax)
    save_figure(
        fig, "11_phy_capacity", "Capacity across 802.11 PHY rates",
        "Interpolated NS-3 crossings for the per-record and AUTHBC configurations. Whiskers show "
        f"the reported intervals. Rates are compared within each standard. {CURVE_NOTE}",
        "06_phy_and_schemes.csv; interpolated_curve_data.csv",
        output,
    )


def plot_phy_model_error(output: Path, curves: CurveData) -> None:
    rows = read_rows("06_phy_and_schemes.csv")
    points = rows_for(rows, "Other PHY rates", "model_prediction_error")
    fig, axes = plt.subplots(1, 2, figsize=(12, 6.2))
    for ax, standard, title in (
        (axes[0], "80211a", "802.11a"),
        (axes[1], "80211p", "802.11p"),
    ):
        for role, color, label, marker in (
            ("base", BASE, "Per-record baseline", "s"),
            ("design", DESIGN, "AUTHBC design", "o"),
        ):
            selected = []
            for row in points:
                match = re.fullmatch(
                    r"(80211[ap]) at ([\d.]+) Mb/s; (base|design); frame=(\d+) B",
                    row["scenario"],
                )
                if match and match.group(1) == standard and match.group(3) == role:
                    selected.append((float(match.group(2)), row))
            selected.sort(key=lambda item: item[0])
            x = [rate for rate, _ in selected]
            y = [number(row, "value") for _, row in selected]
            curves.add(
                ax, "12_phy_model_error", f"{standard} / {role}", x, y, color,
                "06_phy_and_schemes.csv", "Mb/s", "%",
            )
            ax.scatter(x, y, color=color, marker=marker, label=label, zorder=3)
        ax.axhline(0, color="#222222", linewidth=1)
        ax.set_xlabel("PHY rate (Mb/s)")
        ax.set_ylabel("Signed model prediction error (%)")
        ax.set_title(title)
        ax.legend(frameon=False, loc="best")
        styled_axes(ax)
    save_figure(
        fig, "12_phy_model_error", "Airtime-model error across PHY rates",
        "Signed errors are shown as recorded in the comparison data; negative values mean the "
        "model overpredicted simulated capacity. The high-rate 802.11a points are outside the "
        f"model's stated calibration band. {CURVE_NOTE}",
        "06_phy_and_schemes.csv; interpolated_curve_data.csv",
        output,
    )


def plot_schemes(output: Path) -> None:
    rows = read_rows("06_phy_and_schemes.csv")
    stream = rows_for(rows, "Stream-signing comparison", "interpolated_V95_node_crossing")
    stream.sort(key=lambda row: number(row, "value"))
    fig, ax = plt.subplots(figsize=(11, 6.5))
    names = [row["scenario"] for row in stream]
    values = [number(row, "value") for row in stream]
    colors = [DESIGN if name == "AUTHBC" else BASE for name in names]
    positions = list(range(len(names)))
    ax.barh(positions, values, color=colors, height=0.62)
    for position, value in zip(positions, values, strict=True):
        ax.text(value + 1.5, position, f"{value:.1f}", va="center", fontsize=10)
    ax.set_yticks(positions, names)
    ax.set_xlabel("Interpolated capacity at V = 0.95 (drones)")
    ax.set_title("Stream-signing capacity comparison")
    ax.set_xlim(0, max(values) * 1.18)
    ax.legend(
        handles=[
            Line2D([0], [0], color=BASE, linewidth=8, label="Per-record / stream baseline"),
            Line2D([0], [0], color=DESIGN, linewidth=8, label="AUTHBC"),
        ],
        frameon=False, loc="lower right",
    )
    styled_axes(ax)
    save_figure(
        fig, "13_stream_scheme_capacity", "Stream-signing schemes: capacity comparison",
        "Reported interpolated simulation crossings. Most schemes send one frame per record; "
        "AUTHBC batches records, so this is a system-capacity comparison, not a comparison of "
        "cryptographic verification speed.",
        "06_phy_and_schemes.csv",
        output,
        left=0.23,
    )


def plot_sensitivity(output: Path) -> None:
    rows = read_rows("06_phy_and_schemes.csv")
    cw_drop = rows_for(rows, "Contention-window sensitivity", "maximum_capacity_reduction")[0]
    cw_ratio = rows_for(
        rows, "Contention-window sensitivity", "design_to_baseline_capacity_ratio"
    )[0]
    b_check = rows_for(rows, "802.11b model check", "maximum_model_to_NS3_difference")[0]
    fig, axes = plt.subplots(1, 3, figsize=(13, 5.6))

    drop = number(cw_drop, "value")
    axes[0].barh([0], [drop], color=INLINE, height=0.42)
    axes[0].text(drop + 1, 0, f"up to {drop:.0f}%", va="center")
    axes[0].set_xlim(0, 40)
    axes[0].set_yticks([])
    axes[0].set_xlabel("Maximum capacity reduction (%)")
    axes[0].set_title("Smaller contention windows")
    styled_axes(axes[0])

    low, high = (float(value) for value in cw_ratio["value"].split("–"))
    axes[1].hlines(0, low, high, color=DESIGN, linewidth=5)
    axes[1].scatter([low, high], [0, 0], color=DESIGN, s=40)
    axes[1].axvline(3.53, color=BASE, linestyle="--", linewidth=1.5, label="Reference: 3.53")
    axes[1].set_xlim(3.4, 3.65)
    axes[1].set_yticks([])
    axes[1].set_xlabel("Design / baseline capacity ratio")
    axes[1].set_title("Relative gain retained")
    axes[1].legend(frameon=False, fontsize=8, loc="upper left")
    styled_axes(axes[1])

    error = number(b_check, "value")
    axes[2].axvline(0, color="#222222", linewidth=1)
    axes[2].scatter([error], [0], color=GREEN, s=80)
    axes[2].annotate(f"{error:g}%", (error, 0), xytext=(0, 12),
                     textcoords="offset points", ha="center")
    axes[2].set_xlim(-2, 2)
    axes[2].set_yticks([])
    axes[2].set_xlabel("Maximum model-to-NS-3 difference (%)")
    axes[2].set_title("802.11b model check")
    styled_axes(axes[2])
    save_figure(
        fig, "14_sensitivity_checks", "Robustness checks across contention settings and PHY",
        "The absolute capacity fell when contention windows were reduced, while the design-to-"
        "baseline ratio stayed near its reference. The 802.11b result is a separate model check.",
        "06_phy_and_schemes.csv",
        output,
    )


def plot_lora(output: Path, curves: CurveData) -> None:
    rows = read_rows("07_lorawan_capacity.csv")
    points = rows_for(rows, "LoRaWAN capacity", "mean_delivery_fraction")
    points.sort(key=lambda row: int(re.match(r"(\d+) devices", row["scenario"]).group(1)))
    x = [int(re.match(r"(\d+) devices", row["scenario"]).group(1)) for row in points]
    y = [number(row, "value") for row in points]
    yerr = [
        [value - number(row, "lower") for value, row in zip(y, points, strict=True)],
        [number(row, "upper") - value for value, row in zip(y, points, strict=True)],
    ]
    fig, ax = plt.subplots(figsize=(10.5, 6))
    curves.add(
        ax, "15_lorawan_capacity", "mean delivery", [float(value) for value in x], y,
        DESIGN, "07_lorawan_capacity.csv", "devices", "fraction",
    )
    ax.errorbar(x, y, yerr=yerr, color=DESIGN, marker="o", linestyle="none",
                markersize=7, capsize=4, label="30-seed mean and observed range", zorder=3)
    ax.axhline(0.95, color=BASE, linestyle="--", linewidth=1.6, label="V = 0.95 target")
    ax.axvline(3, color=GRAY, linestyle=":", linewidth=1.2)
    ax.annotate(
        "Mean crossing: 3 devices\n26/30 seeds meet target",
        (3, 0.95), xytext=(15, 20), textcoords="offset points",
        fontsize=9, color="#333333",
    )
    ax.set_xlabel("Simultaneous devices")
    ax.set_ylabel("Delivered frame fraction")
    ax.set_xticks(x)
    ax.set_ylim(0.2, 1.08)
    ax.set_title("LoRaWAN DR5: delivery versus device count")
    ax.text(2.15, 0.925, "V = 0.95 target", color=BASE, fontsize=9, va="top")
    ax.text(6.8, 0.68, "Mean delivered fraction", color=DESIGN, fontsize=9)
    styled_axes(ax)
    save_figure(
        fig, "15_lorawan_capacity", "LoRaWAN capacity in the simulated gateway setting",
        "DR5, one channel, one demodulation path, no capture. Error bars show observed seed "
        "minima and maxima, not confidence intervals. Three devices meet the mean V = 0.95 "
        f"criterion, but the per-seed spread is substantial; the result is configuration-specific. "
        f"{CURVE_NOTE}",
        "07_lorawan_capacity.csv; interpolated_curve_data.csv",
        output,
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output",
        type=Path,
        default=OUTPUT,
        help=f"directory for PNG and PDF figures (default: {OUTPUT})",
    )
    args = parser.parse_args()
    curves = CurveData()
    with plt.rc_context(RC):
        plot_wifi(args.output, curves)
        plot_model_checks(args.output, curves)
        plot_v95_capacity(args.output, curves)
        plot_capacity_97(args.output)
        plot_delay(args.output, curves)
        plot_age_freshness(args.output)
        plot_spatial(args.output, curves)
        plot_adaptive(args.output)
        plot_phy(args.output, curves)
        plot_phy_model_error(args.output, curves)
        plot_schemes(args.output)
        plot_sensitivity(args.output)
        plot_lora(args.output, curves)
    curve_csv = args.output.parent / "interpolated_curve_data.csv"
    curves.write(curve_csv)
    print(f"wrote {curve_csv}")


if __name__ == "__main__":
    main()

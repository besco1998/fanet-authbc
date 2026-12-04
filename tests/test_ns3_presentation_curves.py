"""Interpolated presentation curves must remain traceable to their source points."""

from __future__ import annotations

import csv
import subprocess
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]


def test_presentation_generator_exports_bounded_pchip_curves(tmp_path):
    output = tmp_path / "figures"
    process = subprocess.run(
        [
            sys.executable,
            str(REPO / "analysis" / "plot_ns3_presentation.py"),
            "--output",
            str(output),
        ],
        cwd=REPO,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert process.returncode == 0, process.stderr

    curve_file = tmp_path / "interpolated_curve_data.csv"
    assert curve_file.is_file()
    with curve_file.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        assert reader.fieldnames == [
            "figure", "series", "x", "x_unit", "value", "value_unit", "point_type",
            "source_csv",
        ]
        rows = list(reader)

    assert rows
    assert {row["point_type"] for row in rows} == {"observed", "pchip_interpolated"}
    assert {row["figure"] for row in rows} == {
        "01_wifi_saturation",
        "02_model_validation",
        "04_capacity_v95",
        "06_delay_under_load",
        "09_spatial_mobility",
        "11_phy_capacity",
        "12_phy_model_error",
        "15_lorawan_capacity",
    }
    wifi = [
        row for row in rows
        if row["figure"] == "01_wifi_saturation" and row["series"] == "broadcast"
    ]
    observed = [row for row in wifi if row["point_type"] == "observed"]
    interpolated = [row for row in wifi if row["point_type"] == "pchip_interpolated"]
    assert len(observed) == 5
    assert len(interpolated) == 101
    observed_x = [float(row["x"]) for row in observed]
    curve_x = [float(row["x"]) for row in interpolated]
    assert min(curve_x) == min(observed_x)
    assert max(curve_x) == max(observed_x)
    observed_y = {float(row["x"]): float(row["value"]) for row in observed}
    for row in (interpolated[0], interpolated[-1]):
        assert float(row["value"]) == observed_y[float(row["x"])]
    assert all(row["source_csv"] == "01_wifi_saturation.csv" for row in wifi)
    assert all(row["x_unit"] == "stations" and row["value_unit"] == "Mb/s" for row in wifi)

    groups: dict[tuple[str, str], list[dict[str, str]]] = {}
    for row in rows:
        groups.setdefault((row["figure"], row["series"]), []).append(row)
    for group in groups.values():
        measured = [row for row in group if row["point_type"] == "observed"]
        curve = [row for row in group if row["point_type"] == "pchip_interpolated"]
        measured_x = [float(row["x"]) for row in measured]
        measured_y = [float(row["value"]) for row in measured]
        curve_x = [float(row["x"]) for row in curve]
        curve_y = [float(row["value"]) for row in curve]
        assert len(measured) >= 2
        assert len(curve) == 101
        assert min(curve_x) == min(measured_x)
        assert max(curve_x) == max(measured_x)
        assert min(measured_y) <= min(curve_y) <= max(curve_y) <= max(measured_y)

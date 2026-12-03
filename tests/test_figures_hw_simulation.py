"""Hardware and NS-3 figures use only valid, matching W1 results."""

from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "figures_hw_simulation", REPO / "analysis" / "figures_hw_simulation.py"
)
assert SPEC is not None and SPEC.loader is not None
figures = importlib.util.module_from_spec(SPEC)
sys.modules["figures_hw_simulation"] = figures
SPEC.loader.exec_module(figures)


def test_comparison_uses_registered_simulation_and_valid_hardware_results() -> None:
    data = figures.load_data()

    assert {point.design for point in data.simulation} == {
        "Per-record (146 B)",
        "AUTHBC (173 B)",
    }
    assert all(point.samples == 30 for point in data.simulation)
    assert {point.series for point in data.hardware} == {"Hardware (3 sessions)"}
    assert all(point.samples == 3 for point in data.hardware)
    assert all(point.low <= point.value <= point.high for point in data.hardware)
    assert len(data.hardware) == 8

    crossing_values = {
        (point.design, point.series): point.value for point in data.crossings
    }
    assert crossing_values[("Per-record (146 B)", "Model")] == 9.65
    assert crossing_values[("Per-record (146 B)", "NS-3")] == pytest.approx(9.72, abs=0.01)
    assert crossing_values[("AUTHBC (173 B)", "Model")] == 31.12
    assert crossing_values[("AUTHBC (173 B)", "NS-3")] == pytest.approx(31.05, abs=0.02)
    assert crossing_values[("Per-record (146 B)", "W1j")] == 9.294
    assert crossing_values[("Per-record (146 B)", "W1k")] == 9.373
    assert crossing_values[("Per-record (146 B)", "W1n-s2")] == 9.434
    assert crossing_values[("AUTHBC (173 B)", "W1j")] == 30.484
    assert crossing_values[("AUTHBC (173 B)", "W1k")] == 30.665
    assert crossing_values[("AUTHBC (173 B)", "W1n-s2")] == 31.108


def test_script_writes_vector_and_high_resolution_figures(tmp_path: Path) -> None:
    result = subprocess.run(
        [
            sys.executable,
            str(REPO / "analysis" / "figures_hw_simulation.py"),
            "--output",
            str(tmp_path),
        ],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )

    assert result.returncode == 0, result.stderr
    before: dict[str, bytes] = {}
    for name in (
        "w1_hardware_vs_ns3_delivery",
        "w1_hardware_vs_ns3_crossings",
        "w1_hardware_vs_ns3_ratio",
    ):
        pdf = tmp_path / f"{name}.pdf"
        png = tmp_path / f"{name}.png"
        assert pdf.is_file() and pdf.stat().st_size > 1_000
        assert png.is_file() and png.stat().st_size > 1_000
        before[pdf.name] = pdf.read_bytes()
        before[png.name] = png.read_bytes()
        assert b"/CreationDate" not in before[pdf.name]

    repeat = subprocess.run(
        [
            sys.executable,
            str(REPO / "analysis" / "figures_hw_simulation.py"),
            "--output",
            str(tmp_path),
        ],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=False,
        timeout=120,
    )
    assert repeat.returncode == 0, repeat.stderr
    assert {name: (tmp_path / name).read_bytes() for name in before} == before

"""V1b and HS1 (`analysis/v1b.py`) and C2's calibration (`analysis/c2_calibrate.py`), fixed before
the session: the plan holds the registered windows; the predictions rise with the load where they
are scored; the calibration recovers a known window and zero share from synthetic histograms."""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]

import c2_calibrate as cc  # noqa: E402
import v1b  # noqa: E402


def _lines() -> list[str]:
    return [ln for ln in v1b.PLAN.read_text().splitlines() if ln and not ln.startswith("#")]


def test_the_plan_holds_every_registered_window() -> None:
    lines = _lines()
    assert lines[0].endswith("1:1500,2:1500,3:1500")
    assert sum(ln.startswith("ABC ") for ln in lines) == 3 * v1b.ROUNDS
    sweep = [ln for ln in lines if ln[0] in "PA" and ln.split()[0][1:].isdigit()]
    assert len(sweep) == len(v1b.SWEEP) * v1b.SWEEP_WINDOWS
    assert all(ln.split()[3] == "1,2,3" for ln in sweep)


def test_predictions_rise_with_load_where_scored() -> None:
    for g in ("ABC", "P", "A"):
        rows = [r for r in v1b._predictions() if r["label"].startswith(g)
                and float(r["u"]) < v1b.U_SCORED_MAX]
        loss = [float(r["sim_loss"]) for r in sorted(rows, key=lambda r: float(r["u"]))]
        assert loss == sorted(loss) and len(loss) >= 3


def test_per_board_rate_is_n_over_three_nodes() -> None:
    assert v1b.per_board(50.0, 9) == 150.0
    assert v1b.per_board(12.5, 31) == 129.167


def test_calibration_recovers_window_and_zero_share() -> None:
    pi4 = {s + 2: 100 for s in range(16)} | {20: 3}      # uniform 16 counted from 2 slots later
    pi3 = {0: 900} | {s: 4 for s in range(1, 26)}
    obs = {87.0: {("pi4", "defer_fresh"): pi4, ("pi4", "defer_frozen"): {3: 5},
                  ("pi3", "defer_fresh"): pi3, ("pi3", "defer_frozen"): {0: 7, 2: 3}}}
    cal = cc.calibrate(obs, {"pi4": 94.0, "pi3": 91.0})
    assert cal["pi4"]["w_defer"] == 16 and cal["pi4"]["slot_shift"] == 2
    assert abs(cal["pi4"]["q0_fresh"] - 100 / 1603) < 1e-4
    assert abs(cal["pi3"]["q0_fresh"] - 0.9) < 1e-3
    assert cal["pi3"]["frozen_slot0"] == 0.7

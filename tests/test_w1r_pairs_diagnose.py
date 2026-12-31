"""The two-board diagnosis (`analysis/w1r_pairs_diagnose.py`): waits recovered through clock offset
and drift, the draw's shape through a flat background, and the simulator's two new options."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]

import w1r_pairs_diagnose as wp  # noqa: E402

from authbc.sim import dcf_matched as dm  # noqa: E402

KW = {"slot_s": 20e-6, "delta_s": 4e-6, "sim_time_s": 20.0}


def test_waits_survive_offset_and_drift() -> None:
    rng = np.random.default_rng(1)
    offered = np.sort(rng.uniform(0, 25, 5000))
    true = np.where(rng.random(5000) < 0.5, 0.0, rng.exponential(1.5, 5000))    # ms
    got = wp.waits(offered * (1 + 20e-6) + 7.0 + true / 1e3, offered)
    assert got == pytest.approx(true, abs=0.05)     # 20 ppm over a 2.5 s block: 50 µs


def test_draw_shape_removes_a_flat_background() -> None:
    slots = [0] * 500 + [s for s in range(1, 14) for _ in range(40)] + list(range(33)) * 30
    shape = wp.draw_shape(slots, 14)
    assert shape == pytest.approx((500 / 1020, *[40 / 1020] * 13))


def test_equal_rates_are_the_default() -> None:
    r = [dm.StationRule(50e-6, (0.5, 0.5), (0.5, 0.5))] * 2
    assert dm.run(r, 200.0, 1e-3, **KW) == dm.run(r, 200.0, 1e-3, rates=[200.0, 200.0], **KW)
    with pytest.raises(ValueError):
        dm.run(r, 200.0, 1e-3, rates=[200.0], **KW)


def test_second_draw_applies_only_after_an_immediate_frame() -> None:
    """Alone and saturated: first draw 0, second draw 5 slots, so gaps alternate 0, 5, 0, 5."""
    one = [dm.StationRule(50e-6, (1.0,), (1.0,), p_post_second=(0, 0, 0, 0, 0, 1.0))]
    trace: list[tuple[int, float, float, bool]] = []
    dm.run(one, 2000.0, 1e-3, slot_s=20e-6, delta_s=4e-6, sim_time_s=5.0, warmup_s=4.0,
           trace=trace)
    starts = [s for _k, _a, s, _l in trace]
    slots = [round((b - a - 1e-3 - 50e-6) / 20e-6)
             for a, b in zip(starts, starts[1:], strict=False)]
    slots = slots[-200:]
    assert set(slots) == {0, 5} and all(a != b for a, b in zip(slots, slots[1:], strict=False))

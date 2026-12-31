"""The fixed hardware simulation (`analysis/hw_sim_fixed.py`): F144's knife edge is gone, the
capture winners are recovered from built outcomes, and capture is applied only at a listener."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src"), str(REPO / "tests")]

import c2_calibrate as cc  # noqa: E402
import hw_sim_fixed as hf  # noqa: E402
import v1b  # noqa: E402

import test_v1b_diagnose as tv  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402
from authbc.sim import dcf_matched as dm  # noqa: E402


def _run(delta_us: float, **kw: bool) -> dm.Result:
    cal = cc.rules(cc.read())
    return dm.run([cal[t] for t in v1b.TYPES], 166.667, uc.airtime_s(phy.DSSS_1M, 173),
                  slot_s=20e-6, delta_s=delta_us * 1e-6, sim_time_s=60.0, **kw)


def test_no_knife_edge_at_two_slots_plus_delta() -> None:
    """C2's d_rx − d is 2 slots + 4 µs. With the tie rule, δ = 4 µs and a hair more agree exactly;
    under the old rule the same hair changes the loss."""
    assert _run(4.0, tie_collides=True) == _run(4.0005, tie_collides=True)
    assert _run(4.0).lost != _run(4.0005).lost


def test_two_starts_exactly_delta_apart_collide() -> None:
    """Waits 50 and 94 µs, counters 2 and 0: starts 90 and 94 µs, exactly δ apart every time."""
    a = dm.StationRule(50e-6, (0, 0, 1.0), (0, 0, 1.0))
    b = dm.StationRule(94e-6, (1.0,), (1.0,))
    kw = {"slot_s": 20e-6, "sim_time_s": 5.0, "tie_collides": True}
    at = dm.run([a, b], 600.0, 1e-3, delta_s=4e-6, **kw)
    assert at == dm.run([a, b], 600.0, 1e-3, delta_s=4.1e-6, **kw)
    assert at.lost > dm.run([a, b], 600.0, 1e-3, delta_s=3.9e-6, **kw).lost


def test_collisions_account_for_every_lost_frame() -> None:
    r = _run(10.0, tie_collides=True)
    assert sum(c for _k, _w, c in r.collisions) == r.lost
    assert all(k in who and len(who) >= 2 for k, who, _c in r.collisions)


def test_capture_winners_recovered_exactly() -> None:
    t = tv._build({(1, 2): 30, (1, 3): 50, (2, 3): 70}, {1: 2, 2: 1, 3: 0}, 0)
    assert hf.capture_from(t, 0.0) == pytest.approx(
        {(3, 1, 2): 0, (3, 2, 1): 0, (2, 1, 3): 1, (2, 3, 1): 0, (1, 2, 3): 1, (1, 3, 2): 0})


def test_link_losses_reproduce_the_built_outcome() -> None:
    """Applying the recovered winners to the same collisions gives back every link's loss."""
    t = tv._build({(1, 2): 30, (1, 3): 50, (2, 3): 70}, {1: 2, 2: 1, 3: 0}, 0)
    co = {(1, (1, 2)): 30, (2, (1, 2)): 30, (1, (1, 3)): 50, (3, (1, 3)): 50,
          (2, (2, 3)): 70, (3, (2, 3)): 70}
    got = hf.link_losses(t.sent, co, hf.capture_from(t, 0.0))
    assert got == pytest.approx({p: v / tv.N for p, v in t.pair.items()} | {
        p: 0.0 for p in got if p not in t.pair})


def test_nobody_listens_in_a_three_way_collision() -> None:
    w = dict.fromkeys([(u, s, 6 - u - s) for u in (1, 2, 3) for s in (1, 2, 3) if s != u], 1.0)
    got = hf.link_losses({1: 10, 2: 10, 3: 10}, {(s, (1, 2, 3)): 5 for s in (1, 2, 3)}, w)
    assert set(got.values()) == {0.5}


def test_pair_rates_recovered_from_the_collisions() -> None:
    co = {(1, (1, 2)): 30, (2, (1, 2)): 30, (1, (1, 3)): 50, (3, (1, 3)): 50,
          (2, (2, 3)): 70, (3, (2, 3)): 70}
    fr = dict.fromkeys((1, 2, 3), 1000)
    assert [hf.pair_rate(fr, co, p) for p in hf.PAIRS] == pytest.approx([0.03, 0.05, 0.07])

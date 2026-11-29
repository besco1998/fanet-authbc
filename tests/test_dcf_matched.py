"""The per-station event simulation (`authbc.sim.dcf_matched`): with the standard rule it agrees
with the project's other event simulation (`dcf_own_queue`, W1c's), it gives the known answers
of two extreme rules, and it is deterministic."""

from __future__ import annotations

import statistics as st

import pytest

from authbc.models import phy
from authbc.models import unified_capacity as uc
from authbc.sim import dcf_matched as dm
from authbc.sim import dcf_own_queue as oq

B = uc.A80211B
TF = uc.airtime_s(phy.DSSS_1M, 173)
STD = dm.StationRule(B.difs_s, tuple([1 / 32] * 32), tuple([1 / 32] * 32))
SEEDS = range(1, 21)


@pytest.mark.parametrize(("n", "f"), [(3, 87.0), (10, 25.0)])
def test_the_standard_rule_agrees_with_the_other_event_simulation(n: int, f: float) -> None:
    rule = oq.OwnQueueRule("802.11b", w_post=32, w_defer=32, slot_s=B.slot_s)
    mine = [dm.run([STD] * n, f, TF, slot_s=B.slot_s, delta_s=B.delta_s, seed=s).loss
            for s in SEEDS]
    ref = [1 - oq.run(n, f, TF, rule=rule, seed=s, difs_s=B.difs_s).delivered_frac for s in SEEDS]
    se = (st.variance(mine) / len(mine) + st.variance(ref) / len(ref)) ** 0.5
    assert abs(st.mean(mine) - st.mean(ref)) < 3 * se


def test_a_station_alone_loses_nothing() -> None:
    r = dm.run([STD], 200.0, TF, slot_s=B.slot_s, delta_s=B.delta_s, seed=3)
    assert r.frames > 0 and r.lost == 0


def test_a_longer_fixed_wait_separates_counters_that_are_always_zero() -> None:
    zero = (1.0,)
    same = [dm.StationRule(50e-6, zero, zero)] * 2
    offset = [dm.StationRule(50e-6, zero, zero), dm.StationRule(93e-6, zero, zero)]
    kw = {"slot_s": B.slot_s, "delta_s": B.delta_s, "seed": 5}
    tie_all = dm.run(same, 200.0, TF, **kw).loss
    tie_none = dm.run(offset, 200.0, TF, **kw).loss
    # equal waits: two frames deferred in the same busy period always collide; 43 us apart they
    # never start within the 4 us window, so only an immediate start inside it can still collide
    assert tie_all > 10 * tie_none
    assert tie_none < 0.01


def test_runs_are_deterministic() -> None:
    a = dm.run([STD] * 4, 50.0, TF, slot_s=B.slot_s, delta_s=B.delta_s, seed=9)
    b = dm.run([STD] * 4, 50.0, TF, slot_s=B.slot_s, delta_s=B.delta_s, seed=9)
    assert a == b


def test_a_zero_mass_draw_ties_mostly_with_counters_of_its_own_busy_period() -> None:
    # a counter left from an earlier busy period is never 0, so a draw with mass at zero ties
    # far more often with counters drawn in the same busy period; a uniform draw does not care
    zero = (0.47, *[0.53 / 13] * 13)
    rule = dm.StationRule(50e-6, zero, zero)
    r = dm.run([rule] * 30, 8.94, TF, slot_s=20e-6, delta_s=4e-6, seed=2, sim_time_s=30)
    s = dm.run([STD] * 30, 8.94, TF, slot_s=B.slot_s, delta_s=B.delta_s, seed=2, sim_time_s=30)
    assert r.tie_same + r.tie_other <= r.lost and s.tie_same + s.tie_other <= s.lost
    assert r.tie_same > 5 * r.tie_other
    assert 0.5 < s.tie_same / s.tie_other < 2

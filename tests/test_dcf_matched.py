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


def _slots(r: dm.Result, kind: str) -> dict[int, int]:
    out: dict[int, int] = {}
    for _k, kd, slot, count in r.slots:
        if kd == kind:
            out[slot] = out.get(slot, 0) + count
    return out


def test_the_early_countdown_starts_a_raw_one_at_the_end_of_difs() -> None:
    one = (0.0, 1.0)                      # every counter drawn is 1
    kw = {"slot_s": 20e-6, "delta_s": 4e-6, "seed": 4, "sim_time_s": 30.0}
    legacy = dm.run([dm.StationRule(50e-6, one, one)] * 4, 60.0, TF, **kw)
    early = dm.run([dm.StationRule(50e-6, one, one, early_countdown=True)] * 4, 60.0, TF, **kw)
    assert set(_slots(legacy, "defer_fresh")) == {1}
    assert set(_slots(early, "defer_fresh")) == {0}


def test_only_the_early_countdown_starts_a_frozen_counter_at_the_end_of_difs() -> None:
    w = tuple([1 / 14] * 14)
    kw = {"slot_s": 20e-6, "delta_s": 4e-6, "seed": 6, "sim_time_s": 60.0}
    legacy = dm.run([dm.StationRule(50e-6, w, w)] * 20, 13.4, TF, **kw)
    early = dm.run([dm.StationRule(50e-6, w, w, early_countdown=True)] * 20, 13.4, TF, **kw)
    frozen_legacy, frozen_early = _slots(legacy, "defer_frozen"), _slots(early, "defer_frozen")
    assert sum(frozen_legacy.values()) > 50 and frozen_legacy.get(0, 0) == 0
    assert frozen_early.get(0, 0) > 0


@pytest.mark.parametrize("post_zero", [0.47, 0.035])
def test_a_legacy_leftover_never_starts_in_slot_zero(post_zero: float) -> None:
    # a counter carried over a busy period is at least 1 under the legacy countdown. Before the fix
    # of 2026-11-30, a post-backoff counter of 0 met by another start at the end of DIFS survived as
    # a stale 0, and the station's next frame went out behind it in slot 0 of the next idle period
    shape = (post_zero, *[(1 - post_zero) / 13] * 13)
    w = tuple([1 / 14] * 14)
    for defer in (w, shape):
        r = dm.run([dm.StationRule(50e-6, defer, shape)] * 3, 89.4, TF, slot_s=20e-6,
                   delta_s=4e-6, seed=1, sim_time_s=60)
        frozen = {k: v for k, v in _slots(r, "post_frozen").items()}
        frozen_d = _slots(r, "defer_frozen")
        assert sum(frozen.values()) + sum(frozen_d.values()) > 0
        assert frozen.get(0, 0) == 0 and frozen_d.get(0, 0) == 0

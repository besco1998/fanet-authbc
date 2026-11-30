"""The hardware-matched loss (`authbc.models.matched_station`) against its known answers: with the
standard's inputs it is (G5) exactly, and (G25) with the periodic ratio; the few-station form
equals the finite-station form in every term but the tie per count, whose difference is the one
Mohamed accepted (2026-11-29); and the kernel gives 1/W for a uniform window."""

from __future__ import annotations

import pytest

from authbc.models import finite_station as fs
from authbc.models import matched_station as ms
from authbc.models import periodic_capacity as pc
from authbc.models import unified_capacity as uc

B = uc.A80211B
A = uc.A80211A
TF_B = uc.airtime_s(__import__("authbc.models.phy", fromlist=["DSSS_1M"]).DSSS_1M, 173)


class TestTheKernel:
    @pytest.mark.parametrize("acc", [A, B])
    def test_uniform_window_equal_waits_gives_one_over_w(self, acc: uc.Access) -> None:
        r = ms.standard(acc)
        for k in range(acc.w):
            assert ms.kappa(r, k, r, acc.slot_s, acc.delta_s) == pytest.approx(1 / acc.w)

    def test_a_counter_beyond_the_window_meets_nobody(self) -> None:
        r = ms.standard(B)
        assert ms.kappa(r, B.w + 3, r, B.slot_s, B.delta_s) == 0.0

    def test_unequal_waits_shift_the_kernel(self) -> None:
        # a wait 2 slots longer: i's counter k meets j's counter k + 2
        i = ms.Radio("late", B.difs_s + 2 * B.slot_s, ms.uniform(8))
        j = ms.Radio("early", B.difs_s, ms.uniform(8))
        assert ms.kappa(i, 0, j, B.slot_s, B.delta_s) == pytest.approx(1 / 8)
        assert ms.kappa(i, 6, j, B.slot_s, B.delta_s) == 0.0  # j's counter 8 does not exist

    def test_the_pi3_offset_separates_immediate_frames(self) -> None:
        pi4 = ms.Radio("pi4", 50e-6, ms.zero_mass(0.47, 13))
        pi3 = ms.Radio("pi3", 93e-6, ms.zero_mass(0.035, 24))
        assert ms._gap_hits(pi3, pi4.d_s, 4e-6) == 0.0
        assert ms._gap_hits(pi4, pi4.d_s, 4e-6) == 1.0


class TestTheManyStationFormIsG5:
    @pytest.mark.parametrize(("acc", "nu"), [(A, 500.0), (A, 1500.0), (B, 80.0), (B, 250.0)])
    def test_terms_equal_g5_with_the_standard_rule(self, acc: uc.Access, nu: float) -> None:
        tf = 400e-6 if acc is A else TF_B  # loads inside each standard's range (a < 1)
        r = ms.standard(acc)
        mine = ms.terms_many(nu, tf, {r: 1.0}, r, acc.slot_s, acc.delta_s, p=0.03)
        g5 = uc._terms(nu, tf, acc, 0.03)
        assert mine is not None and g5 is not None
        assert mine["tie"] == pytest.approx(g5["tie"], rel=1e-12)
        assert mine["gap"] == pytest.approx(g5["zero_backoff_after_busy"], rel=1e-12)
        assert mine["detection_window"] == pytest.approx(g5["detection_window"], rel=1e-12)

    def test_the_loss_and_capacity_equal_g5(self) -> None:
        r = ms.standard(A)
        for nu in (300.0, 1200.0):
            assert ms.loss_many(nu, 304e-6, {r: 1.0}, r, A.slot_s, A.delta_s) == pytest.approx(
                uc.loss(nu, 304e-6, A), rel=1e-9
            )
        assert ms.n_root_many(12.5, 304e-6, 0.05, {r: 1.0}, A.slot_s, A.delta_s) == pytest.approx(
            uc.n_root(12.5, 304e-6, 0.05, A), rel=1e-9
        )

    def test_with_the_periodic_ratio_it_is_g25(self) -> None:
        r = ms.standard(B)
        n = 20
        kr = lambda rho: pc.r_bb(n - 1, rho)  # noqa: E731
        mine = ms.loss_many((n - 1) * 10.0, TF_B, {r: 1.0}, r, B.slot_s, B.delta_s, k_ratio=kr)
        assert mine == pytest.approx(pc.loss_periodic(n, 10.0, TF_B, B), rel=1e-9)

    def test_all_mass_at_zero_ties_with_every_frame_of_its_busy_period(self) -> None:
        # every co-waiter leaves at the first idle, so none is left from an earlier busy period:
        # the tagged frame ties iff another arrived in its own (mean a, counted as geometric)
        r = ms.Radio("greedy", B.difs_s, (1.0,))
        t = ms.terms_many(200.0, TF_B, {r: 1.0}, r, B.slot_s, B.delta_s, p=0.0)
        assert t is not None
        a = 200.0 * (TF_B - B.delta_s)
        assert t["tie"] == pytest.approx(a * a / (1 + a), rel=1e-12)


class TestTheFewStationForm:
    @pytest.mark.parametrize("n_nodes", [3, 4, 5])
    def test_every_term_but_the_tie_equals_the_finite_station_form(self, n_nodes: int) -> None:
        r = ms.standard(B)
        mine = ms.terms_few([r] * n_nodes, 0, 30.0, TF_B, B.slot_s, B.delta_s, p=0.01)
        theirs = fs.terms(n_nodes, 30.0, TF_B, B, 0.01)
        assert mine is not None and theirs is not None
        assert mine["gap"] == pytest.approx(theirs["zero_backoff_after_busy"], rel=1e-12)
        assert mine["detection_window"] == pytest.approx(theirs["detection_window"], rel=1e-12)

    @pytest.mark.parametrize("n_nodes", [3, 4, 5])
    def test_the_tie_differs_by_exactly_the_accepted_per_count_gap(self, n_nodes: int) -> None:
        r = ms.standard(B)
        f, p = 30.0, 0.01
        mine = ms.terms_few([r] * n_nodes, 0, f, TF_B, B.slot_s, B.delta_s, p)
        theirs = fs.terms(n_nodes, f, TF_B, B, p)
        assert mine is not None and theirs is not None
        n, m = n_nodes - 1, n_nodes - 2
        nu = n * f
        a = nu * (TF_B - B.delta_s) * (1 - p / 2)
        g, e = nu * B.difs_s, nu * B.slot_s * (B.w - 1) / 2
        s = m / n
        pi = min(1.0, s * a * (1 + s * g + 2 * s * e) / (1 - s * g - s * a) / m)
        assert mine["tie"] == pytest.approx(a * (1 - (1 - pi / B.w) ** m), rel=1e-12)
        gap = ms.tie_per_count_gap_from_fs(m, pi, B.w)
        assert mine["tie"] == pytest.approx(theirs["tie"] * (1 + gap), rel=1e-12)
        assert 0 < gap < 0.05, "first-order equal: the gap is small and of one sign"

    def test_two_stations_leave_only_the_detection_window(self) -> None:
        r = ms.standard(B)
        t = ms.terms_few([r, r], 0, 30.0, TF_B, B.slot_s, B.delta_s, p=0.0)
        assert t is not None and t["tie"] == 0.0 and t["gap"] == 0.0


class TestTwoKindsOfCoWaiter:
    """A co-waiter from an earlier busy period holds a nonzero leftover counter (desk check,
    2026-11-29); one from the same busy period holds a fresh draw."""

    def test_the_leftover_kernel_of_a_uniform_window_is_one_over_w(self) -> None:
        r = ms.standard(B)
        assert ms.kappa_left(r, r, B.slot_s, B.delta_s) == pytest.approx(1 / B.w, rel=1e-12)

    def test_the_leftover_kernel_of_a_zero_mass_draw_is_its_flat_part(self) -> None:
        r = ms.Radio("pi4", 50e-6, ms.zero_mass(0.47, 13))
        assert ms.kappa_left(r, r, 20e-6, 4e-6) == pytest.approx(0.53 / 13, rel=1e-12)
        assert ms.kappa(r, 0, r, 20e-6, 4e-6) == pytest.approx(0.47)  # fresh against fresh

    def test_a_radio_always_at_zero_leaves_no_counter(self) -> None:
        r = ms.Radio("greedy", B.difs_s, (1.0,))
        assert ms.kappa_left(r, r, B.slot_s, B.delta_s) == 0.0

    def test_three_stations_have_only_same_period_co_waiters(self) -> None:
        r = ms.Radio("pi4", 50e-6, ms.zero_mass(0.47, 13))
        f, p, slot, delta = 60.0, 0.01, 20e-6, 4e-6
        t = ms.terms_few([r] * 3, 0, f, TF_B, slot, delta, p)
        assert t is not None
        nu = 2 * f
        a = nu * (TF_B - delta) * (1 - p / 2)
        a1, g1, e1 = a / 2, nu * r.d_s / 2, nu * slot * r.mean_slots / 2
        pi = a1 * (1 + g1 + 2 * e1) / (1 - g1 - a1)
        sum_sq = sum(q * q for q in r.p_defer)  # Σ p(k)κ(k) with equal waits
        assert t["tie"] == pytest.approx(a * pi * sum_sq, rel=1e-12)

    def test_the_split_lowers_the_tie_of_a_zero_mass_draw(self) -> None:
        r = ms.Radio("pi4", 50e-6, ms.zero_mass(0.47, 13))
        t = ms.terms_many(250.0, TF_B, {r: 1.0}, r, 20e-6, 4e-6, p=0.05)
        assert t is not None
        a = 250.0 * (TF_B - 4e-6) * (1 - 0.025)
        g, e = 250.0 * 50e-6, 250.0 * 20e-6 * r.mean_slots
        k = a * (1 + g + 2 * e) / (1 - g - a)
        fresh = a * sum(
            q * k * ms.kappa(r, i, r, 20e-6, 4e-6) / (1 + k * ms.kappa(r, i, r, 20e-6, 4e-6))
            for i, q in enumerate(r.p_defer)
        )
        kl = ms.kappa_left(r, r, 20e-6, 4e-6)
        left = a * k * kl / (1 + k * kl)
        assert left < t["tie"] < fresh


class TestTheEarlyCountdown:
    """Mohamed's amendment (b), 2026-11-30: a counter also decremented at the DIFS boundary starts
    one slot earlier when it is a leftover (the document's H7), so a leftover of 1 ties with fresh
    zero draws."""

    def test_a_uniform_window_still_gives_one_over_w(self) -> None:
        r = ms.Radio("u", B.difs_s, ms.uniform(B.w), early_countdown=True)
        assert ms.kappa_left(r, r, B.slot_s, B.delta_s) == pytest.approx(1 / B.w, rel=1e-12)

    def test_the_standard_rule_with_it_is_still_g5(self) -> None:
        r = ms.Radio("u", B.difs_s, ms.uniform(B.w), early_countdown=True)
        mine = ms.terms_many(250.0, TF_B, {r: 1.0}, r, B.slot_s, B.delta_s, p=0.03)
        g5 = uc._terms(250.0, TF_B, B, 0.03)
        assert mine is not None and g5 is not None
        assert mine["tie"] == pytest.approx(g5["tie"], rel=1e-12)

    def test_the_zero_mass_leftover_kernel_is_its_shifted_sum(self) -> None:
        q0, w1 = 0.47, 13
        r = ms.Radio("pi4", 50e-6, ms.zero_mass(q0, w1), early_countdown=True)
        expected = q0 / w1 + (w1 - 1) * (1 - q0) / w1**2   # Σ o(k) o(k + 1)/(1 − o(0))
        assert ms.kappa_left(r, r, 20e-6, 4e-6) == pytest.approx(expected, rel=1e-12)

    def test_it_brings_back_ties_for_a_zero_mass_draw(self) -> None:
        legacy = ms.Radio("pi4", 50e-6, ms.zero_mass(0.47, 13))
        early = ms.Radio("pi4", 50e-6, ms.zero_mass(0.47, 13), early_countdown=True)
        t0 = ms.terms_many(250.0, TF_B, {legacy: 1.0}, legacy, 20e-6, 4e-6, p=0.05)
        t1 = ms.terms_many(250.0, TF_B, {early: 1.0}, early, 20e-6, 4e-6, p=0.05)
        assert t0 is not None and t1 is not None and t1["tie"] > t0["tie"]


class TestTheInputs:
    def test_distributions_sum_to_one(self) -> None:
        assert sum(ms.zero_mass(0.47, 13)) == pytest.approx(1.0)
        assert sum(ms.uniform(32)) == pytest.approx(1.0)
        assert ms.Radio("x", 50e-6, ms.zero_mass(0.47, 13)).mean_slots == pytest.approx(0.53 * 7)

    def test_bad_inputs_are_refused(self) -> None:
        with pytest.raises(ValueError):
            ms.Radio("bad", 50e-6, (0.5, 0.4))
        with pytest.raises(ValueError):
            ms.Radio("bad", 0.0, (1.0,))
        with pytest.raises(ValueError):
            ms.zero_mass(1.2, 13)

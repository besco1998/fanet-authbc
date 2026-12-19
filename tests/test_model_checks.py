"""The two simulated checks of the capacity model and the line through the hardware sweep
(analysis/model_checks.py): known answers, and the stored files against a fresh stream."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]

import model_checks as mc  # noqa: E402
import ut1  # noqa: E402

from authbc.models import periodic_capacity as pc  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402


def many_sender_wait(rho: float) -> float:
    return rho / (2 * (1 - rho))


class TestTheQueueBehindEquation7:
    def test_the_exact_wait_of_two_periodic_senders(self) -> None:
        """By hand, in frame times: the other frame starts uniformly over the period D, is still
        in service with probability 1/D, and then has 1/2 left on average: rho/2 * 1/2."""
        assert mc.mean_wait(2, 0.8) == pytest.approx(0.8 / 2 / 2)

    def test_the_exact_wait_tends_to_that_of_many_senders(self) -> None:
        assert mc.mean_wait(20_000, 0.6) == pytest.approx(many_sender_wait(0.6), rel=0.001)

    def test_the_exact_wait_agrees_with_random_phases(self) -> None:
        """Monte Carlo of 8 periodic senders at load 0.7, over the second period."""
        rng, n, rho, draws = np.random.default_rng(5), 8, 0.7, 60_000
        phase = np.sort(rng.uniform(0, n / rho, (draws, n)), axis=1)
        start = np.concatenate([phase, phase + n / rho], axis=1)
        work, total = np.zeros(draws), np.zeros(draws)
        for k in range(2 * n):
            work = np.maximum(0, work - (start[:, k] - start[:, k - 1] if k else 0))
            total += work if k >= n else 0
            work = work + 1
        error = (total / n).std() / draws ** 0.5
        assert (total / n).mean() == pytest.approx(mc.mean_wait(n, rho), abs=4 * error)

    def test_equation_7_is_within_eight_hundredths_for_eight_or_more_others(self) -> None:
        """The stated range, loads 0.5 to 0.82; n others are what an outsider finds, so the exact
        backlog is the wait of one among n + 1 with the same period."""
        def exact(n: int, rho: float) -> float:
            return mc.mean_wait(n + 1, rho * (n + 1) / n) / many_sender_wait(rho)
        loads = np.linspace(0.5, 0.82, 33)
        gap = max(abs(pc.r_bb(n, r) - exact(n, r)) for n in (8, 9, 12, 20, 50, 120) for r in loads)
        assert gap < 0.08

    def test_the_unsimplified_bridge_lies_above_the_printed_form(self) -> None:
        assert all(mc.bridge_ratio(n, r) > pc.r_bb(n, r) for n in (9, 30, 120)
                   for r in (0.4, 0.6, 0.8))


class TestTheStoredChecks:
    def test_the_operating_points_are_the_stored_capacities(self) -> None:
        pts, rows = mc.points(), ut1.read(mc.MET)
        assert len(pts) == len(rows) == 45
        assert [(p[0], round(p[4])) for p in pts] == [(r["cell"], int(r["n_nodes"])) for r in rows]
        assert min(int(r["n_nodes"]) for r in rows) - 1 >= 8        # Eq. (7)'s stated range

    def test_a_rerun_gives_the_stored_count(self, tmp_path: Path) -> None:
        exe = ut1.compile_sim(tmp_path)
        cell, f, tf, acc, ns3 = mc.points()[-2]                     # 146 B at 802.11b, N = 10
        n = round(ns3)
        got = mc.simulate(exe, n, f, tf, acc, mc.MET_RUNS, 20000 / (n * f) + 1)
        row = next(r for r in ut1.read(mc.MET) if r["cell"] == cell)
        assert got["met"] == pytest.approx(float(row["counted"]), rel=1e-4)
        assert mc.co_waiting(n, f, tf, acc, got["loss"], pc.r_bb) == pytest.approx(
            float(row["eq7"]), rel=1e-4)

    def test_equation_7_overstates_the_frames_met_among_three_stations(self, tmp_path: Path
                                                                       ) -> None:
        """Why Eq. (7) is not used for three to five stations: the station that holds the medium
        cannot be waiting too. At half occupancy it is off by more than a quarter, and the
        few-station form is the nearer one."""
        exe, d, n = ut1.compile_sim(tmp_path), ut1.DESIGNS[1], 3
        f = 0.5 / (n * (d.tf_s + uc.A80211B.difs_s))
        got = mc.simulate(exe, n, f, d.tf_s, uc.A80211B, 100, 30.0)
        eq7 = mc.co_waiting(n, f, d.tf_s, uc.A80211B, got["loss"], pc.r_bb)
        assert eq7 / got["met"] > 1.25
        share = (n - 2) / (n - 1)
        few = mc.co_waiting(n - 1, f, d.tf_s, uc.A80211B, got["loss"], lambda _n, _r: 1.0)
        assert share == 0.5 and abs(few / got["met"] - 1) < eq7 / got["met"] - 1

    def test_the_parts_of_a_simulated_loss_add_up(self, tmp_path: Path) -> None:
        exe = ut1.compile_sim(tmp_path)
        got = mc.simulate(exe, 10, 50.0, ut1.DESIGNS[0].tf_s, uc.A80211B, 20, 10.0)
        assert got["both"] + got["one"] + got["neither"] == pytest.approx(got["loss"], abs=3e-6)

    def test_four_boards_cross_before_n_stations(self) -> None:
        t = {(r["system"], r["delta_us"]): r for r in ut1.read(mc.EMULATION)}
        for delta in map(str, mc.DELTAS_US):
            for design in ("per_record", "authbc"):
                assert float(t["boards", delta][design]) < float(t["stations", delta][design])


class TestTheSweepLine:
    def test_it_recovers_a_known_line(self) -> None:
        model = [0.005, 0.01, 0.02, 0.04, 0.06]
        pts = [(x, 0.7 * x + 0.002, 0.01 * (0.7 * x + 0.002) ** 0.5) for x in model]
        slope, offset, slope_se, offset_se = mc.sweep_line(pts)
        assert (slope, offset) == pytest.approx((0.7, 0.002))
        assert 0 < slope_se < 0.1 and 0 < offset_se < 0.001

    def test_capture_spares_a_frame_only_at_the_receivers_that_are_not_sending(self) -> None:
        assert mc.capture_slope(0.0) == 1.0
        assert mc.capture_slope(0.5) == pytest.approx(2 / 3)        # four boards: 2 of 3 receivers
        assert mc.capture_slope(0.5, boards=3) == pytest.approx(3 / 4)

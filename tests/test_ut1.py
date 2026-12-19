"""U-T1's cells, the event simulation behind its predictions, and its scorer (analysis/ut1.py,
predictions/UT1.md)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "ns3"), str(REPO / "src")]

import run_unified as ru  # noqa: E402
import run_uw1_ut1 as runner  # noqa: E402
import ut1  # noqa: E402

PRED = [{"source": "redrawn", "per_record": "9.66", "authbc": "30.95", "ratio": "3.204"},
        {"source": "FZ", "per_record": "10.2", "authbc": "31.2", "ratio": "3.059"},
        {"source": "J01", "per_record": "10.2", "authbc": "31.2", "ratio": "3.059"}]


class TestTheCells:
    def test_frozen_is_the_periodic_source_and_j01_has_a_tenth_of_a_millisecond(self) -> None:
        for d in ut1.DESIGNS:
            fz, j01 = (ru.CELLS[d.cell(s)].args() for s in ("FZ", "J01"))
            assert not any(a.startswith("--txJitterMs") for a in fz)
            assert "--txJitterMs=0.1" in j01
            for args in (fz, j01):
                assert f"--frameSize={d.frame_bytes}" in args
                assert f"--framesPerSec={d.fps!r}" in args
                assert "--standard=80211b" in args

    def test_the_stored_baseline_is_the_same_frame_and_rate(self) -> None:
        for d in ut1.DESIGNS:
            c = ru.CELLS[d.stored]
            assert (c.frame_bytes, c.fps, c.standard) == (d.frame_bytes, d.fps, "80211b")

    def test_the_runner_lists_exactly_the_registered_runs(self) -> None:
        mine = [t for t in runner.tasks() if t[0] == "ut1"]
        assert len(mine) == len(set(mine)) == 2 * 7 * ut1.SEEDS


class TestTheEventSimulation:
    def test_it_reproduces_the_designated_source_in_ns3(self, tmp_path: Path) -> None:
        """Known answer: ns-3's stored loss at 802.11b, 146 B, 50 frames/s, N = 10 (30 seeds)."""
        exe = ut1.compile_sim(tmp_path)
        got = ut1.loss_of(exe, ut1.DESIGNS[0], 10, ut1.REDRAWN, 0, 100)
        assert got == pytest.approx(1 - 0.944502, rel=0.04)

    def test_two_frozen_senders_collide_only_by_the_detection_window(self, tmp_path: Path) -> None:
        """By hand: with N = 2 no third station holds the medium while both wait, so a pair is
        lost only if its starts fall within 4 us: 2 delta f = 4e-4 of frames, on average."""
        exe = ut1.compile_sim(tmp_path)
        got = ut1.loss_of(exe, ut1.DESIGNS[0], 2, ut1.SOURCES["J01"][0], 0, 4000)
        assert got == pytest.approx(2 * 4e-6 * 50, rel=0.35)

    def test_the_same_stream_gives_the_same_loss(self, tmp_path: Path) -> None:
        exe = ut1.compile_sim(tmp_path)
        a, b = (ut1.loss_of(exe, ut1.DESIGNS[1], 30, 3, 1, 5) for _ in range(2))
        assert a == b


def _runs(per_record: float, authbc: float) -> list[dict[str, str]]:
    """A straight delivery line through 0.95 at the crossing wanted, with a seed wobble."""
    out = []
    for d, x in zip(ut1.DESIGNS, (per_record, authbc), strict=True):
        for s in ut1.SOURCES:
            for n in d.grid:
                for seed in range(1, ut1.SEEDS + 1):
                    v = 0.95 - 0.01 * (n - x) + 0.001 * (-1) ** seed
                    out.append({"cell": d.cell(s), "n_nodes": str(n), "delivered_frac": repr(v)})
    return out


def _base() -> list[dict[str, str]]:
    return [{"cell": d.stored, "n_nodes": str(n),
             "delivered_frac": repr(0.95 - 0.01 * (n - x) + 0.001 * (-1) ** s)}
            for d, x in zip(ut1.DESIGNS, (9.72, 31.05), strict=True)
            for n in d.grid for s in range(30)]


class TestTheScorer:
    def test_a_ratio_at_the_prediction_holds_every_claim(self) -> None:
        rows = ut1.score(_runs(10.2, 31.2), _base(), PRED)
        assert [r["claim"] for r in rows] == ["T1", "T2", "T3", "T4"] * 2
        assert all(r["held"] for r in rows)
        assert rows[2]["ns3"] == pytest.approx(31.2 / 10.2, rel=1e-6)

    def test_no_change_of_source_fails_t1_t3_and_t4(self) -> None:
        rows = ut1.score(_runs(9.72, 31.05), _base(), PRED)
        assert {r["claim"]: r["held"] for r in rows[:4]} == {
            "T1": False, "T2": True, "T3": False, "T4": False}

    def test_an_unbracketed_grid_stops(self) -> None:
        with pytest.raises(ValueError, match="stop and ask"):
            ut1.score(_runs(20.0, 31.2), _base(), PRED)

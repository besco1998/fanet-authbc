"""U-W1's cells, its regrouped expression and its scorer (analysis/uw1.py, predictions/UW1.md)."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "ns3"), str(REPO / "src")]

import run_unified as ru  # noqa: E402
import run_uw1_ut1 as runner  # noqa: E402
import ug25  # noqa: E402
import unified_c1  # noqa: E402
import uw1  # noqa: E402

from authbc.models import periodic_capacity as pc  # noqa: E402


class TestTheExpression:
    def test_the_three_parts_are_the_printed_loss(self) -> None:
        """Sorting by who waited changes no number: the parts sum to (G25)'s loss, inside its
        stated range (past an occupancy of one the loss is capped at 1 and has no parts)."""
        tried = 0
        for std in ("80211a", "80211b"):
            for size, fps in ((146, 50.0), (173, 12.5), (900, 20.0)):
                c = ug25.G25Cell(std, size, fps)
                for n in (9, 14, 25, 34):
                    if n * fps * c.tf_s > 0.82:
                        continue
                    got = uw1.parts(n, c)
                    want = pc.loss_periodic(n, fps, c.tf_s, c.access)
                    assert sum(got[p] for p in uw1.PARTS) == pytest.approx(want, rel=1e-9)
                    tried += 1
        assert tried >= 12

    def test_a_group_is_sorted_by_who_drew_a_backoff(self) -> None:
        """Nodes 1 and 2 both drew and start 2 us apart; 3 drew and 4 did not; 5 and 6 did not."""
        begins = {1: 0, 2: 2_000, 3: 900_000, 4: 900_000, 5: 1_800_000, 6: 1_801_000}
        fr = {(node, 0): {"E": max(0, b - 1), "B": b, "F": b + 500_000}
              for node, b in begins.items()}
        draws = {1: [0], 2: [2_000], 3: [899_999]}
        got = uw1.regroup(unified_c1.diagnose(fr, draws))
        assert got == pytest.approx({"both": 2 / 6, "one": 2 / 6, "neither": 2 / 6})


class TestTheCells:
    def test_the_runner_holds_every_cell(self) -> None:
        for c in uw1.CELLS:
            args = ru.CELLS[c.name].args()
            assert f"--frameSize={c.frame.frame_bytes}" in args
            assert f"--framesPerSec={c.frame.fps!r}" in args
            assert f"--txJitterMs={ru.one_period_ms(c.frame.fps)!r}" in args
            assert ("--standard=80211b" in args) == (c.frame.standard == "80211b")

    def test_every_load_is_inside_the_correction_s_stated_range(self) -> None:
        """Eight or more others and an occupancy of at most 0.82 (U-G25, U-G25H)."""
        for c, _eps, n in uw1.loads():
            assert n - 1 >= 8
            assert n * c.frame.fps * c.frame.tf_s <= 0.82

    def test_no_stored_run_is_at_a_cell(self) -> None:
        assert uw1.scan() == []

    def test_the_runner_lists_exactly_the_registered_runs(self) -> None:
        mine = [t for t in runner.tasks() if t[0] == "uw1"]
        assert len(mine) == len(set(mine)) == 3 * sum(c.seeds for c in uw1.CELLS) == 780


def _runs(scale: dict[str, float]) -> list[dict[str, str]]:
    out = []
    for c, _eps, n in uw1.loads():
        want = uw1.parts(n, c.frame)
        for s in range(1, c.seeds + 1):
            wobble = 1 + 0.001 * (-1) ** s
            out.append({"cell": c.name, "n_nodes": str(n), "seed": str(s),
                        **{p: repr(want[p] * wobble / scale.get(p, 1.0)) for p in uw1.PARTS}})
    return out


class TestTheScorer:
    def test_runs_at_the_prediction_hold(self) -> None:
        rows = uw1.score(_runs({}))
        assert all(r["held"] for r in rows)
        assert uw1.verdict(rows, "80211a") == (18, 18, True)

    def test_a_part_forty_percent_off_fails_the_claim(self) -> None:
        rows = uw1.score(_runs({"one": 1.4}))
        assert uw1.verdict(rows, "80211b") == (12, 18, False)

    def test_a_missing_seed_is_refused(self) -> None:
        with pytest.raises(ValueError, match="not exactly seeds"):
            uw1.score(_runs({})[1:])


class TestWhatWasReadBefore:
    def test_the_stored_campaigns_split_as_the_registration_discloses(self) -> None:
        rows = uw1.stored()
        for std, within in (("80211a", 22), ("80211b", 11)):
            e = [float(str(r["err_pct"])) for r in rows
                 if r["standard"] == std and r["part"] in uw1.PARTS]
            assert (len(e), sum(abs(x) <= 10 for x in e)) == (24, within)

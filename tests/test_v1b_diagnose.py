"""The diagnosis of V1b's sweep (`analysis/v1b_diagnose.py`): on hand-built outcomes with known
collisions, capture and link loss, the decomposition recovers the collision rate, the capture share
and the pairwise rates exactly."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]

import v1b_diagnose as vd  # noqa: E402

N = 10_000


def _build(collisions: dict[tuple[int, int], int], winner: dict[int, int], link: int
           ) -> vd.Tally:
    """Each sender sends N frames. A collision (s, t) takes the frames numbered from a running
    index for both; the third board decodes the frame of `winner[third]` if it is s or t. `link`
    further frames per sender are lost at its first receiver only."""
    lost: dict[int, dict[int, set[int]]] = {s: {r: set() for r in vd.TRIO if r != s}
                                            for s in vd.TRIO}
    nxt = dict.fromkeys(vd.TRIO, 0)
    for (s, t), count in collisions.items():
        u = 6 - s - t
        for _ in range(count):
            qs, qt = nxt[s], nxt[t]
            nxt[s] += 1
            nxt[t] += 1
            lost[s][t].add(qs)               # half-duplex
            lost[t][s].add(qt)
            if winner[u] != s:
                lost[s][u].add(qs)
            if winner[u] != t:
                lost[t][u].add(qt)
    for s in vd.TRIO:
        first = min(r for r in vd.TRIO if r != s)
        for _ in range(link):
            lost[s][first].add(nxt[s])
            nxt[s] += 1
    t = vd.Tally()
    for s in vd.TRIO:
        t.add(s, N, {r: set(range(N)) - lost[s][r] for r in lost[s]})
    return t


def test_no_capture_no_link_loss() -> None:
    t = _build({(1, 2): 30, (1, 3): 50, (2, 3): 70}, {1: 0, 2: 0, 3: 0}, 0)
    d = vd.decompose(t, 0.0)
    assert d["kappa"] == pytest.approx(0.0)
    assert d["hw_C"] == pytest.approx(2 * 150 / (3 * N))
    assert (d["C12"], d["C13"], d["C23"]) == pytest.approx((30 / N, 50 / N, 70 / N))
    assert d["pair_loss"] == pytest.approx(d["hw_C"])


def test_the_third_board_always_decodes_one() -> None:
    """Capture of exactly one of two at the third board: κ = 1/2, the pair loss is C·(1 − κ/2)
    and the three receiver sums are equal."""
    t = _build({(1, 2): 30, (1, 3): 50, (2, 3): 70}, {1: 2, 2: 1, 3: 1}, 0)
    d = vd.decompose(t, 0.0)
    assert d["kappa"] == pytest.approx(0.5)
    assert d["pair_loss"] == pytest.approx(d["hw_C"] * 0.75)
    assert d["sum_rx1"] == pytest.approx(d["sum_rx2"]) == pytest.approx(d["sum_rx3"])


def test_link_loss_is_removed_by_b() -> None:
    """Link loss at one receiver, b per receiver on average, does not count as a collision."""
    t = _build({(1, 2): 30, (1, 3): 50, (2, 3): 70}, {1: 2, 2: 1, 3: 1}, 20)
    b = 20 / N / 2                              # 20 frames at one of two receivers
    d = vd.decompose(t, b)
    assert d["hw_C"] == pytest.approx(2 * 150 / (3 * N))
    assert d["kappa"] == pytest.approx(0.5)

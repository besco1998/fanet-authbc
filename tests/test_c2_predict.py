"""C2's scoring rule (`analysis/c2_predict.py`), fixed before any C2 data: counts drawn from one
reading's prediction choose that reading; counts that match none are "none fits"; two readings
that predict the same are "undecided"; and a bin a reading predicts empty does not rule it out on
one stray frame."""

from __future__ import annotations

import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]

import c2_predict as c2  # noqa: E402

FRESH, FROZEN = ("pi4", "defer_fresh"), ("pi4", "defer_frozen")


def _flat(lo: int, hi: int, zero: float = 0.0) -> dict[int, float]:
    rest = (1 - zero) / (hi - lo + 1)
    h = {k: rest for k in range(lo, hi + 1)}
    if zero:
        h[0] = h.get(0, 0) + zero
    return h


PRED = {   # four readings: draw × countdown, in the shape of the real ones
    "H-post": {FRESH: _flat(0, 13), FROZEN: _flat(1, 13)},
    "H-all": {FRESH: _flat(1, 13, zero=0.46), FROZEN: _flat(1, 13)},
    "H-post early": {FRESH: _flat(1, 13, zero=2 / 15), FROZEN: _flat(0, 12)},
    "H-all early": {FRESH: _flat(1, 13, zero=0.46), FROZEN: _flat(0, 12)},
}


def _sample(pred: dict[c2.Key, c2.Hist], n: int, seed: int) -> dict[c2.Key, dict[int, int]]:
    rng = random.Random(seed)
    out: dict[c2.Key, dict[int, int]] = {}
    for key, h in pred.items():
        slots, weights = zip(*sorted(h.items()), strict=True)
        counts: dict[int, int] = {}
        for s in rng.choices(slots, weights, k=n):
            counts[s] = counts.get(s, 0) + 1
        out[key] = counts
    return out


def _thresholds() -> dict[c2.Key, float]:
    return c2.thresholds(PRED, {FRESH: 0.005, FROZEN: 0.005})


def test_counts_from_each_reading_choose_that_reading() -> None:
    thr = _thresholds()
    for rd in PRED:
        res = c2.score(_sample(PRED[rd], 3000, seed=11), PRED, thr)
        assert res["verdict"] == "chosen" and res["best"] == rd, (rd, res)


def test_counts_that_match_no_reading_fit_none() -> None:
    far = {FRESH: _flat(5, 30), FROZEN: _flat(5, 30)}
    res = c2.score(_sample(far, 3000, seed=12), PRED, _thresholds())
    assert res["verdict"] == "none fits"


def test_two_readings_that_predict_the_same_are_undecided() -> None:
    twins = {"A": PRED["H-all"], "B": PRED["H-all"]}
    thr = c2.thresholds(twins, {FRESH: 0.005, FROZEN: 0.005})
    res = c2.score(_sample(PRED["H-all"], 3000, seed=13), twins, thr)
    assert res["verdict"] == "undecided"


def test_one_stray_frame_in_an_empty_bin_does_not_rule_a_reading_out() -> None:
    obs = _sample(PRED["H-all"], 3000, seed=14)
    obs[FROZEN][0] = obs[FROZEN].get(0, 0) + 1   # legacy predicts slot 0 empty for frozen frames
    res = c2.score(obs, PRED, _thresholds())
    assert res["best"] == "H-all"


def test_bins_keep_each_slot_up_to_the_last_one_percent_then_a_tail() -> None:
    edges = c2.bins([{0: 0.5, 1: 0.3, 2: 0.15, 3: 0.04, 4: 0.005, 9: 0.005}])
    assert edges == [(0, 0), (1, 1), (2, 2), (3, 3), (4, None)]
    assert c2.floored([0.0, 1.0])[0] > 0

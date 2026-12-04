"""C2's session verdict (`analysis/c2_score.py`): counts drawn from one reading's registered
prediction at both loads choose that reading; the same counts shifted by two slots fit none."""

from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]

import c2_frames as cf  # noqa: E402
import c2_predict as cp  # noqa: E402
import c2_score as cs  # noqa: E402


def _draw(pred: dict, reading: str, n: int, shift: int = 0) -> cs.Obs:
    rng = random.Random(5)
    out: cs.Obs = {}
    for f in pred:
        for key, h in pred[f][reading].items():
            slots, w = list(h), list(h.values())
            counts: dict[int, int] = {}
            for s in rng.choices(slots, w, k=n):
                counts[s + shift] = counts.get(s + shift, 0) + 1
            out.setdefault(f, {})[key] = counts
    return out


@pytest.mark.parametrize("reading", cp.READINGS)
def test_counts_from_a_reading_choose_it(reading: str) -> None:
    pred, thr = cf.load_predictions()
    v = cs.session_verdict(_draw(pred, reading, 3000), pred, thr)
    assert v["verdict"] == "chosen" and v["best"] == reading


def test_counts_shifted_two_slots_fit_none() -> None:
    pred, thr = cf.load_predictions()
    v = cs.session_verdict(_draw(pred, "H-post", 3000, shift=2), pred, thr)
    assert v["verdict"] == "none fits"

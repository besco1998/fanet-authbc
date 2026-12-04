"""C2's observed side (`analysis/c2_frames.py`), fixed before any C2 data: the clock alignment
recovers a known drift; each class rule does what predictions/C2.md says on hand-built frames; on
the matched event simulation's own trace the classifier reproduces the simulation's labels; and
tracing does not change the simulation."""

from __future__ import annotations

import random
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]

import c2_frames as cf  # noqa: E402
import c2_predict as cp  # noqa: E402
import matched_check as mc  # noqa: E402

from authbc.sim import dcf_matched as dm  # noqa: E402

A = cf.AIRTIME_US
TYPES = {1: "pi4", 2: "pi4", 3: "pi3"}


def test_align_recovers_drift_and_floor() -> None:
    rng = random.Random(1)
    pairs = []
    for i in range(6000):
        t = i * 20_000.0 + rng.random() * 5_000
        latency = 0.0 if rng.random() < 0.3 else rng.expovariate(1 / 200)
        pairs.append((t, t + 1_000.0 - 25e-6 * t + latency))
    slope, icpt, stray = cf.align(pairs)
    assert slope == pytest.approx(-25e-6, abs=1e-7)
    assert icpt == pytest.approx(1_000.0, abs=2.0)
    assert stray < 2.0


def _sent(station: int, start: float, enq: float, seq: int) -> cf.Sent:
    return cf.Sent(station, start, enq, seq)


def test_fresh_frame_and_its_slot() -> None:
    frames = [_sent(1, 0.0, 0.0, 0),                      # pi-A's previous frame, long before
              _sent(2, 10_000.0, 10_000.0, 0),            # the busy period
              _sent(1, 10_000.0 + A + 50 + 3 * 20, 10_500.0, 1)]
    hist, _ = cf.classify(frames, TYPES)
    assert hist == {("pi4", "defer_fresh"): {3: 1}}


def test_frozen_frame_counts_from_the_later_busy_period() -> None:
    later = 10_000.0 + A + 50 + 2 * 20
    frames = [_sent(1, 0.0, 0.0, 0),
              _sent(2, 10_000.0, 10_000.0, 0),
              _sent(3, later, later, 0),
              _sent(1, later + A + 50 + 4 * 20, 10_500.0, 1)]
    hist, _ = cf.classify(frames, TYPES)
    assert hist[("pi4", "defer_frozen")] == {4: 1}


def test_own_counter_running_edge_and_missing_previous_are_excluded() -> None:
    busy = [_sent(2, 10_000.0, 10_000.0, 0)]
    after = 10_000.0 + A + 50
    running = [_sent(1, 10_000.0 - A - 100, 0.0, 0), _sent(1, after, 10_500.0, 1)]
    edge = [_sent(1, 0.0, 0.0, 0), _sent(1, after, 10_000.0 + 10, 1)]
    missing = [_sent(1, after, 10_500.0, 5)]
    for case, reason in ((running, "own counter running"), (edge, "edge"),
                         (missing, "previous not captured")):
        hist, why = cf.classify(busy + case, TYPES)
        assert not hist and why[reason] == 1


def _trace(reading: str, fps: float, seed: int, secs: float = 20.0) -> tuple[dm.Result, list]:
    rules = [mc.radios(reading)[t][1] for t in ("pi4", "pi4", "pi3")]
    tr: list = []
    r = dm.run(rules, fps, mc.TF, slot_s=mc.SLOT, delta_s=mc.DELTA, seed=seed, sim_time_s=secs,
               trace=tr)
    return r, tr


def test_tracing_does_not_change_the_simulation() -> None:
    rules = [mc.radios("H-all early")[t][1] for t in ("pi4", "pi4", "pi3")]
    plain = dm.run(rules, 87.0, mc.TF, slot_s=mc.SLOT, delta_s=mc.DELTA, seed=3, sim_time_s=20.0)
    r, tr = _trace("H-all early", 87.0, 3)
    assert dm.run(rules, 87.0, mc.TF, slot_s=mc.SLOT, delta_s=mc.DELTA, seed=3,
                  sim_time_s=20.0, trace=[]) == plain
    assert len(tr) == r.frames and all(s >= a for _k, a, s, _l in tr)


@pytest.mark.parametrize("reading", ["H-post", "H-all early"])
def test_classifier_reproduces_the_simulation_labels(reading: str) -> None:
    """The hardware rule, applied to the simulation's trace with 5 % of frames and every collided
    frame missed and the enqueue times early by up to 40 µs, over 600 s (a third of a load's
    session), stays within half of each Pi 4 histogram's fit threshold of the simulation's own
    labels: misclassification uses at most half the fit budget (predictions/C2.md)."""
    r, tr = _trace(reading, 87.0, 101, secs=600.0)
    truth: dict[tuple[str, str], dict[int, int]] = {}
    for st, kind, sl, c in r.slots:
        if kind in cp.KINDS:
            h = truth.setdefault((("pi4", "pi4", "pi3")[st], kind), {})
            h[sl] = h.get(sl, 0) + c
    rng, seqs, frames = random.Random(7), [0, 0, 0], []
    for k, a, s, lost in sorted(tr, key=lambda x: x[1]):
        q, seqs[k] = seqs[k], seqs[k] + 1
        if lost or rng.random() < 0.05:
            continue
        frames.append(cf.Sent(k + 1, s * 1e6, a * 1e6 - 40 * rng.random(), q))
    hist, _ = cf.classify(frames, TYPES)
    _pred, thr = cf.load_predictions()
    for key in (("pi4", "defer_fresh"), ("pi4", "defer_frozen")):
        d = cp.tv(cp.binned(cp.normalise(truth[key]), cp.COARSE),
                  cp.binned(cp.normalise(hist[key]), cp.COARSE))
        assert d < thr[87.0][key] / 2, (key, d)


def test_a_post_receive_wait_equal_to_the_wait_changes_nothing() -> None:
    """`d_rx_s` (C2's calibration, 2026-12-04) set equal to `d_s` reproduces the run without it."""
    import dataclasses  # noqa: PLC0415

    rules = [mc.radios("H-post")[t][1] for t in ("pi4", "pi4", "pi3")]
    same = [dataclasses.replace(r, d_rx_s=r.d_s) for r in rules]
    a = dm.run(rules, 87.0, mc.TF, slot_s=mc.SLOT, delta_s=mc.DELTA, seed=4, sim_time_s=20.0)
    b = dm.run(same, 87.0, mc.TF, slot_s=mc.SLOT, delta_s=mc.DELTA, seed=4, sim_time_s=20.0)
    assert a == b


def test_a_longer_post_receive_wait_moves_deferred_starts() -> None:
    """With d_rx = d + 44 µs every station's start after another's frame is at least d_rx after it,
    while after its own frame alone the wait stays d."""
    import dataclasses  # noqa: PLC0415

    rules = [dataclasses.replace(mc.radios("H-post")[t][1], d_rx_s=94e-6) for t in ("pi4", "pi4")]
    tr: list = []
    dm.run(rules, 87.0, mc.TF, slot_s=mc.SLOT, delta_s=mc.DELTA, seed=2, sim_time_s=20.0, trace=tr)
    seq = sorted(tr, key=lambda x: x[2])
    pairs = [(a[0] == b[0], b[2] - a[2] - mc.TF) for a, b in zip(seq, seq[1:], strict=False)
             if b[2] > a[2] + mc.TF]
    other = [g for same, g in pairs if not same]
    own = [g for same, g in pairs if same]
    assert min(other) >= 94e-6 - 1e-9
    assert min(own) == pytest.approx(50e-6, abs=1e-9)

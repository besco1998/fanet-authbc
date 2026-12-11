"""The hardware figures read what the registrations scored (analysis/figures_hardware.py).

Known answers from the outcomes: five valid four-radio sessions (predictions/W1ad.md lists them);
HS2's 13 scored points and its four reported ones (predictions/HS2.md); the contention model
registered twice where HS2 and W1g overlap, equal there; V1a failed at all three points, V1b held
at three of three, HS1 held at nine of thirteen with P12 and P13 unscored (predictions/V1a.md,
predictions/V1b.md).
"""
from __future__ import annotations

import importlib.util
import statistics as st
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "figures_hardware", REPO / "analysis" / "figures_hardware.py")
assert SPEC is not None and SPEC.loader is not None
fh = importlib.util.module_from_spec(SPEC)
sys.modules["figures_hardware"] = fh
SPEC.loader.exec_module(fh)


def test_the_five_valid_sessions_and_nothing_else() -> None:
    pts, cross = fh.hardware()
    assert len(fh.SESSIONS) == 5
    assert not any("s1" in f or "w1h" in f or "w1aa" in f or "w1ab" in f for f in fh.SESSIONS)
    assert sorted(pts["P"]) == [9.0, 9.25, 9.5, 9.75]
    assert sorted(pts["A"]) == [29.0, 30.0, 31.0, 32.0]
    assert all(len(v) == 5 for d in pts.values() for v in d.values())
    # P9 as each session scored it, and the mean the figure draws
    assert pts["P"][9.0] == [0.95951, 0.96271, 0.96404, 0.96376, 0.96273]
    assert round(st.mean(pts["P"][9.0]), 5) == 0.96255
    # one registered prediction of each crossing, the same in every session
    assert {p for _, p in cross["A"]} == {29.502} and {p for _, p in cross["P"]} == {8.929}


def test_hs2_points_are_the_scored_ones() -> None:
    below = fh.hs2()
    labels = {f"{k}{n:g}" for run in below.values() for k, d in run.items() for n in d}
    assert labels == {"A10", "A13", "A16", "A19", "A22", "A25", "A28",
                      "P3", "P4", "P5", "P6", "P7", "P8"}
    # A16 sits on the model: measured/model 0.999 in the outcome
    assert abs(below["HS2-L"]["A"][16.0][0] - 0.99425) < 5e-6


def test_the_model_is_one_registered_curve() -> None:
    m = fh.four_board_model_all()
    assert len(m["A"]) == 11 and len(m["P"]) == 10
    assert m["A"][31.0] == 0.92299 and m["P"][9.75] == 0.8877
    assert m["A"][29.0] == 0.95693      # registered by HS2 and by W1g, equal


def test_three_radio_verdicts_match_the_outcomes() -> None:
    d = fh.three_radio_points()
    assert [p["held"] for p in d["v1a"]] == [False, False, False]
    assert [p["held"] for p in d["v1b"]] == [True, True, True]
    assert len(d["hs1"]) == 13 and sum(bool(p["held"]) for p in d["hs1"]) == 9
    missed = sorted(str(p["label"]) for p in d["hs1"] if not p["held"])
    assert missed == ["A22", "A25", "A31", "P9"]
    # the closed form under the radios at every V1a point (optimistic, about 43 %)
    assert all(float(p["model"]) < float(p["loss"]) for p in d["v1a"])

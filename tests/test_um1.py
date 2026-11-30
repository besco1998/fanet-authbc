"""U-M1's cells, predictions and scorer (`analysis/um1.py`, `predictions/UM1.md`): the cells are
new, the predictions are the model's code, the limits stated before the run are on the cells they
cover, and the scorer reads known results back at ±10 %."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]

import um1  # noqa: E402


def test_sixteen_cases_under_four_readings() -> None:
    assert len(um1.CELLS) == 16 and len(um1.READINGS) == 4
    assert len(um1.predictions()) == 64
    assert {c.form for c in um1.CELLS} == {"few", "many"}
    assert any(c.payload == 300 for c in um1.CELLS), "a second frame size"
    assert sum(1 for c in um1.CELLS if c.form == "many" and "pi3" in c.types) == 2, "the type mix"


def test_the_cells_are_new() -> None:
    assert um1.scan_prior() == []
    assert set(um1.SEEDS).isdisjoint(range(1, 121)), "no seed of the development check"


def test_predictions_are_the_model_code() -> None:
    for p in um1.predictions()[:8]:
        cell = next(c for c in um1.CELLS if c.name == p["cell"])
        assert p["model"] == um1.model_loss(cell, str(p["reading"]))


def test_the_stated_limits_sit_on_their_cells() -> None:
    labels = {(p["cell"], p["reading"]): str(p["limit"]) for p in um1.predictions()}
    assert labels[("M1M25U45", "H-all")].startswith("H-all many-station")
    assert labels[("M1M25U45", "H-all early")].startswith("H-all many-station")
    assert "10-30" in labels[("M1M40U35", "H-all")]
    assert labels[("M1M25U45", "H-post")] == ""
    assert labels[("M1TRIO78", "H-post")].startswith("at the edge")
    assert labels[("M1TRIO61", "H-post")] == ""


def test_the_score_at_ten_percent(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(um1, "RAW", tmp_path)
    lines = ["cell,reading,seed,frames,lost"]
    for p in um1.predictions():
        # the simulation 5 % above the model for H-post; 12 % above for H-all (optimistic)
        factor = 1.05 if p["reading"] == "H-post" else 1.12 if p["reading"] == "H-all" else 1.0
        lost = round(float(str(p["model"])) * factor * 1_000_000)
        for seed in (1, 2):
            lines.append(f"{p['cell']},{p['reading']},{seed},1000000,{lost + seed - 1}")
    (tmp_path / "um1_runs.csv").write_text("\n".join(lines) + "\n")
    rows = um1.score()
    for r in rows:
        if r["reading"] == "H-all":
            assert r["held"] == 0 and r["side"] == "optimistic"
        else:
            assert r["held"] == 1 and r["side"] == ""


def test_the_registration_holds_the_generated_predictions() -> None:
    assert um1.markdown() in (REPO / "predictions" / "UM1.md").read_text()

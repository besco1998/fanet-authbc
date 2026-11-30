"""U-CMP (predictions/UCMP.md): the published comparators reproduce what the registration says
they reproduce, the adapted forms behave as models of loss, and the registered predictions are what
the driver computes.

Test vectors: Ma & Chen 2008 Table IV; HVS Fig. 5 read-offs; the unified model's (G25) vectors of
docs/revision/model_derivations_and_validation.md §8.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import ucmp  # noqa: E402
from comparators import common, hvs, ma_chen_2008, mcr, sep  # noqa: E402

from authbc.models import periodic_capacity as pc  # noqa: E402


def test_ma_chen_table_iv_reproduced_to_four_decimals() -> None:
    for r in ma_chen_2008.reproduce():
        assert abs(r["ours"] - r["printed"]) < 1.5e-4, r


def test_ma_chen_printed_closed_form_differs_from_its_series() -> None:
    # the apparent misprint is real arithmetic, not a transcription of ours
    assert ma_chen_2008.pdr_closed_form_as_printed(5, 32) == pytest.approx(0.7720, abs=1e-4)
    assert ma_chen_2008.pdr(5, 32) == pytest.approx(0.7793, abs=1e-4)


def test_hvs_fig5_reproduced_within_readoff() -> None:
    for r in hvs.reproduce():
        assert abs(r["abs_err"]) <= hvs.READOFF_ABS, r


def test_mcr_not_reproduced_under_either_reading() -> None:
    for step5 in ("printed", "per_class"):
        worst = max(abs(r["rel_err_pct"]) for r in mcr.reproduce(step5))
        assert worst > 100 * mcr.TOL_REL


def test_sep_not_reproduced_by_our_inputs_or_the_authors_code() -> None:
    assert max(abs(r["abs_err"]) for r in sep.reproduce()) > sep.TOL_ABS
    assert max(abs(r["rel_err_pct"]) for r in sep.reproduce_authors_code()) > 2.0


def test_scored_models_are_only_the_reproduced_ones() -> None:
    assert set(ucmp.SCORED_MODELS) == {"ours_root_g25", "ours_g9", "hvs"}


@pytest.mark.parametrize("mod", [hvs, mcr, sep])
def test_adapted_loss_rises_with_n_and_has_adaptations(mod) -> None:
    a = ucmp.Cell("x", "t", "80211a", 16, 0.05, 173, 12.5)
    acc = a.acc
    losses = [mod.loss(n, a.fps, a.tf_s, acc.slot_s, acc.difs_s, acc.w) for n in (2, 20, 60, 120)]
    assert losses == sorted(losses) and 0 <= losses[0] < losses[-1] <= 1
    assert len(mod.ADAPTATIONS) >= 4


def test_capacity_rule_returns_the_root() -> None:
    assert common.capacity(lambda n: n / 100, 0.05) == pytest.approx(5.0, abs=1e-9)


@pytest.mark.parametrize("n,rho,r", [(8, 0.678, 0.6263), (28, 0.743, 0.7470), (120, 0.536, 0.9651)])
def test_g25_vectors(n: int, rho: float, r: float) -> None:
    assert pc.r_bb(n, rho) == pytest.approx(r, abs=1e-4)


def test_forty_cells_and_registered_predictions_match_the_driver() -> None:
    cells = ucmp.cells()
    assert len(cells) == 40
    groups = ("stored18", "window_eps", "ug25")
    assert [sum(c.group == g for c in cells) for g in groups] == [18, 6, 16]
    with ucmp.PRED.open(encoding="utf-8") as fh:
        stored = list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))
    fresh = ucmp.predict()
    assert [r["cell"] for r in stored] == [r["cell"] for r in fresh]
    for s, f in zip(stored, fresh, strict=True):
        for m in ucmp.MODELS:
            assert float(s[m]) == pytest.approx(f[m], abs=1e-4), (s["cell"], m)

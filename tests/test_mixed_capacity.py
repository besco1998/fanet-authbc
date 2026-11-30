"""U-MIX (predictions/UMIX.md): the mixed-swarm model reduces to (G5)+(G25) and (G9) with one class,
its event simulator reduces to Mohamed's rule-A loop, and the registered predictions are what the
driver computes.
"""
from __future__ import annotations

import csv
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import closed_form_model as cfm  # noqa: E402
import mixed_event  # noqa: E402
import umix  # noqa: E402

from authbc.models import mixed_capacity as mc  # noqa: E402
from authbc.models import periodic_capacity as pc  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402

TF_D = uc.airtime_s(phy.OFDM_20MHZ_6M, 173)


@pytest.mark.parametrize("eps", [0.02, 0.05])
def test_one_class_is_the_root_of_g5_with_g25(eps: float) -> None:
    one = [mc.StationClass(1.0, 12.5, TF_D)]
    assert mc.n_root_mixed(one, eps, uc.A80211A) == pytest.approx(
        pc.n_root_periodic(12.5, TF_D, eps, uc.A80211A), rel=1e-12)


def test_one_class_law_is_g9() -> None:
    one = [mc.StationClass(1.0, 12.5, TF_D)]
    assert mc.n_law_mixed(one, 0.05, uc.A80211A) == pytest.approx(
        uc.n_law(12.5, TF_D, 0.05, uc.A80211A), rel=1e-12)


def test_two_identical_classes_are_one() -> None:
    two = [mc.StationClass(0.4, 12.5, TF_D), mc.StationClass(0.6, 12.5, TF_D)]
    assert mc.n_root_mixed(two, 0.05, uc.A80211A) == pytest.approx(
        pc.n_root_periodic(12.5, TF_D, 0.05, uc.A80211A), rel=1e-9)


def test_light_station_binds() -> None:
    c = umix.CELLS["MIXAH25E5"]
    heavy, light = mc.class_losses(c.root(), c.classes(), c.acc, c.eps)
    assert light > heavy


def test_shares_must_sum_to_one() -> None:
    with pytest.raises(ValueError):
        mc.class_losses(10, [mc.StationClass(0.5, 12.5, TF_D)], uc.A80211A, 0.05)


@pytest.mark.parametrize("seed", [0, 3])
def test_event_simulator_with_one_class_is_mohameds_loop(seed: int) -> None:
    sent, lost = mixed_event.simulate([20], [12.5], [TF_D], w=16, delta=4e-6, slot=9e-6,
                                      difs=34e-6, dur=5.0, seed=seed)
    ref = cfm.simulate(20, 12.5, TF_D, dur=5.0, seed=seed)
    assert lost[0] / sent[0] == pytest.approx(ref, abs=1e-15)


def test_split_rounds_the_heavy_count() -> None:
    assert mixed_event.split(74, 0.25) == (18, 56)
    assert mixed_event.split(9, 0.75) == (7, 2)


def test_eight_cells_and_registered_predictions_match() -> None:
    assert len(umix.cells()) == 8
    with umix.PRED.open(encoding="utf-8") as fh:
        stored = list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))
    fresh = umix.predict()
    assert [r["cell"] for r in stored] == [r["cell"] for r in fresh]
    for s, f in zip(stored, fresh, strict=True):
        for k in ("root_mixed_g25", "law_mixed_g9", "root_mixed_poisson"):
            assert float(s[k]) == pytest.approx(f[k], abs=1e-4), (s["cell"], k)

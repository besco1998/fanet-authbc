"""Work package C: the closed-form elasticities of (G9) are its derivatives, and they obey the
scaling identity of the law.

Test vectors: (G9) itself (finite differences); the identity that scaling every time (T_f, δ, σ,
DIFS) by λ and f by 1/λ leaves N_max unchanged, so e_T + e_δ + e_σ + e_DIFS = e_f = −1.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import sensitivity_closed_form as sc  # noqa: E402

POINTS = [(c, s) for s in ("80211a", "80211b") for c in sc.CONFIGS]


@pytest.mark.parametrize("cfg,std", POINTS)
def test_closed_form_equals_finite_differences_of_g9(cfg: str, std: str) -> None:
    p = sc.point(cfg, std)
    e, fd = sc.elasticities(p), sc.fd_g9(p)
    for k, v in fd.items():
        assert e[k] == pytest.approx(v, abs=1e-6), k


@pytest.mark.parametrize("cfg,std", POINTS)
def test_time_scaling_identity(cfg: str, std: str) -> None:
    e = sc.elasticities(sc.point(cfg, std))
    assert e["T_f"] + e["delta"] + e["sigma"] + e["DIFS"] == pytest.approx(e["f"], abs=1e-9)


def test_tau0_elasticity_is_its_share_of_d() -> None:
    p = sc.point("D", "80211a")
    e = sc.elasticities(p)
    # e_τ0 = −τ0/D and e_T = −κT/D share the denominator D = κ(T − δ) + τ0
    kappa = 1 - p.eps / 2
    assert e["tau0"] / e["T_f"] == pytest.approx(
        (-e["tau0"] * (kappa * (p.tf - p.delta)) / (1 + e["tau0"])) / (kappa * p.tf), rel=1e-9)


def test_variant_s_loses_nothing_when_frames_never_meet() -> None:
    # two stations at 1 frame/s with 100 µs frames over 5 s: no overlap is possible to miss
    loss = sc.simulate_s(2, 1.0, 100e-6, 16, 4e-6, 9e-6, 34e-6, dur=5.0, seed=1)
    assert loss == 0.0


def test_hardware_band_is_below_the_standard_window() -> None:
    p = sc.point("D", "80211b")
    hw = sc.hardware_band(p)
    assert hw["all"][1] < sc.n_root_of(p)        # every W in 4–18 is below the standard's 32

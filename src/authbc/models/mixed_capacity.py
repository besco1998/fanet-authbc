"""The unified model for a mixed swarm: classes of station with different frame rates and airtimes
(work package B of docs/prompts/MODEL_IMPROVEMENTS_PROMPT.md; the derivation is in
docs/revision/2026-11-30_model_improvements.md §B, registered in predictions/UMIX.md).

What changes from (G5) with (G25), for a frame of a station of class i, all others counted:

* ν_i = Σ_k n'_k f_k, with n'_k = n_k − [k = i] (the others), so γ = ν_i·DIFS, η = ν_i·σ(W − 1)/2
  and the detection term 2δν_i(1 + a) keep their form;
* a_i = Σ_k n'_k f_k (T_k − δ)(1 − p/2): the busy share is the sum of the classes' shares;
* (G25) for streams of different periods: the bridge term of the N·D/D/1 queue is the variance
  deficit Σ_j u_j² of the others' work (u_j = f_j T_j), against n·u² for n equal streams. So R takes
  the participation number n_eff = (Σ_j u_j)² / Σ_j u_j², which is n − 1 for equal stations;
* the loss of one frame does not depend on its own length (G5's three events are starts), so the
  classes differ only through which station is left out of the sums.

The total delivery is frame-weighted, as ns-3's delivered fraction is:
1 − Σ_i n_i f_i p_i / Σ_i n_i f_i.

**The two-constant law for a mix, (G9) generalised.** With c_k = f_k[κ(T_k − δ) + τ0], the station
whose others' sum is largest binds: Σ_{k≠i} c_k ≤ ρ*. That is the station with the smallest c_i,
a light one. With N stations, a share h of class H and 1 − h of class L, L binding:
N·(h c_H + (1 − h) c_L) − c_L = ρ*, so N_max = (ρ* + c_L)/(h c_H + (1 − h) c_L). With equal
classes it is 1 + ρ*/c, (G9).
"""
from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from authbc.models import periodic_capacity as pc
from authbc.models import unified_capacity as uc


@dataclass(frozen=True)
class StationClass:
    share: float          # share h of the N stations
    fps: float            # frames per second per station
    tf_s: float           # airtime T_f without DIFS


def _class_loss(counts: Sequence[float], classes: Sequence[StationClass], i: int,
                acc: uc.Access, p: float, periodic: bool) -> float:
    others = [n - (1 if k == i else 0) for k, n in enumerate(counts)]
    nu = sum(n * c.fps for n, c in zip(others, classes, strict=True))
    a = sum(n * c.fps * (c.tf_s - acc.delta_s) for n, c in zip(others, classes, strict=True))
    a *= 1 - p / 2
    gam, eta = nu * acc.difs_s, nu * acc.slot_s * (acc.w - 1) / 2
    if 1 - gam - a <= 0:
        return 1.0
    k_bar = a * (1 + gam + 2 * eta) / (1 - gam - a)                       # (G4)
    if periodic:
        u = [(n, c.fps * c.tf_s) for n, c in zip(others, classes, strict=True)]
        n_eff = sum(n * x for n, x in u) ** 2 / sum(n * x * x for n, x in u)
        k_bar *= pc.r_bb(n_eff, a + gam)                                    # (G25), mixed
    return min(1.0, a * k_bar / (acc.w + k_bar) + gam * (2 * a / acc.w + gam)
               + 2 * acc.delta_s * nu * (1 + a))


def class_losses(n_nodes: float, classes: Sequence[StationClass], acc: uc.Access,
                 p_fixed: float, periodic: bool = True) -> list[float]:
    """The loss of a frame of each class at N stations, with p held at `p_fixed` inside a."""
    if abs(sum(c.share for c in classes) - 1) > 1e-9:
        raise ValueError("class shares must sum to 1")
    counts = [c.share * n_nodes for c in classes]
    return [_class_loss(counts, classes, i, acc, p_fixed, periodic) for i in range(len(classes))]


def total_loss(n_nodes: float, classes: Sequence[StationClass], acc: uc.Access,
               p_fixed: float, periodic: bool = True) -> float:
    """Frame-weighted loss over all classes (ns-3's 1 − delivered fraction)."""
    p = class_losses(n_nodes, classes, acc, p_fixed, periodic)
    w = [c.share * c.fps for c in classes]
    return sum(x * y for x, y in zip(w, p, strict=True)) / sum(w)


def n_root_mixed(classes: Sequence[StationClass], eps: float, acc: uc.Access,
                 periodic: bool = True) -> float:
    """N where the total loss reaches ε (bisection on a real N ≥ 2, p = ε inside a)."""
    load = sum(c.share * c.fps * c.tf_s for c in classes)
    lo, hi = 2.0, 1.0 / load + 2.0
    for _ in range(80):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if total_loss(mid, classes, acc, eps, periodic) < eps else (lo, mid)
    return lo


def n_law_mixed(classes: Sequence[StationClass], eps: float, acc: uc.Access) -> float:
    """(G9) generalised: the binding station (smallest c) sees ρ* from all the others."""
    rho, tau0 = uc.dcf_constants(eps, acc)
    kappa = 1 - eps / 2
    c = [cl.fps * (kappa * (cl.tf_s - acc.delta_s) + tau0) for cl in classes]
    mean_c = sum(cl.share * ck for cl, ck in zip(classes, c, strict=True))
    return (rho + min(c)) / mean_c

"""Shared pieces of the comparators: the capacity crossing and the adaptation record
(`docs/revision/model_derivations_and_validation.md` §10.2 for the crossing rule).

The ns-3 crossing is the real-valued node count at which mean delivery equals 1 − ε, read by
linear interpolation between simulated N. The models give a loss for real N, so the model
capacity is the real root of loss(N) = ε, found by bisection — the rule `unified_capacity.n_root`
uses for the unified model.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

LossFn = Callable[[float], float]


@dataclass(frozen=True)
class Adaptation:
    """One change from the published model that our scenario forces."""

    item: str
    published: str
    ours: str
    reason: str


def capacity(loss_of_n: LossFn, eps: float, n_hi: float = 4000.0) -> float:
    """Real N ≥ 2 where loss_of_n(N) = eps; loss must rise with N on [2, n_hi].

    Returns 2.0 if the loss already exceeds eps at N = 2 (no network of two meets it), and
    raises if the loss never reaches eps below n_hi (the model is outside its range).
    """
    lo, hi = 2.0, n_hi
    if loss_of_n(lo) >= eps:
        return lo
    if loss_of_n(hi) < eps:
        raise ValueError(f"loss stays below {eps} up to N = {n_hi}")
    for _ in range(100):
        mid = 0.5 * (lo + hi)
        if loss_of_n(mid) < eps:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)

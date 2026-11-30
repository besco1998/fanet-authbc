"""The hardware-matched loss of broadcast DCF: the unified model's loss (G4)–(G5) and the
finite-station form, with each station's own backoff distribution and fixed wait as inputs.

Derived in `docs/reports/2026-11-29_matched_model/` from the literature surveyed there
(decided by Mohamed on 2026-11-29, docs/DECISIONS.md). **A proposal: nothing is registered against
it until Mohamed accepts the derivation.**

* **The collision kernel** (`kappa`): two contenders transmit together when their starts, each its
  fixed wait plus its counter in slots, fall closer than the detection window δ. This is
  Tinnirello and Bianchi's per-cycle rule (IEEE/ACM ToN 18(2), 2010, Eq. 1: the minimum of counter
  plus offset), generalised from whole-slot offsets to absolute times.
* **The tie per count:** counters run down and freeze together, so co-waiting frames go out in
  counter order, and the tagged frame is lost to a tie iff a co-waiter starts within δ of it:
  1 − ∏(1 − κ). For a geometric co-waiting count of mean K this averages to
  K κ̄/(1 + K κ̄), which for a uniform window and equal waits is exactly (G5)'s K/(W + K).
* **Two kinds of co-waiter** (found by the desk check, 2026-11-29). One that drew in the same busy
  period as the tagged frame holds a fresh draw: kernel κ. One left from an earlier busy period
  holds the counter it was frozen at, decremented, never 0 (a counter at zero sends): kernel
  κ_L, the fresh draw against the draw conditioned on being nonzero. Tinnirello and Bianchi's
  collision statistics use the counter a station carries into the cycle (ToN 18(2), 2010, §III-C,
  Eq. 2, p. 544), the frozen value decremented when the cycle did not involve it (§IV, Case 2,
  p. 545). The same-period share is a/K from (G4)'s own count K = a(2E[M] − 1). For a draw flat
  over 1 … W − 1 (uniform, or C1's shapes) κ_L is exact on average whatever the residual's shape;
  for a uniform draw κ_L = κ = 1/W, so (G5) stays the exact special case.
* **The countdown assumption** (Mohamed's amendment (b), 2026-11-30): H6 assumes a frozen counter
  of 1 cannot send at the end of DIFS (the legacy countdown). With `early_countdown`, a counter is
  also decremented at the DIFS boundary and a leftover starts one slot earlier (the document's
  H7), which brings back ties between leftovers and fresh zero draws. A uniform draw still gives
  κ_L = 1/W. Not modelled: leftovers that start at the end of DIFS also meet gap frames
  (second order in the gap term; the event simulation includes it).
* **The busy share** a = ν(T_f − δ)(1 − p/2): Hassan, Vu and Sakurai (IEEE TVT 60(8), 2011,
  Eq. 6), as in (G5).
* **Immediate access** of a frame that finds the medium idle, and a backoff for one that finds it
  busy: Hassan et al. 2011, §III-B, cases 1–3; rule set A.
* **Station-specific attempt behaviour:** Ramaiyan, Kumar and Altman (IEEE/ACM ToN 16(5), 2008,
  Eq. 1) give each node its own backoff, as here, though mean-only.

**What C2 must decide** is which distribution a frame that finds the medium busy draws from: the
one measured after a station's own frame (H-all), or a plain uniform window (H-post). Each `Radio`
carries the deferral distribution it is given; nothing here chooses between them.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass

from authbc.models import unified_capacity as uc


@dataclass(frozen=True)
class Radio:
    """One radio type: its fixed wait after the medium turns idle, the distribution of the slot a
    frame that finds the medium busy starts in after that wait (observed slots: under the early
    countdown, a raw counter c starts in slot max(c − 1, 0)), and its countdown rule."""

    name: str
    d_s: float
    p_defer: tuple[float, ...]
    early_countdown: bool = False         # decremented at the end of the wait (DIFS boundary)

    def __post_init__(self) -> None:
        if self.d_s <= 0 or not self.p_defer or min(self.p_defer) < 0:
            raise ValueError("need d_s > 0 and a nonnegative, nonempty distribution")
        if abs(sum(self.p_defer) - 1) > 1e-9:
            raise ValueError("the counter distribution must sum to 1")

    @property
    def mean_slots(self) -> float:
        return sum(k * q for k, q in enumerate(self.p_defer))


def uniform(w: int) -> tuple[float, ...]:
    """The standard's draw: uniform over 0 … W − 1."""
    if w < 1:
        raise ValueError("W ≥ 1")
    return tuple([1.0 / w] * w)


def zero_mass(q0: float, w_minus_1: int) -> tuple[float, ...]:
    """A share q0 at zero, the rest uniform over 1 … W − 1 (C1's shape for the Pi 4s)."""
    if not 0 <= q0 <= 1 or w_minus_1 < 1:
        raise ValueError("need 0 ≤ q0 ≤ 1 and W − 1 ≥ 1")
    return (q0, *[(1 - q0) / w_minus_1] * w_minus_1)


def standard(acc: uc.Access, name: str = "standard") -> Radio:
    """A radio that follows rule set A: DIFS, then uniform over the standard's window."""
    return Radio(name, acc.difs_s, uniform(acc.w))


def _near(x: float, y: float, delta: float) -> bool:
    return abs(x - y) < delta - 1e-15


def kappa(ri: Radio, k: int, rj: Radio, slot_s: float, delta_s: float) -> float:
    """κ_ij(k): the probability that a deferred frame of j starts within δ of i's start, i having
    drawn k."""
    return _deferred_hits(rj, ri.d_s + slot_s * k, slot_s, delta_s)


def _leftover(r: Radio) -> Radio | None:
    """The slot a co-waiter left from an earlier busy period starts in: its draw conditioned on
    being nonzero (H6), since a counter at zero sends. Under the early countdown it is decremented
    once more at the end of the wait, so it starts one slot earlier (the document's H7): a
    leftover of 1 starts at the end of DIFS. None if the draw is always zero (such a radio never
    leaves a counter)."""
    rest = 1 - r.p_defer[0]
    if rest <= 1e-12:
        return None
    left = [q / rest for q in r.p_defer[1:]]
    return Radio(r.name, r.d_s, tuple(left) if r.early_countdown else (0.0, *left))


def kappa_left(ri: Radio, rj: Radio, slot_s: float, delta_s: float) -> float:
    """κ_L,ij: the probability that a fresh draw and a leftover counter start within δ, averaged
    over the pair and over both roles (i fresh against j left, and j fresh against i left)."""

    def one_way(fresh: Radio, left: Radio) -> float:
        lft = _leftover(left)
        if lft is None:
            return 0.0
        return sum(q * kappa(fresh, k, lft, slot_s, delta_s) for k, q in enumerate(fresh.p_defer))

    return (one_way(ri, rj) + one_way(rj, ri)) / 2


def _mixed_kernel(
    ri: Radio, k: int, rj: Radio, w_same: float, k_left: float, slot_s: float, delta_s: float
) -> float:
    """The kernel against one co-waiter of j's type: same-period with weight w_same, else left
    (k_left = κ_L,ij, which does not depend on k)."""
    return w_same * kappa(ri, k, rj, slot_s, delta_s) + (1 - w_same) * k_left


def _gap_hits(rj: Radio, t: float, delta_s: float) -> float:
    """1 if j's immediate (gap) frame, starting at d_j, lands within δ of t."""
    return 1.0 if _near(rj.d_s, t, delta_s) else 0.0


def _deferred_hits(rj: Radio, t: float, slot_s: float, delta_s: float) -> float:
    """q_j(t): the probability that a deferred frame of j starts within δ of t. Starts lie on
    j's lattice d_j + σl, so only the counts l within δ/σ of (t − d_j)/σ are looked at."""
    lo = max(0, math.floor((t - rj.d_s - delta_s) / slot_s))
    hi = min(len(rj.p_defer) - 1, math.ceil((t - rj.d_s + delta_s) / slot_s))
    return sum(rj.p_defer[j] for j in range(lo, hi + 1) if _near(rj.d_s + slot_s * j, t, delta_s))


KRatio = Callable[[float], float]


def terms_many(
    nu: float,
    tf_s: float,
    mix: Mapping[Radio, float],
    tagged: Radio,
    slot_s: float,
    delta_s: float,
    p: float,
    k_ratio: KRatio | None = None,
) -> dict[str, float] | None:
    """The matched (G4)–(G5) for a tagged radio among many stations whose types have the shares
    `mix`, all sending f frames/s of airtime T_f; ν = (N − 1)f. None where it saturates."""
    a = nu * (tf_s - delta_s) * (1 - p / 2)
    gam = nu * tagged.d_s
    eta = nu * slot_s * tagged.mean_slots
    if 1 - gam - a <= 0:
        return None
    k_g4 = a * (1 + gam + 2 * eta) / (1 - gam - a)
    w_same = a / k_g4 if k_g4 > 0 else 1.0  # (G4): a of the a(2E[M] − 1) drew in the same period
    k = k_g4 * (k_ratio(a + gam) if k_ratio is not None else 1.0)
    k_left = {r: kappa_left(tagged, r, slot_s, delta_s) for r in mix}
    tie = 0.0
    for kk, q in enumerate(tagged.p_defer):
        kbar = sum(
            x * _mixed_kernel(tagged, kk, r, w_same, k_left[r], slot_s, delta_s)
            for r, x in mix.items()
        )
        tie += q * k * kbar / (1 + k * kbar)
    tie *= a
    t0 = tagged.d_s
    gap_own = gam * (
        a * sum(x * _deferred_hits(r, t0, slot_s, delta_s) for r, x in mix.items())
        + nu * sum(x * r.d_s * _gap_hits(r, t0, delta_s) for r, x in mix.items())
    )
    gap_deferred = a * sum(
        q * nu * sum(x * r.d_s * _gap_hits(r, t0 + slot_s * kk, delta_s) for r, x in mix.items())
        for kk, q in enumerate(tagged.p_defer)
    )
    return {
        "tie": tie,
        "gap": gap_own + gap_deferred,
        "detection_window": 2 * delta_s * nu * (1 + a),
    }


def terms_few(
    stations: Sequence[Radio],
    tagged_index: int,
    f: float,
    tf_s: float,
    slot_s: float,
    delta_s: float,
    p: float,
) -> dict[str, float] | None:
    """The matched finite-station form: N stations listed one by one, the tagged one among them.

    As in the finite-station form, the station whose transmission makes the busy period is
    neither co-waiting nor a gap sender; each of the m = N − 2 bystanders co-waits independently
    with probability π = K_N/m. The tie is averaged over which other station is transmitting.

    Of K_N, a co-waiter from a different busy period needs a third bystander: with periodic
    sources the station that made the tagged frame's busy period has just sent and does not send
    again within the wait (the argument by which this form already excludes it), so only
    (m − 1)/m of (G4)'s different-period share K_N − a₁ is open, and none at N = 3."""
    n_nodes = len(stations)
    if n_nodes < 2:
        raise ValueError("N ≥ 2")
    n, m = n_nodes - 1, n_nodes - 2
    tagged = stations[tagged_index]
    others = [s for i, s in enumerate(stations) if i != tagged_index]
    nu = n * f
    a = nu * (tf_s - delta_s) * (1 - p / 2)
    gam = nu * tagged.d_s
    eta = nu * slot_s * tagged.mean_slots
    if 1 - gam - a <= 0:
        return None
    share = m / n
    a1, g1, e1 = share * a, share * gam, share * eta
    k_n = a1 * (1 + g1 + 2 * e1) / (1 - g1 - a1)
    pi = min(1.0, k_n / m) if m > 0 else 0.0
    w_same = 1 - (1 - a1 / k_n) * (m - 1) / m if m > 0 and k_n > 0 else 1.0
    k_left = {r: kappa_left(tagged, r, slot_s, delta_s) for r in set(others)}
    tie = gap = 0.0
    t0 = tagged.d_s
    for t_index in range(n):  # which other station is transmitting
        bystanders = [s for i, s in enumerate(others) if i != t_index]
        survive = 0.0
        for kk, q in enumerate(tagged.p_defer):
            prod = 1.0
            for r in bystanders:
                prod *= 1 - pi * _mixed_kernel(tagged, kk, r, w_same, k_left[r], slot_s, delta_s)
            survive += q * prod
        tie += a * (1 - survive)
        gap += gam * sum(
            (a / n) * _deferred_hits(r, t0, slot_s, delta_s) + f * r.d_s * _gap_hits(r, t0, delta_s)
            for r in bystanders
        )
        gap += a * sum(
            q * sum(f * r.d_s * _gap_hits(r, t0 + slot_s * kk, delta_s) for r in bystanders)
            for kk, q in enumerate(tagged.p_defer)
        )
    return {"tie": tie / n, "gap": gap / n, "detection_window": 2 * delta_s * nu * (1 + a)}


def _fixed_point(terms: Callable[[float], dict[str, float] | None], p_fixed: float | None) -> float:
    """The loss at its damped fixed point in p (as `unified_capacity.loss`), or at p_fixed."""
    p = 0.0 if p_fixed is None else p_fixed
    for _ in range(300):
        t = terms(p)
        if t is None:
            return 1.0
        pn = min(1.0, sum(t.values()))
        if p_fixed is not None or abs(pn - p) < 1e-12:
            return pn
        p = 0.5 * (p + pn)
    return p


def loss_many(
    nu: float,
    tf_s: float,
    mix: Mapping[Radio, float],
    tagged: Radio,
    slot_s: float,
    delta_s: float,
    p_fixed: float | None = None,
    k_ratio: KRatio | None = None,
) -> float:
    """The matched (G5) loss of the tagged radio's frame."""
    return _fixed_point(
        lambda p: terms_many(nu, tf_s, mix, tagged, slot_s, delta_s, p, k_ratio), p_fixed
    )


def loss_few(
    stations: Sequence[Radio],
    tagged_index: int,
    f: float,
    tf_s: float,
    slot_s: float,
    delta_s: float,
    p_fixed: float | None = None,
) -> float:
    """The matched finite-station loss of the tagged station's frame."""
    return _fixed_point(
        lambda p: terms_few(stations, tagged_index, f, tf_s, slot_s, delta_s, p), p_fixed
    )


def mean_loss_few(
    stations: Sequence[Radio], f: float, tf_s: float, slot_s: float, delta_s: float
) -> float:
    """The loss averaged over the N stations (what a trio's pooled measurement sees)."""
    return sum(loss_few(stations, i, f, tf_s, slot_s, delta_s) for i in range(len(stations))) / len(
        stations
    )


def n_root_many(
    f: float,
    tf_s: float,
    eps: float,
    mix: Mapping[Radio, float],
    slot_s: float,
    delta_s: float,
    k_ratio_n: Callable[[float], KRatio] | None = None,
) -> float:
    """Capacity of a swarm with type shares `mix`: the N at which the share-weighted matched loss,
    with p = ε inside a, reaches ε (bisection on ν, as `unified_capacity.n_root`).

    `k_ratio_n(n_other)` gives (G25)'s periodic ratio for n_other other stations, or None for
    Poisson starts."""
    lo, hi = 0.0, 1.0 / tf_s
    for _ in range(80):
        mid = (lo + hi) / 2
        n_other = mid / f
        kr = k_ratio_n(n_other) if k_ratio_n is not None else None
        loss = sum(
            x * loss_many(mid, tf_s, mix, r, slot_s, delta_s, p_fixed=eps, k_ratio=kr)
            for r, x in mix.items()
        )
        lo, hi = (mid, hi) if loss < eps else (lo, mid)
    return 1 + lo / f


def tie_per_count_gap_from_fs(m: int, pi: float, w: int) -> float:
    """The difference between this form's tie per count and the finite-station form's, at m
    bystanders co-waiting with probability π and a uniform window W (relative to FS's):
    [1 − (1 − π/W)^m] / E_Binom(m,π)[M/(W + M)] − 1. Reported, as Mohamed decided on 2026-11-29."""
    fs = sum(math.comb(m, k) * pi**k * (1 - pi) ** (m - k) * k / (w + k) for k in range(1, m + 1))
    if fs == 0:
        return 0.0
    return (1 - (1 - pi / w) ** m) / fs - 1

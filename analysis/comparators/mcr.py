"""MCR: Ma, Chen & Refai 2009, non-saturated 802.11 broadcast for DSRC (the authors' extension of
Ma & Chen 2008 to Poisson arrivals and two service classes).

Source: X. Ma, X. Chen and H. H. Refai, "Performance and Reliability of DSRC Vehicular Safety
Communication: A Formal Analysis," EURASIP J. Wireless Commun. Netw. 2009, art. 969164,
doi:10.1155/2009/969164 (CC BY).

Each vehicle is an M/G/1 queue per class; the transmission probability per virtual slot is
τ = 2(1 − p0)/(W + 1) (eq. 2), p0 the empty-buffer probability, found by the iteration of §3.4
(Steps 1–6). The service time has the PGF of eqs. (9)–(12): a uniform backoff count, each slot
idle (one σ) or busy (⌈T'/σ⌉ slots, T' of eq. 3), then the frame. A tagged frame succeeds if no
other station in range transmits in the same virtual slot (eq. 8 without hidden nodes).

**Not reproduced (2026-11-30).** Fig. 4's theory curves, read off at 12 points before computing,
differ by −35…+12 % with Step 5 as printed, and by −6…+13 % with the per-class reading of
Step 5; the brief's tolerance is 2 %. The paper does not state L_H's MAC part or l_cs (taken as
28 B and R, fixed before comparing). By the brief's rule MCR is reported, not scored.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from comparators.common import Adaptation


@dataclass(frozen=True)
class Backoff:
    """K uniform on [k_lo, k_hi]; each backoff slot idle w.p. 1 − p_b (1 slot) or busy (m slots)."""

    k_lo: int
    k_hi: int


def service_moments(bo: Backoff, p_b: float, frame_slots: int, busy_slots: int
                    ) -> tuple[float, float]:
    """E[X], E[X²] in slots of X = frame_slots + Σ_{i≤K} H_i: eqs. (9), (11)–(12) differentiated."""
    ks = range(bo.k_lo, bo.k_hi + 1)
    e_k = sum(ks) / len(ks)
    var_k = sum(k * k for k in ks) / len(ks) - e_k**2
    e_h = (1 - p_b) + p_b * busy_slots                       # H_d'(1), eq. (9)
    var_h = (1 - p_b) + p_b * busy_slots**2 - e_h**2
    mean = frame_slots + e_k * e_h
    var = e_k * var_h + var_k * e_h**2
    return mean, var + mean**2


# --- as published: §4, Table 2, Fig. 4 -----------------------------------------------------------
SLOT_PUB, DIFS_PUB, PROP_PUB = 16e-6, 64e-6, 1e-6      # Table 2
LH_TIME_PUB = 40e-6 + 8e-6                               # Table 2: preamble + PLCP header
MAC_BYTES_PUB = 28        # MAC header + FCS — assumed (L_H = PHYhdr + MAChdr, size not given)
W0_PUB, WM_PUB = 15, 63                                  # Fig. 4 caption
R_PUB = 500.0                                            # Fig. 4 caption, read as metres
LCS_PUB = R_PUB           # assumption (4): l_cs in [R, 2R]; R taken — assumed
P_PUB, LAM_E_PUB, LAM_R_PUB = 200, 1.0, 10.0             # Fig. 4 caption


def delay_published(beta_per_m: float, rate_mbps: float, step5: str = "printed"
                    ) -> dict[str, float]:
    """Fig. 4's theory curves: E[D_e], E[D_r] (eq. 16) by the iteration of §3.4.

    step5="printed": p0 = 1 − λ_class/(μ_e + μ_r), Step 5 as printed. step5="per_class":
    p0 = 1 − λ_class/μ_class, the M/G/1 empty-buffer probability of each class's own queue — a
    reading of a possible misprint, reported beside the printed one and not used to score.
    """
    tb = LH_TIME_PUB + 8 * (P_PUB + MAC_BYTES_PUB) / (rate_mbps * 1e6)     # eq. (4)
    t_prime = tb + DIFS_PUB + SLOT_PUB + PROP_PUB                           # eq. (3)
    frame_slots = math.ceil(tb / SLOT_PUB)                                  # SC(z), p. 6
    busy_slots = math.ceil(t_prime / SLOT_PUB)                              # eq. (9)
    bo_e, bo_r = Backoff(0, W0_PUB - 1), Backoff(W0_PUB, WM_PUB - 1)        # Fig. 3
    n_cs = 2 * beta_per_m * LCS_PUB
    p0e = p0r = 0.0                                                         # Step 1
    for _ in range(500):
        tau = 2 * (1 - p0e) / (W0_PUB + 1) + 2 * (1 - p0r) / (W0_PUB + WM_PUB + 1)   # eq. (2)
        p_b = 1 - math.exp(-n_cs * tau)                                     # eq. (6)
        me, m2e = service_moments(bo_e, p_b, frame_slots, busy_slots)
        mr, m2r = service_moments(bo_r, p_b, frame_slots, busy_slots)
        mu_e, mu_r = 1 / (me * SLOT_PUB), 1 / (mr * SLOT_PUB)               # Step 4
        load = (LAM_E_PUB + LAM_R_PUB) / (mu_e + mu_r)
        if step5 == "per_class":
            ne, nr = max(0.0, 1 - LAM_E_PUB / mu_e), max(0.0, 1 - LAM_R_PUB / mu_r)
        elif load <= 1:                                                     # Step 5, as printed
            ne, nr = 1 - LAM_E_PUB / (mu_e + mu_r), 1 - LAM_R_PUB / (mu_e + mu_r)
        else:
            ne = nr = 0.0
        if abs(ne - p0e) < 1e-14 and abs(nr - p0r) < 1e-14:                 # Step 6
            break
        p0e, p0r = 0.5 * (p0e + ne), 0.5 * (p0r + nr)
    out = {}
    for name, lam, m, m2 in (("e", LAM_E_PUB, me, m2e), ("r", LAM_R_PUB, mr, m2r)):
        mu_sum = (1 / (m * SLOT_PUB)) if step5 == "per_class" else (mu_e + mu_r)
        rho = lam / mu_sum                                                  # eq. (15) denominator
        dq = lam * (m2 * SLOT_PUB**2) / (2 * (1 - rho))                     # eq. (15)
        out[name] = dq + m * SLOT_PUB + DIFS_PUB + SLOT_PUB + PROP_PUB      # eq. (16)
    return out


# Read off Fig. 4 (p. 10), theory curves, at 300 dpi, before any value was computed
# (2026-11-30). (class, rate Mb/s, β veh/m) -> delay in ms. Read-off precision ±0.01 ms.
FIG4_READOFF: dict[tuple[str, float, float], float] = {
    ("e", 24, 0.02): 0.31, ("e", 24, 0.1): 0.345, ("e", 24, 0.2): 0.418,
    ("r", 24, 0.02): 0.83, ("r", 24, 0.1): 1.04, ("r", 24, 0.2): 1.44,
    ("e", 54, 0.02): 0.26, ("e", 54, 0.1): 0.285, ("e", 54, 0.2): 0.32,
    ("r", 54, 0.02): 0.79, ("r", 54, 0.1): 0.91, ("r", 54, 0.2): 1.11,
}
TOL_REL = 0.02            # the brief's 2 % (coarser than the read-off precision)


def reproduce(step5: str = "printed") -> list[dict[str, float]]:
    rows = []
    for (cls, rate, beta), printed in FIG4_READOFF.items():
        ours = 1e3 * delay_published(beta, rate, step5)[cls]
        rows.append({"class": cls, "rate_mbps": rate, "beta": beta, "printed_ms": printed,
                     "ours_ms": round(ours, 4), "rel_err_pct": 100 * (ours - printed) / printed})
    return rows


# --- adapted to our scenario ---------------------------------------------------------------------
ADAPTATIONS = (
    Adaptation("classes", "emergency (W0) + routine (W0..Wm−1)", "one class, K ~ U[0, W − 1]",
               "our stations send one kind of frame with a constant window W"),
    Adaptation("stations sensed", "Poisson count, mean N_cs = 2βl_cs: 1 − e^(−N_cs τ)",
               "exactly N − 1 others: 1 − (1 − τ)^(N−1)",
               "a fixed N in one collision domain; the binomial is the same event, fixed count"),
    Adaptation("hidden terminals", "N_ph = 2βR, T_vuln", "none",
               "every station senses every other"),
    Adaptation("bit errors, link breaking", "p_e from p_ber, p_lb from mobility", "0, 0",
               "ns-3 cells at one point, static, error-free below the detection floor"),
    Adaptation("T_b, T'", "(L_H + E[P])/R_d; T_b + DIFS + σ + δ", "our airtime T_f; T_f + DIFS + σ",
               "our PHY and frames; propagation delay 0 (all nodes at one point)"),
    Adaptation("arrivals", "Poisson", "Poisson at f (unchanged)",
               "kept as published; our senders are periodic, and that gap is part of the result"),
)


def solve_one_class(n: float, f: float, tf_s: float, slot_s: float, difs_s: float, w: int
                    ) -> tuple[float, float]:
    """(τ, loss) for one class at N stations; loss = 1 − (1 − τ)^(N−1) (eq. 8, N_ph = 0)."""
    frame_slots = math.ceil(tf_s / slot_s - 1e-9)
    busy_slots = math.ceil((tf_s + difs_s + slot_s) / slot_s - 1e-9)
    bo = Backoff(0, w - 1)
    p0 = 0.0
    for _ in range(2000):
        tau = 2 * (1 - p0) / (w + 1)                                   # eq. (2)
        p_b = 1 - (1 - tau) ** (n - 1)                                 # eq. (6), adapted
        m, _ = service_moments(bo, p_b, frame_slots, busy_slots)
        load = f * m * slot_s                                          # λ/μ, Step 5
        new = 1 - load if load <= 1 else 0.0
        if abs(new - p0) < 1e-14:
            break
        p0 = 0.5 * (p0 + new)
    tau = 2 * (1 - p0) / (w + 1)
    return tau, 1 - (1 - tau) ** (n - 1)


def loss(n: float, f: float, tf_s: float, slot_s: float, difs_s: float, w: int) -> float:
    return solve_one_class(n, f, tf_s, slot_s, difs_s, w)[1]

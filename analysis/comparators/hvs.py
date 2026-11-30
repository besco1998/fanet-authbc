"""HVS: Hassan, Vu & Sakurai 2011, unsaturated 802.11 broadcast for DSRC safety messages.

Source: M. I. Hassan, H. L. Vu and T. Sakurai, "Performance Analysis of the IEEE 802.11 MAC
Protocol for DSRC Safety Applications," IEEE Trans. Veh. Technol. 60(8):3882–3896, Oct. 2011,
doi:10.1109/TVT.2011.2162755.

Each station is an M/G/1 queue fed by Poisson arrivals at rate λ (assumption A.3, p. 3885). A
frame that finds an empty buffer and an idle channel is sent at once; otherwise it backs off over
U ~ U[0, W − 1] slots, each slot interrupted at most once by a whole transmission T (T = airtime +
DIFS). Unknowns ρ, p_b, p_dc and E[S] are found by fixed-point iteration (p. 3888, after eq. 30).
The direct-collision model, eqs. (3)–(6) and (12)–(30), is implemented; the hidden-terminal terms
(7)–(10) are zero in one collision domain (N_ph = 0).
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from comparators.common import Adaptation


@dataclass(frozen=True)
class HvsPoint:
    rho: float      # queue utilisation, eq. (3)
    p_b: float      # P(channel sensed busy at an arrival), eq. (6)
    p_dc: float     # direct-collision probability = loss, eq. (4)
    e_s: float      # mean service time E[S] (s), eq. (15)
    e_a: float      # mean access delay E[A] (s), eq. (18)


def solve(n_tr: float, lam: float, t_s: float, slot_s: float, w: int,
          n_iter: int = 2000, tol: float = 1e-13) -> HvsPoint:
    """Fixed point of eqs. (3), (4), (6), (15) with N_ph = 0.

    n_tr: stations in range including the tagged one, eq. (1); lam: packets/s per station;
    t_s: complete transmission time T = t_data + DIFS (p. 3886); slot_s: σ; w: W (Table II).
    Raises ValueError when the fixed point leaves the stable region (p_b ≥ 1 or ρ ≥ 1).
    """
    w_bar = (w - 1) / 2.0                                   # eq. (27)
    tau = 1.0 / (w_bar + 1.0)                               # τ = 1/(W̄ + 1), p. 3886
    # E[T_Res], eq. (22): residual of an ongoing transmission seen by a Poisson arrival.
    e_tres = t_s / (1.0 - math.exp(-lam * t_s)) - 1.0 / lam
    rho, p_dc = 0.0, 0.0
    for _ in range(n_iter):
        p_b = (n_tr - 1.0) * lam * t_s * (1.0 - p_dc / 2.0)              # eq. (6)
        if p_b >= 1.0:
            raise ValueError("HVS: channel busy probability reached 1")
        busy_slot = 1.0 - (1.0 - rho * tau) ** (n_tr - 1.0)
        e_y = busy_slot * t_s                                             # eq. (29)
        e_b = (slot_s + e_y) * w_bar                                      # eq. (25)
        e_a = (1.0 - rho) * p_b * (e_b + e_tres) + rho * e_b              # eq. (18)
        e_s = e_a + t_s                                                   # eqs. (15), (17)
        rho_new = lam * e_s                                               # eq. (3)
        if rho_new >= 1.0:
            raise ValueError("HVS: queue utilisation reached 1")
        p_dc_new = (1.0 - (1.0 - rho_new) * (1.0 - p_b)) * \
            (1.0 - (1.0 - rho_new * tau) ** (n_tr - 1.0))                 # eq. (4)
        done = abs(rho_new - rho) < tol and abs(p_dc_new - p_dc) < tol
        rho, p_dc = 0.5 * (rho + rho_new), 0.5 * (p_dc + p_dc_new)
        if done:
            break
    return HvsPoint(rho=rho, p_b=p_b, p_dc=p_dc, e_s=e_s, e_a=e_a)


# --- as published: Table II (p. 3889) and Fig. 5 -------------------------------------------------
SLOT_PUB = 16e-6          # Table II
SIFS_PUB = 32e-6          # Table II
DIFS_PUB = SIFS_PUB + 2 * SLOT_PUB   # not in Table II; DIFS = SIFS + 2σ (IEEE 802.11) — assumed
PREAMBLE_PUB = 32e-6      # Table II, PHY preamble
PLCP_PUB = 8e-6           # Table II, PLCP header
SYMBOL_PUB = 8e-6         # 10 MHz OFDM symbol (802.11p) — assumed
MAC_BYTES_PUB = 28        # 802.11 data header 24 B + FCS 4 B — assumed, not in the paper
W_PUB, R_KM_PUB = 16, 0.5


def t_data_published(payload_bytes: int, rate_mbps: float) -> float:
    """Frame airtime for Table II's PHY: preamble + PLCP header + whole OFDM symbols carrying the
    16-bit SERVICE field, the MAC frame and the 6 tail bits (IEEE 802.11 OFDM framing)."""
    bits = 16 + 8 * (payload_bytes + MAC_BYTES_PUB) + 6
    per_symbol = rate_mbps * 1e6 * SYMBOL_PUB
    return PREAMBLE_PUB + PLCP_PUB + math.ceil(bits / per_symbol) * SYMBOL_PUB


def pdr_published(beta_per_km: float, rate_mbps: float, lam: float, payload_bytes: int) -> float:
    """Fig. 5's analysis curve: PDR = 1 − p_dc, eq. (5), N_tr = 1 + 2βR, eq. (1)."""
    t_s = t_data_published(payload_bytes, rate_mbps) + DIFS_PUB
    n_tr = 1.0 + 2.0 * beta_per_km * R_KM_PUB
    return 1.0 - solve(n_tr, lam, t_s, SLOT_PUB, W_PUB).p_dc


# Read off Fig. 5 (p. 3889), analysis curves, at 300 dpi, before any value was computed
# (2026-11-30). (rate Mb/s, λ /s, P bytes, β veh/km) -> PDR. Read-off precision ±0.001.
FIG5_READOFF: dict[tuple[float, float, int, float], float] = {
    (24, 10, 400, 200): 0.951, (24, 10, 400, 160): 0.972, (24, 10, 400, 120): 0.986,
    (24, 10, 400, 100): 0.991, (24, 10, 200, 200): 0.977, (24, 10, 200, 160): 0.9865,
    (24, 10, 200, 120): 0.9925, (12, 2, 200, 200): 0.999,
}
READOFF_ABS = 0.002       # twice the read-off precision, on PDR


def reproduce() -> list[dict[str, float]]:
    rows = []
    for (rate, lam, size, beta), printed in FIG5_READOFF.items():
        ours = pdr_published(beta, rate, lam, size)
        rows.append({"rate_mbps": rate, "lam": lam, "bytes": size, "beta": beta,
                     "printed": printed, "ours": round(ours, 5),
                     "abs_err": ours - printed,
                     "loss_rel_err_pct": 100 * ((1 - ours) - (1 - printed)) / (1 - printed)})
    return rows


# --- adapted to our scenario ---------------------------------------------------------------------
ADAPTATIONS = (
    Adaptation("stations in range", "N_tr = 1 + 2βR (Poisson highway)", "N (all at one point)",
               "our scenario is one collision domain of N stations"),
    Adaptation("hidden terminals", "N_ph = 2βR, eqs. (7)–(10)", "N_ph = 0",
               "every station senses every other; no hidden station exists"),
    Adaptation("T", "t_data + DIFS at 802.11p 10 MHz", "our airtime T_f + our DIFS",
               "our PHY (802.11a 6 Mb/s or 802.11b 1 Mb/s) and our frames"),
    Adaptation("σ, W", "16 µs, 16", "our slot and window (9 µs/16 or 20 µs/32)",
               "our PHY constants"),
    Adaptation("arrivals", "Poisson at λ", "Poisson at f (unchanged)",
               "kept as published; our senders are periodic, and that gap is part of the result"),
)


def loss(n: float, f: float, tf_s: float, slot_s: float, difs_s: float, w: int) -> float:
    """Loss at N stations sending f frames/s of airtime tf_s; 1.0 past the stable region."""
    try:
        return solve(n, f, tf_s + difs_s, slot_s, w).p_dc
    except ValueError:
        return 1.0

"""SEP: Sepulcre, Gonzalez-Martin, Gozalvez, Molina-Masegosa & Coll-Perales 2022, analytical models
of IEEE 802.11p V2V performance (PDR as one minus four error types: SEN, RXB, PRO, COL).

Source: M. Sepulcre et al., "Analytical Models of the Performance of IEEE 802.11p Vehicle to
Vehicle Communications," IEEE Trans. Veh. Technol. 71(1):713–724, 2022,
doi:10.1109/TVT.2021.3124708; the copy read is the accepted version, arXiv:2104.07923v2.

In one collision domain with equal received power, only the concurrent-transmission terms remain:
the sensing ratio PSR = 1 (eq. 13), so the hidden-terminal terms (18), (28) vanish and
R_PSR = 1 (eq. 20). Vehicles v_t and v_i transmit concurrently with probability
p_SIM,CT = λ·τ·PSR/Ω (eq. 22), τ = aSlotTime, Ω = 1 − CBR·R_PSR (eq. 19), CBR from the
regression (35) on CBR_u (eq. 34). A concurrent transmission loses the frame at the receiver
either as RXB (eq. 21) or COL (eq. 32); with equal power we take it as lost (our A2, and ns-3's
4 dB capture threshold, F135). Errors combine over interferers as 1 − Π(1 − ·) (eqs. 14, 26).

**Not reproduced (2026-11-30).** The CBR column of Tables IV–V (10 distinct rows), computed from
eqs. (13), (34), (35) with the propagation inputs fixed below before comparing, comes out at
0.5–0.6 of the printed values (|Δ| up to 0.24 against a tolerance of 0.01). The paper does not
state the sensing threshold, shadowing deviation, antenna heights or MAC overhead. By the brief's
rule SEP is reported, not scored.

**The authors' implementation (Mohamed, 2026-11-30: use it if it reproduces their own table).**
github.com/msepulcre/IEEE802.11p-model, files model80211p.m (SHA-256 e64bdfe1…), get_PL_SH.m
(c2dab31e…), fetched 2026-11-30 and not redistributed. Its inputs: P_SEN = −85 dBm, shadowing
3 dB, antennas 1.5 m with environment height 0.5 m, f_c = 5.89 GHz, a free-space floor on the
path loss, H = 30 B of headers and T = 40 µs + (B + H)·8/R_d; CBR_u = β·λ·T·Σ_d PSR(d) over
d = −1500…1500 m in 1 m steps. `cbr_authors_code` transcribes those lines. It does NOT
reproduce the printed CBR column within 2 % (−0.1 … +23.9 %; 2 of 10 rows round to the printed
value), so by Mohamed's rule SEP stays "not reproduced" and its inputs are not taken.
"""
from __future__ import annotations

import math

from comparators.common import Adaptation

P1, P2, P3 = -0.2481, 0.913, 0.003844          # eq. (35), p. 8


def cbr_from_upper(cbr_u: float) -> float:
    """Eq. (35): measured CBR against its collision-free upper bound CBR_u."""
    return P1 * cbr_u**2 + P2 * cbr_u + P3


# --- as published: Tables IV and V, column CBR -------------------------------------------------
# The paper does not state the sensing threshold, the shadowing deviation or the Winner+ B1
# antenna heights, nor the MAC overhead in B. Fixed here BEFORE any value was compared
# (2026-11-30), from the sources the paper cites for its scenario ([34] METIS D1.2 / 3GPP
# TR 36.885 highway V2V) and from IEEE 802.11:
FC_GHZ = 5.9               # ITS band
H_EFF_M = 0.5              # Winner+ B1 V2V: antennas 1.5 m, effective height h' = h − 1 m — assumed
SHADOW_DB = 3.0            # TR 36.885 V2V LOS shadowing σ — assumed
P_SEN_DBM = -85.0          # IEEE 802.11 CCA sensitivity, 10 MHz channel — assumed
SYMBOL_S, PLCP_S = 8e-6, 40e-6      # 802.11p 10 MHz OFDM symbol; preamble + SIGNAL
N_SIDE = 4000              # vehicles summed on each side in eq. (34)


def pathloss_winner_b1_los(d_m: float) -> float:
    """Winner+ B1 LOS path loss in dB (METIS D1.2 / WINNER+ D5.3), d ≥ 3 m."""
    d = max(d_m, 3.0)
    d_bp = 4 * H_EFF_M * H_EFF_M * FC_GHZ * 1e9 / 3e8
    if d <= d_bp:
        return 22.7 * math.log10(d) + 41.0 + 20 * math.log10(FC_GHZ / 5)
    return (40 * math.log10(d) + 9.45 - 17.3 * math.log10(H_EFF_M)
            - 17.3 * math.log10(H_EFF_M) + 2.7 * math.log10(FC_GHZ / 5))


def psr(d_m: float, pt_dbm: float) -> float:
    """Eq. (13): P(received power above the sensing threshold), log-normal shadowing."""
    x = (pt_dbm - pathloss_winner_b1_los(d_m) - P_SEN_DBM) / (SHADOW_DB * math.sqrt(2))
    return 0.5 * (1 + math.erf(x))


def duration_published(bytes_: int, rate_mbps: float) -> float:
    """Packet duration T: 802.11p 10 MHz framing, B taken as the whole MAC frame — assumed."""
    bits = 16 + 8 * bytes_ + 6
    return PLCP_S + math.ceil(bits / (rate_mbps * 1e6 * SYMBOL_S)) * SYMBOL_S


def cbr_published(beta_per_km: float, lam: float, rate_mbps: float, pt_dbm: float,
                  bytes_: int = 190) -> float:
    """Tables IV–V's CBR column: eq. (35) of eq. (34), vehicles every 1/β on both sides."""
    t = duration_published(bytes_, rate_mbps)
    spacing = 1000.0 / beta_per_km
    s = sum(psr(j * spacing, pt_dbm) for j in range(1, N_SIDE + 1))
    return cbr_from_upper(lam * t * 2 * s)


# (β veh/km, λ Hz, DR Mb/s, Pt dBm) -> printed CBR, Tables IV and V (p. 9).
TABLE_CBR: dict[tuple[float, float, float, float], float] = {
    (60, 10, 6, 23): 0.10, (60, 10, 18, 23): 0.04, (60, 10, 27, 23): 0.03,
    (120, 25, 6, 23): 0.44, (120, 25, 18, 23): 0.21, (120, 25, 27, 23): 0.16,
    (60, 10, 6, 15): 0.06, (60, 10, 6, 30): 0.15,
    (120, 25, 6, 15): 0.29, (120, 25, 6, 30): 0.59,
}
TOL_ABS = 0.01             # one unit of the printed last digit


def reproduce() -> list[dict[str, float]]:
    rows = []
    for (beta, lam, dr, pt), printed in TABLE_CBR.items():
        ours = cbr_published(beta, lam, dr, pt)
        rows.append({"beta": beta, "lam": lam, "dr": dr, "pt": pt, "printed": printed,
                     "ours": round(ours, 4), "abs_err": ours - printed})
    return rows


def _pl_sh_authors(d_m: float) -> float:
    """get_PL_SH.m: Winner+ B1 with the authors' constants and a free-space floor (dB)."""
    fc, h, env = 5.89e9, 1.5, 0.5
    d = max(abs(d_m), 3.0)
    d_bp = 4 * (h - env) * (h - env) * fc / 3e8
    if d < d_bp:
        pl = 22.7 * math.log10(d) + 27 + 20 * math.log10(fc / 1e9)
    else:
        pl = (40 * math.log10(d) + 7.56 - 2 * 17.3 * math.log10(h - env)
              + 2.7 * math.log10(fc / 1e9))
    return max(pl, 20 * math.log10(d) + 46.4 + 20 * math.log10(fc * 1e-9 / 5))


def cbr_authors_code(beta_per_km: float, lam: float, rate_mbps: float, pt_dbm: float,
                     bytes_: int = 190) -> float:
    """model80211p.m, the lines for eqs. (13), (34), (35), transcribed."""
    ttr = 40e-6 + (bytes_ + 30) * 8 / (rate_mbps * 1e6)
    s = sum(0.5 * (1 + math.erf((pt_dbm - _pl_sh_authors(d) + 85) / (3 * math.sqrt(2))))
            for d in range(-1500, 1501))
    return cbr_from_upper(beta_per_km / 1000 * lam * ttr * s)


TOL_REL_AUTHORS = 0.02     # Mohamed, 2026-11-30


def reproduce_authors_code() -> list[dict[str, float]]:
    rows = []
    for (beta, lam, dr, pt), printed in TABLE_CBR.items():
        ours = cbr_authors_code(beta, lam, dr, pt)
        rows.append({"beta": beta, "lam": lam, "dr": dr, "pt": pt, "printed": printed,
                     "ours": round(ours, 4), "rel_err_pct": 100 * (ours - printed) / printed})
    return rows


# --- adapted to our scenario ---------------------------------------------------------------------
ADAPTATIONS = (
    Adaptation("propagation", "Winner+ B1 + log-normal shadowing, PSR(d)", "PSR = 1, R_PSR = 1",
               "all stations at one point with equal power: every one senses every other"),
    Adaptation("hidden-terminal terms", "eqs. (18), (28)", "0", "PSR = 1 makes 1 − PSR = 0"),
    Adaptation("concurrent transmission at the receiver",
               "lost only if the interferer is nearer (RXB) or its SINR suffices (COL)",
               "always lost", "equal power: no capture (our A2; ns-3 needs 4 dB, F135)"),
    Adaptation("PRO, SEN errors", "FER(SNR), sensing", "0",
               "ns-3 cells are error-free above the detection floor"),
    Adaptation("CBR_u", "λT Σ PSR(j/β)", "(N − 1)·f·T_f",
               "N − 1 others, each sensed; T_f our airtime"),
    Adaptation("τ", "aSlotTime = 13 µs (802.11p)", "our slot (9 µs or 20 µs)", "our PHY constants"),
    Adaptation("CBR regression (35)", "fitted by the authors to their Veins runs",
               "used as published",
               "the paper recommends it for high load; not refitted (nothing is tuned)"),
    Adaptation("domain of (35)", "fitted on CBR_u up to about 1 (Fig. 3)",
               "loss = 1 past the parabola's vertex CBR_u = −p2/(2p1) = 1.84",
               "beyond it (35) falls with load; the crossings found all lie well below it"),
)

CBR_U_MAX = -P2 / (2 * P1)     # vertex of (35)


def loss(n: float, f: float, tf_s: float, slot_s: float, difs_s: float, w: int) -> float:
    """1 − (1 − p_SIM,CT)^(N−1), p_SIM,CT = f·σ/(1 − CBR) (eqs. 19, 22, 26 adapted)."""
    del difs_s, w    # the model has no DIFS or window term
    cbr_u = (n - 1) * f * tf_s
    if cbr_u > CBR_U_MAX:
        return 1.0
    cbr = cbr_from_upper(cbr_u)
    if cbr >= 1:
        return 1.0
    p_ct = min(1.0, f * slot_s / (1 - cbr))
    return 1 - (1 - p_ct) ** (n - 1)

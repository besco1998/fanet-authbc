"""Ma & Chen 2008: saturated IEEE 802.11 broadcast, with the consecutive freeze process (CFP).

Source: X. Ma and X. Chen, "Performance Analysis of IEEE 802.11 Broadcast Scheme in Ad Hoc
Wireless LANs," IEEE Trans. Veh. Technol. 57(6):3757–3768, Nov. 2008, doi:10.1109/TVT.2008.918731.

The solver is `authbc.models.broadcast_dcf` (validated against ns-3, docs/02 §6a); this module
adds the delivery ratio, eqs. (17)–(18), and the reproduction of Table IV.

**Two apparent misprints found while reproducing Table IV (2026-11-30).** No erratum was found
(web search, 2026-11-30; IEEE Xplore could not be reached from the cloud container), so they are
recorded as apparent, not as confirmed errata:

* the closed form printed as the last line of eq. (19) does not equal the series above it; the
  table's Model I column is the series (eqs. (17)–(18)) to 4 decimals, the closed form is 0.7720
  where the table prints 0.7793 (W0 = 32, n = 5);
* the two rows labelled "W0 = 64" are W0 = 128 (the text and Fig. 7 use 32 and 128; at 64 the
  model gives 0.8826 and 0.2230, at 128 it gives the printed 0.9394 and 0.4664).

**Why it is not scored against our capacities.** The model is saturated: every station always
holds a frame, so its loss depends on n and W0 only, not on the frame rate f or the airtime.
A loss-target capacity in frames per second cannot be read from it. MCR (Ma, Chen & Refai 2009,
`mcr.py`) is the same authors' non-saturated extension and is the comparator scored.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "src"))

from authbc.models import broadcast_dcf  # noqa: E402

_CFP_STAGES = 12

# Table IV, "PDR, Model I" (p. 3765), keyed by (W0 as the model needs it, n). The rows printed
# with W0 = 64 are, apparently, W0 = 128 (see the module docstring).
TABLE_IV_MODEL_I: dict[tuple[int, int], float] = {
    (32, 5): 0.7793, (32, 10): 0.5727, (32, 20): 0.3144, (32, 30): 0.1786,
    (32, 40): 0.1071, (32, 50): 0.0694, (128, 5): 0.9394, (128, 50): 0.4664,
}


def pdr(n: int, w0: int) -> float:
    """Saturation delivery ratio, eqs. (17)–(18): successes over transmissions per virtual slot.

    Source: Ma & Chen 2008, eqs. (17), (18), p. 3762; τs = 2/W0 eq. (5), τf(i) = τs/W0^i eq. (6).
    """
    r = broadcast_dcf.solve(n, 1.0, 1.0, w0=w0)  # PDR needs no payload or slot time
    tau_s = 2.0 / w0
    attempts = n * tau_s + sum(n * tau_s / w0**i for i in range(1, _CFP_STAGES + 1))
    return (r.p_ss + r.e_nsf) / attempts


def pdr_closed_form_as_printed(n: int, w0: int) -> float:
    """The last line of eq. (19) as printed (kept to show the apparent misprint, not used)."""
    return (w0 - 1) * (w0 - 2) ** (n - 1) / w0**n + (w0 - 2 * n + 3) / (w0 * (w0 + 1))


def reproduce() -> list[dict[str, float]]:
    """Table IV, Model I, every row: printed value, ours, relative error."""
    rows = []
    for (w0, n), printed in TABLE_IV_MODEL_I.items():
        ours = pdr(n, w0)
        rows.append({"w0": w0, "n": n, "printed": printed, "ours": round(ours, 6),
                     "rel_err_pct": 100 * (ours - printed) / printed})
    return rows

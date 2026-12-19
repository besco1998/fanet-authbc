#!/usr/bin/env python3
"""Two checks of the capacity model that need an event simulation (paper Eq. (7) and the four-board
emulation of the hardware section). Each writes one results file; `paper_numbers.py` reads them.

* **met** → results/raw/model_check_met.csv. Eq. (7) scales K, the mean number of other frames a
  deferred frame shares its contention with. The simulation counts that number directly, over the
  whole wait, at 45 operating points whose ns-3 capacities are stored. Beside it: Eq. (7) and the
  approximation of Norros et al. (1991), Eq. (3.4), without the paper's simplification, and the
  same count with frozen phases, the source of a strict timer.
* **emulation** → results/raw/model_check_emulation.csv. The capacities of N separate stations and
  of four equal boards, each carrying (N - 1)/3 nodes, at 802.11b for three detection times.

The simulation is `analysis/access_rule_sim.c`, the standard's access rule event by event, the rule
of `authbc.sim.dcf_unsaturated`. Every stream has a fixed seed, so a rerun gives the same files.

`sweep_line` and `capture_slope` read nothing and simulate nothing: they are the line through the
four-radio sweep below the crossing, and the slope that capture alone would give it.

    python analysis/model_checks.py met|emulation      (needs a C compiler)
"""
from __future__ import annotations

import csv
import io
import math
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import ut1  # noqa: E402

from authbc.bench import provenance  # noqa: E402
from authbc.models import periodic_capacity as pc  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402

RAW = REPO / "results" / "raw"
MET, EMULATION = RAW / "model_check_met.csv", RAW / "model_check_emulation.csv"
STREAMS = 5
MET_RUNS, FROZEN_RUNS = 160, 400          # frozen phases vary far more from run to run
FIELDS = ("loss", "se", "both", "one", "neither", "deferred", "met", "loss_first", "n_first")
DELTAS_US = (4, 10, 15)                  # ns-3's detection time, and two a DSSS radio may need
GRIDS = {"per-record": (7, 8, 9, 10, 11, 12, 13), "AUTHBC": (24, 27, 30, 33, 36, 39)}
BOARDS = 4


def simulate(exe: Path, n: int, f: float, tf_s: float, acc: uc.Access, runs: int, seconds: float,
             load: float = 1.0, source: int = ut1.REDRAWN) -> dict[str, float]:
    """Means over STREAMS streams; every station sends f*load frames/s, its instant by default
    redrawn in each period as ns-3's designated source does."""
    def stream(j: int) -> list[float]:
        args = (n, f, tf_s, acc.slot_s, acc.difs_s, acc.w, acc.delta_s, source,
                1000 * j + 1, runs // STREAMS, seconds, load, load)
        out = subprocess.run([str(exe), *map(str, args)], capture_output=True, text=True,
                             check=True)
        return [float(x) for x in out.stdout.split()]

    with ThreadPoolExecutor(STREAMS) as pool:
        got = list(pool.map(stream, range(STREAMS)))
    return dict(zip(FIELDS, (sum(x) / STREAMS for x in zip(*got, strict=True)), strict=True))


# ------------------------------------------------------------------------- the frames met
def bridge_ratio(n: float, rho: float) -> float:
    """Norros et al. (1991), Eq. (3.4), integrated and divided by the many-sender backlog
    rho/(2(1 - rho)): R of Eq. (7) with (1 - rho)/rho where the paper writes 1 - rho."""
    if rho >= 1:
        return 1.0
    d = (1 - rho) / rho
    c = d * math.sqrt(n / 2)
    tail = (math.exp(c * c) * math.erfc(c) if c < 25
            else (1 - 1 / (2 * c * c)) / (c * math.sqrt(math.pi)))
    return 2 * d * math.sqrt(math.pi * n / 8) * tail


def mean_wait(n: int, rho: float) -> float:
    """The mean wait of n periodic senders with random phases at load rho, in frame times: the
    exact distribution (Roberts and Virtamo 1991) integrated, (1/2) sum_k (n-1)...(n-k)(rho/n)^k."""
    term, total = 1.0, 0.0
    for k in range(1, n):
        term *= (n - k) * rho / n
        total += term
    return total / 2


def points() -> list[tuple[str, float, float, uc.Access, float]]:
    """(cell, frames/s, frame time, access, stored ns-3 capacity) at the 45 points."""
    out: list[tuple[str, float, float, uc.Access, float]] = []
    for r in ut1.read(RAW / "ucmp_scored.csv"):
        if r["group"] == "ug25" or r["cell"] in ("C", "D", "B", "E", "SM"):
            acc = uc.A80211A if r["standard"] == "80211a" else uc.A80211B
            out.append((r["cell"], float(r["fps"]), float(r["tf_us"]) * 1e-6, acc,
                        float(r["ns3"])))
    for name in ("ud2_scored.csv", "ug25h_scored.csv"):
        for r in ut1.read(RAW / name):
            c = r["cell"]                                   # e.g. QB200F10W8, LB173F30
            fps, w = (c[c.index("F") + 1:].split("W") + ["32"])[:2]
            tf = uc.airtime_s(phy.DSSS_1M, int(c[2:5]))
            out.append((f"{c} {r['eps']}", float(fps), tf,
                        uc.Access(uc.A80211B.slot_s, uc.A80211B.difs_s, int(w)),
                        float(r["ns3_crossing"])))
    stored = {r["cell"]: float(r["ns3"]) for r in ut1.read(RAW / "w1b.csv")
              if r["what"] == "crossing"}
    out += [(d.stored, d.fps, d.tf_s, uc.A80211B, stored[d.stored]) for d in ut1.DESIGNS]
    return out


def co_waiting(n: int, f: float, tf_s: float, acc: uc.Access, p: float, ratio) -> float:
    """K of the paper's Eq. (6) at the loss p, scaled by `ratio(n - 1, a + gamma)`."""
    nu = (n - 1) * f
    a = nu * (tf_s - acc.delta_s) * (1 - p / 2)
    gam, eta = nu * acc.difs_s, nu * acc.slot_s * (acc.w - 1) / 2
    return ratio(n - 1, a + gam) * a * (1 + gam + 2 * eta) / (1 - gam - a)


def met(exe: Path) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    for cell, f, tf, acc, ns3 in points():
        n = round(ns3)
        seconds = max(6.0, 20000 / (n * f) + 1)
        got = simulate(exe, n, f, tf, acc, MET_RUNS, seconds)
        frozen = simulate(exe, n, f, tf, acc, FROZEN_RUNS, seconds, source=ut1.SOURCES["FZ"][0])
        rows.append({"cell": cell, "n_nodes": n, "fps": f, "tf_us": 1e6 * tf, "w": acc.w,
                     "loss": got["loss"], "counted": got["met"],
                     "eq7": co_waiting(n, f, tf, acc, got["loss"], pc.r_bb),
                     "bridge": co_waiting(n, f, tf, acc, got["loss"], bridge_ratio),
                     "loss_frozen": frozen["loss"], "counted_frozen": frozen["met"]})
    return rows


# ------------------------------------------------------------------------- the four boards
def crossing(losses: dict[int, float]) -> float:
    x = ut1.interpolated_crossing({n: 1 - v for n, v in losses.items()}, ut1.LEVEL)
    if x is None:
        raise ValueError(f"the grid does not bracket the crossing: {losses}")
    return x


def emulation(exe: Path) -> list[dict[str, object]]:
    """Offered occupancy counts airtime and inter-frame space, as everywhere in the paper."""
    rows: list[dict[str, object]] = []
    for delta in DELTAS_US:
        acc = uc.Access(uc.A80211B.slot_s, uc.A80211B.difs_s, uc.A80211B.w, delta * 1e-6)
        for system in ("stations", "boards"):
            row: dict[str, object] = {"system": system, "delta_us": delta}
            for d in ut1.DESIGNS:
                losses = {}
                for n in GRIDS[d.name]:
                    if system == "stations":
                        got = simulate(exe, n, d.fps, d.tf_s, acc, 320, 20.0)
                    else:
                        got = simulate(exe, BOARDS, d.fps, d.tf_s, acc, 600, 20.0,
                                       (n - 1) / (BOARDS - 1))
                    losses[n] = got["loss"]
                x = crossing(losses)
                senders = x if system == "stations" else BOARDS * (x - 1) / (BOARDS - 1)
                key = "per_record" if d.name == "per-record" else "authbc"
                row |= {key: x, f"{key}_occupancy": senders * d.fps * (d.tf_s + acc.difs_s)}
            rows.append(row | {"ratio": row["authbc"] / row["per_record"]})  # type: ignore[operator]
    return rows


# ------------------------------------------------------- the sweep below the crossing (stored data)
def sweep_line(points: list[tuple[float, float, float]]) -> tuple[float, float, float, float]:
    """(slope, offset, and their standard errors) of measured = slope * model + offset over
    (model, measured, standard error) points.

    The weights follow one scale, the error growing as the root of the loss: each point's own
    error comes from four windows and is itself too noisy to weight by."""
    model, loss, err = (np.array(x) for x in zip(*points, strict=True))
    sigma = float(np.median(err / np.sqrt(loss))) * np.sqrt(loss)
    design = np.vstack([model, np.ones_like(model)]).T / sigma[:, None]
    cov = np.linalg.inv(design.T @ design)
    slope, offset = cov @ design.T @ (loss / sigma)
    return float(slope), float(offset), math.sqrt(cov[0, 0]), math.sqrt(cov[1, 1])


def capture_slope(survives: float, boards: int = BOARDS) -> float:
    """Loss over collisions when a collided frame survives with probability `survives` at each
    receiver that is not itself one of the two senders. Of the frame's boards - 1 receivers one is
    the other sender, which hears neither. A receiver that always keeps exactly one of the two
    gives survives = 1/2."""
    receivers = boards - 1
    return 1 - survives * (receivers - 1) / receivers


def write(path: Path, rows: list[dict[str, object]]) -> None:
    buf = io.StringIO()
    cfg = {"streams": STREAMS, "met_runs": [MET_RUNS, FROZEN_RUNS], "deltas": DELTAS_US,
           "grids": GRIDS}
    for k, v in {**provenance.env_block(), "run": path.stem,
                 "config_hash": provenance.config_hash(cfg)}.items():
        buf.write(f"# {k}={v}\n")
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows({k: f"{v:.6g}" if isinstance(v, float) else v for k, v in r.items()}
                for r in rows)
    path.write_text(buf.getvalue())


def main() -> None:
    checks = {"met": (MET, met), "emulation": (EMULATION, emulation)}
    if len(sys.argv) != 2 or sys.argv[1] not in checks:
        raise SystemExit(__doc__)
    path, check = checks[sys.argv[1]]
    with tempfile.TemporaryDirectory() as td:
        rows = check(ut1.compile_sim(Path(td)))
    write(path, rows)
    for r in rows:
        print({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()})


if __name__ == "__main__":
    main()

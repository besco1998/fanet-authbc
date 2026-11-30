#!/usr/bin/env python3
"""U-MIX: the unified model on a mixed swarm (work package B of
`docs/prompts/MODEL_IMPROVEMENTS_PROMPT.md` §3; registration `predictions/UMIX.md`, tag
`prereg-UMIX`).

Two classes in one collision domain, every station hearing every other, equal power, no capture:
* **heavy** = configuration C, 146 B at 50 frames/s (one record per frame);
* **light** = configuration D, 173 B at 12.5 frames/s (a batch of 4).
Eight cells: 802.11a 6 Mb/s and 802.11b 1 Mb/s × 25 % or 75 % heavy × ε = 2 % or 5 %. At N
stations the heavy count is round(h·N) (the driver), the model takes h·N as a real number.

Scored: the total (frame-weighted) delivery crossing of 1 − ε, against the root of the mixed loss
(`authbc.models.mixed_capacity.n_root_mixed`), within ±5 %. Reported, not scored: the per-class
loss at the node counts run, the generalised (G9), and the Poisson root.

    python analysis/umix.py --predict   -> results/raw/umix_predictions.csv
    python analysis/umix.py --score     -> results/raw/umix_scored.csv (after the tag and runs)
"""
from __future__ import annotations

import csv
import io
import sys
from dataclasses import dataclass
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))

from authbc.models import mixed_capacity as mc  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402

RAW = REPO / "results" / "raw"
PRED = RAW / "umix_predictions.csv"
SCORED = RAW / "umix_scored.csv"
TOL_PCT = 5.0
HEAVY = (146, 50.0)
LIGHT = (173, 12.5)


@dataclass(frozen=True)
class MixCell:
    name: str
    standard: str
    share_heavy: float
    eps: float

    @property
    def acc(self) -> uc.Access:
        return uc.A80211B if self.standard == "80211b" else uc.A80211A

    @property
    def _phy(self) -> phy.OfdmPhy | phy.DsssPhy:
        return phy.DSSS_1M if self.standard == "80211b" else phy.OFDM_20MHZ_6M

    @property
    def heavy_tf(self) -> float:
        return uc.airtime_s(self._phy, HEAVY[0])

    @property
    def light_tf(self) -> float:
        return uc.airtime_s(self._phy, LIGHT[0])

    heavy_fps = HEAVY[1]
    light_fps = LIGHT[1]

    def classes(self) -> tuple[mc.StationClass, mc.StationClass]:
        return (mc.StationClass(self.share_heavy, HEAVY[1], self.heavy_tf),
                mc.StationClass(1 - self.share_heavy, LIGHT[1], self.light_tf))

    def root(self) -> float:
        return mc.n_root_mixed(self.classes(), self.eps, self.acc)

    def root_poisson(self) -> float:
        return mc.n_root_mixed(self.classes(), self.eps, self.acc, periodic=False)

    def law(self) -> float:
        return mc.n_law_mixed(self.classes(), self.eps, self.acc)


def cells() -> list[MixCell]:
    out = []
    for std, tag in (("80211a", "A"), ("80211b", "B")):
        for h in (0.25, 0.75):
            for eps in (0.02, 0.05):
                out.append(MixCell(f"MIX{tag}H{int(100 * h)}E{int(100 * eps)}", std, h, eps))
    return out


CELLS = {c.name: c for c in cells()}


def predict() -> list[dict[str, object]]:
    rows = []
    for c in cells():
        root = c.root()
        rows.append({"cell": c.name, "standard": c.standard, "share_heavy": c.share_heavy,
                     "eps": c.eps, "heavy_bytes": HEAVY[0], "heavy_fps": HEAVY[1],
                     "heavy_tf_us": round(c.heavy_tf * 1e6, 3), "light_bytes": LIGHT[0],
                     "light_fps": LIGHT[1], "light_tf_us": round(c.light_tf * 1e6, 3),
                     "root_mixed_g25": round(root, 4), "law_mixed_g9": round(c.law(), 4),
                     "root_mixed_poisson": round(c.root_poisson(), 4),
                     "loss_heavy_at_root": round(mc.class_losses(root, c.classes(), c.acc,
                                                                 c.eps)[0], 5),
                     "loss_light_at_root": round(mc.class_losses(root, c.classes(), c.acc,
                                                                 c.eps)[1], 5)})
    return rows


def _rows(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))


def score() -> list[dict[str, object]]:
    out = []
    for p in _rows(PRED):
        summ = _rows(RAW / f"umix_{p['cell'].lower()}.csv")
        level = f"CROSSING@{1 - float(p['eps']):g}"
        x = next(r for r in summ if r["n_nodes"] == level)
        ns3 = float(x["delivered_mean"])
        err = 100 * (float(p["root_mixed_g25"]) / ns3 - 1)
        out.append({**p, "ns3_crossing": ns3, "ci_lo": x["delivered_min"],
                    "ci_hi": x["delivered_max"], "root_err_pct": round(err, 3),
                    "held": int(abs(err) <= TOL_PCT),
                    "law_err_pct": round(100 * (float(p["law_mixed_g9"]) / ns3 - 1), 3),
                    "poisson_err_pct": round(100 * (float(p["root_mixed_poisson"]) / ns3 - 1),
                                             3)})
    return out


def _write(path: Path, rows: list[dict[str, object]]) -> None:
    from authbc.bench import provenance  # noqa: PLC0415
    buf = io.StringIO()
    for k, v in {**provenance.env_block(), "run": path.stem}.items():
        buf.write(f"# {k}={v}\n")
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.write_text(buf.getvalue(), encoding="utf-8")


def main() -> None:
    arg = sys.argv[1] if len(sys.argv) > 1 else "--predict"
    if arg == "--predict":
        rows = predict()
        _write(PRED, rows)
    elif arg == "--score":
        rows = score()
        _write(SCORED, rows)
    else:
        raise SystemExit(__doc__)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()

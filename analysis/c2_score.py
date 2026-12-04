#!/usr/bin/env python3
"""C2's session verdict as registered (predictions/C2.md, "The scoring rule"): the multinomial
log-likelihood summed over all eight histograms (two loads × two sender types × fresh and frozen),
the best reading chosen if it beats the next by a likelihood ratio of at least 100 and every Pi 4
histogram lies within its fit threshold. `c2_frames.main` prints each load's own verdict (reported,
not scored); this sums the loads, with `c2_predict`'s bins, floor and distances unchanged.

    python analysis/c2_score.py results/raw/c2_<session>.csv
"""
from __future__ import annotations

import csv
import math
import sys
from collections.abc import Mapping
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src"), str(REPO / "analysis")]

import c2_frames as cf  # noqa: E402
import c2_predict as cp  # noqa: E402

Obs = dict[float, dict[tuple[str, str], dict[int, int]]]


def read_observed(path: Path) -> Obs:
    out: Obs = {}
    with path.open() as fh:
        for r in csv.DictReader(line for line in fh if not line.startswith("#")):
            hist = out.setdefault(float(r["fps"]), {}).setdefault((r["type"], r["kind"]), {})
            hist[int(r["slot"])] = int(r["frames"])
    return out


def session_verdict(obs: Obs, pred: Mapping, thr: Mapping) -> dict[str, object]:
    """The registered decision over both loads, and each histogram's distance per reading."""
    ll = {rd: 0.0 for rd in cp.READINGS}
    fit = {rd: True for rd in cp.READINGS}
    rows: list[dict[str, object]] = []
    for f, hists in sorted(obs.items()):
        for key, counts in sorted(hists.items()):
            edges = cp.bins([pred[f][rd][key] for rd in cp.READINGS])
            n = cp.binned({k: float(v) for k, v in counts.items()}, edges)
            coarse = cp.binned(cp.normalise(counts), cp.COARSE)
            for rd in cp.READINGS:
                q = cp.floored(cp.binned(pred[f][rd][key], edges))
                ll[rd] += sum(c * math.log(x) for c, x in zip(n, q, strict=True))
                d = cp.tv(coarse, cp.binned(pred[f][rd][key], cp.COARSE))
                checked = key[0] in cp.FIT_TYPES
                if checked and d > thr[f][key]:
                    fit[rd] = False
                rows.append({"fps": f, "type": key[0], "kind": key[1],
                             "frames": sum(counts.values()), "reading": rd, "tv": round(d, 4),
                             "threshold": round(thr[f][key], 4), "fit_checked": checked})
    order = sorted(ll, key=lambda rd: -ll[rd])
    log_lr = ll[order[0]] - ll[order[1]]
    verdict = ("undecided" if log_lr < math.log(cp.LR_MIN)
               else "none fits" if not fit[order[0]] else "chosen")
    return {"verdict": verdict, "best": order[0], "second": order[1], "log_lr": log_lr,
            "fits": [rd for rd in order if fit[rd]], "loglik": ll, "rows": rows}


def main() -> None:
    obs = read_observed(Path(sys.argv[1]))
    pred, thr = cf.load_predictions()
    v = session_verdict(obs, pred, thr)
    for r in v["rows"]:  # type: ignore[attr-defined]
        print(r)
    print({k: v[k] for k in ("verdict", "best", "second", "log_lr", "fits", "loglik")})


if __name__ == "__main__":
    main()

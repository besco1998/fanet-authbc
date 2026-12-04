"""Fig. 5 of results.pdf: delivery against N at the design operating point.

Rows: IEEE 802.11a 6 Mb/s (model, HVS, ns-3) and IEEE 802.11b 1 Mb/s (model, HVS, ns-3, and
the three valid four-radio hardware sessions at their equivalent N). Columns: per-record signing
(146 B, 50 frames/s) and AUTHBC (173 B, 12.5 frames/s). No new runs; stored artifacts only.
Run from the repository root:  python docs/reports/2026-12-04_model_and_results/make_fig5.py
"""
import csv, math, statistics as st, sys
from pathlib import Path
REPO = Path.cwd()
sys.path[:0] = [str(REPO / "src"), str(REPO / "analysis")]
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from authbc.models import unified_capacity as uc, periodic_capacity as pc, phy
from comparators import hvs

OUT = Path(__file__).resolve().parent / "figs"
RAW = REPO / "results" / "raw"
plt.rcParams.update({
    "font.family": "serif", "font.serif": ["Times New Roman", "Times", "STIXGeneral", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 8, "axes.labelsize": 8, "legend.fontsize": 7,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.linewidth": 0.6, "lines.linewidth": 1.2,
    "xtick.direction": "in", "ytick.direction": "in", "xtick.top": True, "ytick.right": True,
    "legend.frameon": False, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
    "pdf.fonttype": 42, "ps.fonttype": 42,
    "pdf.compression": 9})
C_OURS, C_HVS, C_HW = "#1f4e9c", "#c0392b", "#1b7837"
V = 0.95


def rows(p):
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(l for l in fh if not l.startswith("#")))


def ns3(path, cell, jitter=None):
    by = {}
    for r in rows(path):
        if r["cell"] != cell or (jitter is not None and float(r["jitter_ms"]) != jitter):
            continue
        by.setdefault(int(r["n_nodes"]), []).append(float(r["delivered_frac"]))
    for n, v in by.items():
        assert len(v) == 30, (cell, n, len(v))
    ns = np.array(sorted(by))
    m = np.array([st.mean(by[n]) for n in ns])
    h = np.array([1.96 * st.stdev(by[n]) / math.sqrt(30) for n in ns])
    return ns, m, h


def crossing(ns, m):
    for i in range(len(ns) - 1):
        if m[i] >= V > m[i + 1]:
            return ns[i] + (m[i] - V) / (m[i] - m[i + 1]) * (ns[i + 1] - ns[i])
    return float("nan")


def root(f):
    lo, hi = 2.0, 400.0
    for _ in range(100):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(mid) > V else (lo, mid)
    return lo


def hardware():
    files = ["w1i_w1j_2026-11-06_run.csv", "w1i_w1k_2026-11-06_run.csv", "w1i_w1n_2026-11-08_s2_run.csv"]
    pts = {"P": {}, "A": {}}
    cross = {"P": [], "A": []}
    for f in files:
        rs = rows(RAW / f)
        assert any(r["what"] == "session" and r["group"] == "valid" and r["held"] == "True" for r in rs)
        for r in rs:
            if r["what"] == "capacity-equivalent":
                assert r["windows"] == "4/4"
                pts[r["group"][0]].setdefault(float(r["group"][1:]), []).append(float(r["measured"]))
            if r["what"] == "crossing":
                k = "A" if r["group"] == "AUTHBC" else "P"
                cross[k].append((float(r["measured"]), float(r["predicted"])))
    return pts, cross


PANELS = [  # (std, design key, frame bytes, fps, ns-3 file, cell, jitter, title)
    ("a", "P", 146, 50.0, "ns3_nmax_direct_runs.csv", "C", 20.0),
    ("a", "A", 173, 12.5, "ns3_nmax_direct_runs.csv", "D", 80.0),
    ("b", "P", 146, 50.0, "ns3_links_w1b_runs.csv", "Pb1B", None),
    ("b", "A", 173, 12.5, "ns3_links_w1b_runs.csv", "Pb1D", None),
]
hw_pts, hw_cross = hardware()
fig, axs = plt.subplots(2, 2, figsize=(7.16, 4.6))
report = []
for ax, (std, key, size, fps, path, cell, jit), tag in zip(axs.flat, PANELS, "abcd"):
    acc = uc.A80211B if std == "b" else uc.A80211A
    tf = uc.airtime_s(phy.DSSS_1M if std == "b" else phy.OFDM_20MHZ_6M, size)
    ns, m, h = ns3(RAW / path, cell, jit)
    pts = hw_pts[key] if std == "b" else {}
    xs = list(ns) + list(pts)
    XL = {"aP": (30, 38), "aA": (106, 134), "bP": (5.5, 11.5), "bA": (21, 38)}[std + key]
    grid = np.linspace(*XL, 300)
    ours = lambda n: 1 - pc.loss_periodic(n, fps, tf, acc)
    hv = lambda n: 1 - hvs.loss(n, fps, tf, acc.slot_s, acc.difs_s, acc.w)
    ax.plot(grid, [ours(n) for n in grid], "-", color=C_OURS, label="Proposed model")
    ax.plot(grid, [hv(n) for n in grid], "-.", color=C_HVS, label="HVS model [Hassan et al.]")
    ax.errorbar(ns, m, yerr=h, fmt="o", ms=3, mfc="white", mec="k", ecolor="k", elinewidth=0.6,
                capsize=1.5, label="ns-3 simulation (mean, 95 % CI)")
    row = dict(panel=tag, model=root(ours), hvs=root(hv), ns3=crossing(ns, m))
    if pts:
        x = np.array(sorted(pts)); y = np.array([st.mean(pts[k]) for k in x])
        lo = y - np.array([min(pts[k]) for k in x]); hi = np.array([max(pts[k]) for k in x]) - y
        ax.errorbar(x, y, yerr=[lo, hi], fmt="D", ms=3.5, color=C_HW, mfc=C_HW, elinewidth=0.8,
                    capsize=1.5, label="Hardware, 4 radios at equivalent $N$ (3 sessions, range)")
        pred = hw_cross[key][0][1]
        ax.plot([pred], [V], marker="v", ms=5, color=C_HW, mfc="white", ls="none",
                label="Registered 4-radio prediction of the crossing")
        row["hw"] = [c for c, _ in hw_cross[key]]; row["pred4"] = pred
    ax.axhline(V, color="0.6", lw=0.5, ls=":")
    ax.text(grid[-1], V + 0.0015, "PDR = 0.95", ha="right", va="bottom", fontsize=6, color="0.4")
    s = "IEEE 802.11a, 6 Mb/s" if std == "a" else "IEEE 802.11b, 1 Mb/s"
    d = "per-record signing" if key == "P" else "AUTHBC"
    ax.set_title(f"({tag}) {s}: {d}, {size} B, {fps:g} frames/s", fontsize=8)
    ax.set_xlabel("Number of nodes $N$"); ax.set_ylabel("Packet delivery ratio")
    ax.set_xlim(grid[0], grid[-1])
    ax.set_ylim(*((0.93, 0.97) if std == "a" else (0.90, 1.0)))
    report.append(row)
handles, labels = [], []
for a in (axs[1, 0], axs[0, 0]):
    for hd, lb in zip(*a.get_legend_handles_labels()):
        if lb not in labels:
            handles.append(hd); labels.append(lb)
fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.93))
fig.savefig(OUT / "fig5_operating_point.pdf")
fig.savefig(OUT / "fig5_operating_point.png", dpi=300)
for r in report:
    print(r)

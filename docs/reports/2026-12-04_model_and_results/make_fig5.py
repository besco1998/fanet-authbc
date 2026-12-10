"""Fig. 5 of results.pdf: delivery against N at the design operating point.

Rows: IEEE 802.11a 6 Mb/s (model, HVS, ns-3) and IEEE 802.11b 1 Mb/s (model, HVS, ns-3, and
the four-radio hardware at its equivalent N). Columns: per-record signing (146 B, 50 frames/s)
and AUTHBC (173 B, 12.5 frames/s). No new runs; stored artifacts only.

Updated 2026-12-10 (predictions/W1ad.md, predictions/HS2.md): the diamonds are the five valid
four-radio sessions (W1j, W1k, W1n-s2, W1ac, W1ad), and HS2's two runs add the four-radio curve
below the crossing, drawn through the diamonds and never joined to the curves of N real stations
(HS2's figure rule). Open markers: the registered four-board prediction (W1f's model) at HS2's
points. The 802.11b panels now start at HS2's lowest points. Restyled for the repository's lint
when copied from claude/project-thread-voac32; the 2026-12-04 panels are unchanged.
Run from the repository root:  python docs/reports/2026-12-04_model_and_results/make_fig5.py
"""
import csv
import math
import statistics as st
import sys
from pathlib import Path

REPO = Path.cwd()
sys.path[:0] = [str(REPO / "src"), str(REPO / "analysis")]
import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from comparators import hvs  # noqa: E402

from authbc.models import periodic_capacity as pc  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402

OUT = Path(__file__).resolve().parent / "figs"
RAW = REPO / "results" / "raw"
HW = REPO / "results" / "hw" / "channel24"
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "Times", "STIXGeneral", "DejaVu Serif"],
    "mathtext.fontset": "stix", "font.size": 8, "axes.labelsize": 8, "legend.fontsize": 7,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "axes.linewidth": 0.6, "lines.linewidth": 1.2,
    "xtick.direction": "in", "ytick.direction": "in", "xtick.top": True, "ytick.right": True,
    "legend.frameon": False, "savefig.bbox": "tight", "savefig.pad_inches": 0.02,
    "pdf.fonttype": 42, "ps.fonttype": 42,
    "pdf.compression": 9})
C_OURS, C_HVS, C_HW = "#1f4e9c", "#c0392b", "#1b7837"
V = 0.95
SESSIONS = ["w1i_w1j_2026-11-06_run.csv", "w1i_w1k_2026-11-06_run.csv",
            "w1i_w1n_2026-11-08_s2_run.csv", "w1ac_w1ac_2026-12-09_run1.csv",
            "w1ad_w1ad_2026-12-10_run1.csv"]
HS2_RUNS = {"HS2-L": ("hs2_2026-12-10_L_run1", "s"), "HS2-M": ("hs2_2026-12-10_M_run1", "^")}


def rows(p):
    with open(p, encoding="utf-8") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


def valid(rs):
    return any(r["what"] == "session" and r["group"] == "valid" and r["held"] == "True"
               for r in rs)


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
    pts = {"P": {}, "A": {}}
    cross = {"P": [], "A": []}
    for f in SESSIONS:
        rs = rows(RAW / f)
        assert valid(rs), f
        for r in rs:
            if r["what"] == "capacity-equivalent":
                assert r["windows"] == "4/4"
                n_eq = float(r["group"][1:])
                pts[r["group"][0]].setdefault(n_eq, []).append(float(r["measured"]))
            if r["what"] == "crossing":
                k = "A" if r["group"] == "AUTHBC" else "P"
                cross[k].append((float(r["measured"]), float(r["predicted"])))
    return pts, cross


def hs2():
    """Each HS2 run's points as the diamonds are made (W1f's form): the mean over usable windows of
    delivered / (1 - b), b from the run's own controls, with the range over those windows."""
    out = {}
    for run, (name, _) in HS2_RUNS.items():
        score = rows(RAW / f"hs2_{name}.csv")
        assert valid(score), run
        ws = rows(HW / f"{name}_windows.csv")
        ctrl = [w for w in ws if w["label"][0] == "B" and w["label"][1:].isdigit()]
        assert all(w["power_ok"] == "True" and w["node4_ok"] == "True" for w in ctrl), run
        b = st.mean(float(w["loss"]) for w in ctrl)    # solo windows: the scorer's background
        b_scored = next(float(r["measured"]) for r in score if r["what"] == "background")
        assert abs(b - b_scored) < 5e-6, (run, b, b_scored)
        pts = {"P": {}, "A": {}}
        for lab in {w["label"] for w in ws if w["label"][0] in "AP" and w["label"][1:2].isdigit()}:
            v = [float(w["delivered_frac"]) / (1 - b) for w in ws
                 if w["label"] == lab and w["usable"] == "True"]
            assert len(v) == 4, (run, lab, len(v))
            pts[lab[0]][float(lab[1:])] = (st.mean(v), min(v), max(v))
        out[run] = pts
    return out


def four_board_model():
    """The registered four-board prediction at HS2's points (results/raw/hs2_predictions.csv)."""
    m = {"P": {}, "A": {}}
    for r in rows(RAW / "hs2_predictions.csv"):
        m[r["label"][0]][float(r["label"][1:])] = float(r["model"])
    return m


def draw_hardware(ax, key, pts, hs2_pts, fb_model, hw_cross, row):
    x = np.array(sorted(pts))
    y = np.array([st.mean(pts[k]) for k in x])
    lo = y - np.array([min(pts[k]) for k in x])
    hi = np.array([max(pts[k]) for k in x]) - y
    ax.errorbar(x, y, yerr=[lo, hi], fmt="D", ms=3.5, color=C_HW, mfc=C_HW, elinewidth=0.8,
                capsize=1.5, label="Hardware, 4 radios at equivalent $N$ (5 sessions, range)")
    curve = {n: v[0] for r in hs2_pts.values() for n, v in r[key].items()}
    curve.update({float(n): float(d) for n, d in zip(x, y, strict=True)})
    cx = sorted(curve)
    ax.plot(cx, [curve[n] for n in cx], "-", color=C_HW, lw=0.6, zorder=1,
            label="Four-radio curve (joins hardware points only)")
    for run, (_, mk) in HS2_RUNS.items():
        p = hs2_pts[run][key]
        if not p:
            continue
        hx = np.array(sorted(p))
        hy = np.array([p[n][0] for n in hx])
        ax.errorbar(hx, hy, yerr=[hy - [p[n][1] for n in hx], [p[n][2] for n in hx] - hy],
                    fmt=mk, ms=3.5, color=C_HW, mfc=C_HW, elinewidth=0.8, capsize=1.5,
                    label=f"Hardware, {run} run (range of 4 windows)")
    fm = fb_model[key]
    fx = sorted(fm)
    ax.plot(fx, [fm[n] for n in fx], ":", marker="o", ms=2.5, mfc="white", color=C_HW, lw=0.6,
            label="Registered 4-radio prediction (W1f's model)")
    pred = hw_cross[key][0][1]
    ax.plot([pred], [V], marker="v", ms=5, color=C_HW, mfc="white", ls="none",
            label="Registered 4-radio prediction of the crossing")
    row["hw"] = [c for c, _ in hw_cross[key]]
    row["pred4"] = pred


PANELS = [  # (std, design key, frame bytes, fps, ns-3 file, cell, jitter)
    ("a", "P", 146, 50.0, "ns3_nmax_direct_runs.csv", "C", 20.0),
    ("a", "A", 173, 12.5, "ns3_nmax_direct_runs.csv", "D", 80.0),
    ("b", "P", 146, 50.0, "ns3_links_w1b_runs.csv", "Pb1B", None),
    ("b", "A", 173, 12.5, "ns3_links_w1b_runs.csv", "Pb1D", None),
]
XLIM = {"aP": (30, 38), "aA": (106, 134), "bP": (2.5, 11.5), "bA": (9, 38)}
hw_pts, hw_cross = hardware()
hs2_pts, fb_model = hs2(), four_board_model()
fig, axs = plt.subplots(2, 2, figsize=(7.16, 5.0))
report = []
for ax, (std, key, size, fps, path, cell, jit), tag in zip(axs.flat, PANELS, "abcd", strict=True):
    acc = uc.A80211B if std == "b" else uc.A80211A
    tf = uc.airtime_s(phy.DSSS_1M if std == "b" else phy.OFDM_20MHZ_6M, size)
    ns, m, h = ns3(RAW / path, cell, jit)
    grid = np.linspace(*XLIM[std + key], 300)

    def ours(n, fps=fps, tf=tf, acc=acc):
        return 1 - pc.loss_periodic(n, fps, tf, acc)

    def hv(n, fps=fps, tf=tf, acc=acc):
        return 1 - hvs.loss(n, fps, tf, acc.slot_s, acc.difs_s, acc.w)

    ax.plot(grid, [ours(n) for n in grid], "-", color=C_OURS, label="Proposed model")
    ax.plot(grid, [hv(n) for n in grid], "-.", color=C_HVS, label="HVS model [Hassan et al.]")
    ax.errorbar(ns, m, yerr=h, fmt="o", ms=3, mfc="white", mec="k", ecolor="k", elinewidth=0.6,
                capsize=1.5, label="ns-3 simulation (mean, 95 % CI)")
    row = dict(panel=tag, model=root(ours), hvs=root(hv), ns3=crossing(ns, m))
    if std == "b":
        draw_hardware(ax, key, hw_pts[key], hs2_pts, fb_model, hw_cross, row)
    ax.axhline(V, color="0.6", lw=0.5, ls=":")
    ax.text(grid[-1], V + 0.0015, "PDR = 0.95", ha="right", va="bottom", fontsize=6, color="0.4")
    s = "IEEE 802.11a, 6 Mb/s" if std == "a" else "IEEE 802.11b, 1 Mb/s"
    d = "per-record signing" if key == "P" else "AUTHBC"
    ax.set_title(f"({tag}) {s}: {d}, {size} B, {fps:g} frames/s", fontsize=8)
    ax.set_xlabel("Number of nodes $N$")
    ax.set_ylabel("Packet delivery ratio")
    ax.set_xlim(grid[0], grid[-1])
    ax.set_ylim(*((0.93, 0.97) if std == "a" else (0.90, 1.0)))
    report.append(row)
handles, labels = [], []
for a in (axs[1, 0], axs[0, 0]):
    for hd, lb in zip(*a.get_legend_handles_labels(), strict=True):
        if lb not in labels:
            handles.append(hd)
            labels.append(lb)
fig.legend(handles, labels, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.895))
fig.savefig(OUT / "fig5_operating_point.pdf")
fig.savefig(OUT / "fig5_operating_point.png", dpi=300)
for r in report:
    print(r)

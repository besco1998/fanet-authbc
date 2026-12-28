"""Figures of the simplified paper (map approved by Mohamed, 2026-12-03).

Implements the figure list of the approved map: Fig. 2 (bytes and capacity, step by step), Fig. 6
(delivered fraction against nodes: the model as a curve, ns-3 as points), Fig. 7 (mixed swarm) and
Fig. B1 (capacity against the contention window). The model is the root of (G5) with the
regular-sender correction (G25), docs/revision/unified_closed_form_model.md
its validation is in
docs/revision/2026-11-30_model_improvements.md. Model = continuous curve
simulation = markers with
95 % confidence intervals over seeds. Reads stored artifacts only
runs no simulation.
"""
from __future__ import annotations

import csv
import math
import statistics as st
import sys
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src"), str(REPO / "analysis"), str(REPO / "ns3")]

from authbc.models import mixed_capacity as mc  # noqa: E402
from authbc.models import periodic_capacity as pc  # noqa: E402
from authbc.models import phy  # noqa: E402
from authbc.models import unified_capacity as uc  # noqa: E402

RAW = REPO / "results" / "raw"
OUT = REPO / "results" / "figures"

import figstyle  # noqa: E402

BLUE, GREY, RED = "#1f4e9c", "#7a7a7a", "#c0392b"
W = figstyle.WIDTH  # every paper figure is drawn at the width it prints at
TICKS_IN = {"xtick.direction": "in", "ytick.direction": "in", "xtick.top": True,
            "ytick.right": True, "legend.frameon": False, "lines.linewidth": 1.3}

# The lean ladder at the adopted operating point (50 records/s, 100 ms): ns-3 cell of each rung.
# The labels name what Table C2 of the paper (tab:ladder, rows 5-8) names: the shared-frame rung
# already codes delta records and the one-signature rung does not (2026-12-11: the earlier labels
# left both out, so the third bar read as one change from the second).
LADDER = (("C", "per-record signing"),
          ("F", "shared frame, one signature\nper record (delta records)"),
          ("H", "one signature per frame,\nno delta coding"),
          ("D", "+ delta records\n(AUTHBC)"))


def rows(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


def save(fig: plt.Figure, name: str) -> None:
    fig.savefig(OUT / f"{name}.png", **figstyle.SAVE)
    plt.close(fig)


def final_crossing(cell: str) -> dict[str, str]:
    """The 30-seed crossing the paper quotes: the cell's last interpolated row."""
    out = [r for r in rows(RAW / "ns3_nmax_direct.csv")
           if r["cell"] == cell and r["n_cross_interp"]]
    return out[-1]


def ns3_points(cell: str, jitter_ms: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Mean delivered fraction per N and its 95 % half-width over seeds."""
    by: dict[int, list[float]] = {}
    for r in rows(RAW / "ns3_nmax_direct_runs.csv"):
        if r["cell"] == cell and r["jitter_ms"] == jitter_ms and r["skew_ppm"] == "0":
            by.setdefault(int(r["n_nodes"]), []).append(float(r["delivered_frac"]))
    ns = sorted(by)
    mean = [st.mean(by[n]) for n in ns]
    half = [1.96 * st.stdev(by[n]) / math.sqrt(len(by[n])) for n in ns]
    return np.array(ns), np.array(mean), np.array(half)


@figstyle.paper_figure
@matplotlib.rc_context(TICKS_IN)
def fig_ladder() -> None:
    """Fig. 2: bytes per record and capacity at each step from per-record signing to AUTHBC."""
    lad: dict[tuple[str, str], dict[str, str]] = {}
    for r in rows(RAW / "design_ladder.csv"):
        # The first row of a rung is the design itself; later rows with the same rung are the
        # signature variants (ECDSA, BLS), which must not overwrite it.
        if r["op"] == "adopted":
            lad.setdefault((r["format"], r["rung"]), r)
    rung = {"C": "inline-1", "F": "inline-b", "H": "batch-keys", "D": "batch-delta"}
    labels = [lab for _, lab in LADDER]
    bpr = [float(lad[("lean", rung[c])]["bytes_per_rec"]) for c, _ in LADDER]
    cross = [final_crossing(c) for c, _ in LADDER]
    cap = np.array([float(x["n_cross_interp"]) for x in cross])
    lo = cap - np.array([float(x["n_cross_interp_lo"]) for x in cross])
    hi = np.array([float(x["n_cross_interp_hi"]) for x in cross]) - cap
    y = np.arange(len(LADDER))[::-1]
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 2.0), sharey=True)
    a.barh(y, bpr, color=[GREY, GREY, GREY, BLUE], height=0.6)
    for yi, v in zip(y, bpr, strict=True):
        # two decimals, rounded half up from the decimal value as numbers.tex rounds them, so the
        # labels read as the text and Table D1 do (a float format gives 145.76 for 145.765)
        label = Decimal(str(v)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        a.text(v + 3, yi, str(label), va="center", fontsize=figstyle.NOTE)
    a.set_xlabel("Bytes per record")
    a.set_xlim(0, 210)
    a.set_yticks(y, labels)
    a.set_title("(a) Bytes on air", loc="left")
    b.barh(y, cap, xerr=[lo, hi], color=[GREY, GREY, GREY, BLUE], height=0.6,
           error_kw={"elinewidth": 0.6, "capsize": 1.5})
    for yi, v in zip(y, cap, strict=True):
        b.text(v + 4, yi, f"{v:.1f}", va="center", fontsize=figstyle.NOTE)
    b.set_xlabel(r"Nodes at 95 % delivery")
    b.set_xlim(0, 180)
    b.set_title("(b) Capacity in ns-3", loc="left")
    for ax in (a, b):
        ax.tick_params(axis="y", length=0)
    save(fig, "fig_s2_ladder")


# The published schemes of the comparison (tab:stream): (label, row of stream_baselines.csv, cell of
# ns3_nmax_direct.csv). Non-repudiation, and whether 95 % of records can verify within the 100 ms
# deadline at some size, are read from the artifacts in `_prior_rows`, not typed here.
PRIOR = (("per-record signing", "per-record signature", "C"),
         ("MAVLink 2 tag", "mavlink2", "SM"),
         ("TESLA", "tesla", "ST"),
         ("TESLA, 4 records/frame", "tesla-batch4", ""),
         ("Gennaro-Rohatgi", "gennaro-rohatgi", "SG"),
         ("EMSS", "emss", "SE"),
         ("Wong-Lam hash tree", "wong-lam-tree", "SW"),
         ("AUTHBC", "authbc", "D"))


def _prior_rows() -> list[tuple[str, float, float, float, bool, bool]]:
    """(label, authentication B/record, other B/record, crossing, NR, in time)."""
    table = {r["scheme"]: r for r in rows(RAW / "stream_baselines.csv")}
    deadline = rows(RAW / "stream_deadline.csv")
    links = {"mavlink2": "LSM", "tesla": "LST", "tesla-batch4": "LTB", "gennaro-rohatgi": "LSG",
             "emss": "LSE", "wong-lam-tree": "LSW"}
    out = []
    for label, scheme, cell in PRIOR:
        # a frame of per-record signing or AUTHBC verifies when it arrives and meets the deadline
        in_time = scheme not in links or any(r["in_time_crossing"] for r in deadline
                                             if r["cell"] == links[scheme])
        if scheme == "tesla-batch4":
            tb = next(r for r in deadline if r["variant"] == scheme)
            frame = {int(r["frame_bytes"]) for r in rows(RAW / "ns3_links_stream_deadline_runs.csv")
                     if r["cell"] == "LTB"}.pop()
            auth, total = float(table["tesla"]["auth_bytes_per_packet"]) / 4, frame / 4
            cross, nr = float(tb["delivery_crossing"]), False
        else:
            r = table[scheme]
            auth, total = float(r["auth_bytes_per_record"]), float(r["bytes_per_rec"])
            cross = float(final_crossing(cell)["n_cross_interp"])
            nr = r["non_repudiation"].startswith("yes")
        out.append((label, auth, total - auth, cross, nr, in_time))
    return out


@figstyle.paper_figure
@matplotlib.rc_context(TICKS_IN)
def fig_prior_work() -> None:
    """AUTHBC beside the published schemes on one channel: bytes, capacity and two properties."""
    data = _prior_rows()
    y = np.arange(len(data))[::-1]
    colors = [BLUE if d[0] == "AUTHBC" else GREY for d in data]
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 2.75), sharey=True,
                               gridspec_kw={"width_ratios": [1.0, 1.7]})
    auth = np.array([d[1] for d in data])
    other = np.array([d[2] for d in data])
    a.barh(y, auth, color=colors, height=0.62)
    a.barh(y, other, left=auth, color=colors, height=0.62, alpha=0.35)
    for yi, v in zip(y, auth + other, strict=True):
        a.text(v + 5, yi, f"{v:.0f}", va="center", fontsize=figstyle.NOTE)
    a.set_xlim(0, 275)
    a.set_yticks(y, [d[0] for d in data])
    a.set_xlabel("Bytes per record")
    a.set_title("(a) Bytes on air", loc="left")
    handles = [plt.Rectangle((0, 0), 1, 1, color=GREY), plt.Rectangle((0, 0), 1, 1, color=GREY,
                                                                      alpha=0.35)]
    fig.legend(handles, ["authentication", "header, link and data"], loc="outside lower left",
               ncols=2, fontsize=figstyle.NOTE)
    # the intervals are within one node, too narrow to draw; the table of the paper gives them
    b.barh(y, [d[3] for d in data], color=colors, height=0.62)
    for yi, d in zip(y, data, strict=True):
        b.text(d[3] + 4, yi, f"{d[3]:.1f}", va="center", fontsize=figstyle.NOTE)
        for x, ok in ((214, d[4]), (257, d[5])):
            b.text(x, yi, "yes" if ok else "no", va="center", ha="center",
                   fontsize=figstyle.NOTE, color="black" if ok else RED)
    for x, head in ((214, "NR"), (257, "in time")):
        b.text(x, len(data) - 0.42, head, ha="center", va="bottom", fontsize=figstyle.NOTE)
    b.axvline(194, color="0.7", lw=0.6)
    b.set_xlim(0, 285)
    b.set_ylim(-0.6, len(data) + 0.15)
    b.set_xticks([0, 50, 100, 150])
    b.set_xlabel("Nodes at 95 % delivery")
    b.set_title("(b) Capacity in ns-3", loc="left")
    for ax in (a, b):
        ax.tick_params(axis="y", length=0)
    save(fig, "fig_prior_work")


@figstyle.paper_figure
@matplotlib.rc_context(TICKS_IN)
def fig_model_vs_ns3() -> None:
    """Fig. 6: delivered fraction against N at both operating points; model curve, ns-3 points."""
    acc = uc.A80211A
    panels = (("C", "D", "20", "80", "(a) 50 records/s, 100 ms deadline"),
              ("RC", "RD", "50", "200", "(b) 20 records/s, 250 ms deadline"))
    fig, axs = plt.subplots(2, 1, figsize=(W, 5.6))
    for ax, (base, design, jb, jd, title) in zip(axs, panels, strict=True):
        for cell, jit, col, mk, name in ((base, jb, GREY, "s", "per-record signing"),
                                         (design, jd, BLUE, "o", "AUTHBC")):
            x = final_crossing(cell)
            nbytes, fps = int(x["frame_bytes"]), float(x["lambda_rec_per_s"]) / int(x["batch"])
            tf = uc.airtime_s(phy.OFDM_20MHZ_6M, nbytes)
            ns, m, h = ns3_points(cell, jit)
            grid = np.linspace(2, ns.max() * 1.08, 300)
            ax.plot(grid, [1 - pc.loss_periodic(n, fps, tf, acc) for n in grid], "-", color=col,
                    label=f"Model, {name}")
            ax.errorbar(ns, m, yerr=h, fmt=mk, ms=3, mfc="white", mec=col, ecolor=col,
                        elinewidth=0.6, capsize=1.5, label=f"ns-3, {name} (mean, 95 % CI)")
        ax.axhline(0.95, color="0.5", lw=0.5, ls=":")
        ax.text(4, 0.951, "95 % delivery", fontsize=6, color="0.35", va="bottom")
        ax.set_title(title, loc="left")
        ax.set_xlabel("Number of nodes $N$")
        ax.set_ylabel("Fraction of frames delivered")
        ax.set_ylim(0.90, 1.0)
        ax.set_xlim(left=0)
    h_, l_ = axs[0].get_legend_handles_labels()
    fig.legend(h_, l_, loc="outside upper center", ncol=2)
    save(fig, "fig_s6_model_vs_ns3")


def _mixed_total(n: float, cls: object, acc: uc.Access) -> float:
    p = 0.0
    for _ in range(200):
        pn = mc.total_loss(n, cls, acc, p)
        if abs(pn - p) < 1e-10:
            break
        p = 0.5 * (p + pn)
    return p


@figstyle.paper_figure
@matplotlib.rc_context(TICKS_IN)
def fig_mixed() -> None:
    """Fig. 7: a swarm of two traffic classes; model curve, ns-3 points."""
    import umix
    fig, axs = plt.subplots(2, 1, figsize=(W, 5.6))
    for ax, std, title in ((axs[0], "80211a", "(a) IEEE 802.11a, 6 Mb/s"),
                           (axs[1], "80211b", "(b) IEEE 802.11b, 1 Mb/s")):
        for share, col, mk in ((0.25, BLUE, "o"), (0.75, RED, "s")):
            cs = [c for c in umix.cells() if c.standard == std and c.share_heavy == share]
            cls, acc = cs[0].classes(), cs[0].acc
            pts: dict[int, list[float]] = {}
            for c in cs:
                for r in rows(RAW / f"umix_{c.name.lower()}_runs.csv"):
                    pts.setdefault(int(r["n_nodes"]), []).append(float(r["delivered_frac"]))
            ns = np.array(sorted(pts))
            m = np.array([st.mean(pts[n]) for n in ns])
            e = np.array([1.96 * st.stdev(pts[n]) / math.sqrt(len(pts[n])) for n in ns])
            grid = np.linspace(max(2.5, ns.min() - 3), ns.max() + 3, 200)
            pct = int(share * 100)
            ax.plot(grid, [1 - _mixed_total(n, cls, acc) for n in grid], "-", color=col,
                    label=f"Model, {pct} % per-record signers")
            ax.errorbar(ns, m, yerr=e, fmt=mk, ms=3, mfc="white", mec=col, ecolor=col,
                        elinewidth=0.6, capsize=1.5, label=f"ns-3, {pct} % per-record signers")
        ax.axhline(0.95, color="0.5", lw=0.5, ls=":")
        ax.axhline(0.98, color="0.5", lw=0.5, ls=":")
        ax.set_title(title, loc="left")
        ax.set_xlabel("Number of nodes $N$")
        ax.set_ylabel("Fraction of frames delivered")
        ax.set_ylim(0.92, 1.0)
    h_, l_ = axs[0].get_legend_handles_labels()
    fig.legend(h_, l_, loc="outside upper center", ncol=2)
    save(fig, "fig_s7_mixed_swarm")


def _delivery_axis(ax: plt.Axes, title: str, floor: float) -> None:
    ax.set_title(title, loc="left")
    ax.set_xlabel("Number of nodes $N$")
    ax.set_ylim(floor, 1.0)


def _two_designs(ax: plt.Axes, cells: tuple[str, str], jitters: tuple[str, str]) -> None:
    """Delivered fraction of per-record signing and AUTHBC at one operating point."""
    for cell, jit, col, mk, name in zip(cells, jitters, (GREY, BLUE), ("s", "o"),
                                        ("per-record", "AUTHBC"), strict=True):
        x = final_crossing(cell)
        fps = float(x["lambda_rec_per_s"]) / int(x["batch"])
        tf = uc.airtime_s(phy.OFDM_20MHZ_6M, int(x["frame_bytes"]))
        ns, m, h = ns3_points(cell, jit)
        grid = np.linspace(2, ns.max() * 1.08, 300)
        ax.plot(grid, [1 - pc.loss_periodic(n, fps, tf, uc.A80211A) for n in grid], "-",
                color=col, label=f"model, {name}")
        ax.errorbar(ns, m, yerr=h, fmt=mk, ms=3, mfc="white", mec=col, ecolor=col,
                    elinewidth=0.6, capsize=1.5, label=f"ns-3, {name}")
    ax.axhline(0.95, color="0.5", lw=0.5, ls=":")
    ax.set_xlim(left=0)


def _mixed_swarm(ax: plt.Axes, std: str) -> None:
    """Delivered fraction of a swarm of both designs, at 25 % and 75 % per-record signers."""
    import umix
    for share, col, mk in ((0.25, BLUE, "o"), (0.75, RED, "s")):
        cs = [c for c in umix.cells() if c.standard == std and c.share_heavy == share]
        cls, acc = cs[0].classes(), cs[0].acc
        pts: dict[int, list[float]] = {}
        for c in cs:
            for r in rows(RAW / f"umix_{c.name.lower()}_runs.csv"):
                pts.setdefault(int(r["n_nodes"]), []).append(float(r["delivered_frac"]))
        ns = np.array(sorted(pts))
        m = np.array([st.mean(pts[n]) for n in ns])
        e = np.array([1.96 * st.stdev(pts[n]) / math.sqrt(len(pts[n])) for n in ns])
        grid = np.linspace(max(2.5, ns.min() - 3), ns.max() + 3, 200)
        pct = int(share * 100)
        ax.plot(grid, [1 - _mixed_total(n, cls, acc) for n in grid], "-", color=col,
                label=f"model, {pct} % per-record")
        ax.errorbar(ns, m, yerr=e, fmt=mk, ms=3, mfc="white", mec=col, ecolor=col,
                    elinewidth=0.6, capsize=1.5, label=f"ns-3, {pct} % per-record")
    for target in (0.95, 0.98):
        ax.axhline(target, color="0.5", lw=0.5, ls=":")


def _panel_pair(name: str, cells: tuple[str, str], jitters: tuple[str, str], std: str,
                titles: tuple[str, str]) -> None:
    fig, (a, b) = plt.subplots(1, 2, figsize=(W, 3.1))
    _two_designs(a, cells, jitters)
    _mixed_swarm(b, std)
    _delivery_axis(a, titles[0], 0.90)
    _delivery_axis(b, titles[1], 0.92)
    a.set_ylabel("Fraction of frames delivered")
    for ax in (a, b):
        ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.24), fontsize=figstyle.NOTE,
                  handlelength=1.6)
    save(fig, name)


@figstyle.paper_figure
@matplotlib.rc_context(TICKS_IN)
def fig_capacity_panels() -> None:
    """Fig. 3 of the restructured paper (plan of 2026-12-27): both designs at 50 records/s, and
    the mixed swarm at 802.11a. The other operating point and 802.11b are the supplement's."""
    _panel_pair("fig_capacity_panels", ("C", "D"), ("20", "80"), "80211a",
                ("(a) 50 records/s, 100 ms", "(b) mixed swarm, 802.11a"))
    _panel_pair("fig_capacity_panels_supplement", ("RC", "RD"), ("50", "200"), "80211b",
                ("(a) 20 records/s, 250 ms", "(b) mixed swarm, 802.11b"))


@figstyle.paper_figure
@matplotlib.rc_context(TICKS_IN)
def fig_window() -> None:
    """Fig. B1: capacity against the contention window at 802.11b, AUTHBC's frame."""
    import sensitivity_closed_form as sc
    p = sc.point("D", "80211b")
    ws = np.arange(4, 65)
    fig, ax = plt.subplots(figsize=(W, 2.9))
    families = ((20e-6, 50e-6, "-", BLUE, r"slot 20 $\mu$s, DIFS 50 $\mu$s (802.11b)"),
                (9e-6, 28e-6, "--", GREY, r"slot 9 $\mu$s, DIFS 28 $\mu$s (short slot)"))
    for slot, difs, ls, col, lab in families:
        cap = [pc.n_root_periodic(p.f, p.tf, p.eps, uc.Access(slot, difs, int(w), p.delta))
               for w in ws]
        ax.plot(ws, cap, ls, color=col, label=lab)
    ax.axvspan(4, 18, color="0.88", lw=0, zorder=0)
    ax.text(11, 33.5, "range measured\non the radios", ha="center", fontsize=6, color="0.3")
    std_cap = pc.n_root_periodic(p.f, p.tf, p.eps, uc.Access(20e-6, 50e-6, 32, p.delta))
    ax.plot([32], [std_cap], "k^", ms=4, label=f"standard window $W$ = 32 ({std_cap:.1f} nodes)")
    ax.set_xlabel("Contention window $W$ (slots)")
    ax.set_ylabel(r"Capacity $N_{\max}$ (nodes)")
    ax.set_xlim(4, 64)
    ax.legend(loc="lower right", fontsize=figstyle.NOTE)
    save(fig, "fig_sB1_window")


def main() -> None:
    fig_ladder()
    fig_model_vs_ns3()
    fig_mixed()
    fig_window()
    fig_capacity_panels()
    fig_prior_work()
    print("wrote fig_s2_ladder, fig_s6_model_vs_ns3, fig_s7_mixed_swarm, fig_sB1_window, "
          "fig_capacity_panels, fig_capacity_panels_supplement, fig_prior_work")


if __name__ == "__main__":
    main()

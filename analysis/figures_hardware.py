"""The hardware figures of the paper, the thesis and the final-results report (2026-12-11).

* `fig_hw_four_radios`: the fraction of frames delivered on four 802.11b radios against the
  equivalent number of nodes, one panel per design. Each board sends the frames of (N - 1)/3
  nodes (W1f's mapping, `analysis/dsss_w1f.py` `board_rate`). Drawn: the contention model's
  registered four-board predictions (`hs2_predictions.csv`, `w1g_predictions.csv`); HS2's points
  below the crossing (`predictions/HS2.md`); the five valid sessions' points at the crossing
  (W1j, W1k, W1n-s2, W1ac, W1ad). Hardware points are joined to one another only, never to a
  curve of N real stations (HS2's figure rule).
* `fig_hw_three_radios`: frame loss on three radios against the offered load, with the closed
  form's registered prediction (V1a, `predictions/V1a.md`) and the calibrated simulation's (V1b
  and HS1, `predictions/V1b.md`). Their agreement is two errors of opposite sign (F144).

Each figure is written twice, with the same data: `fig_hw_*.png` with the thesis's names
(Mohamed approved those two files as they are, 2026-12-26) and `fig_hw_*_paper.png` with the
paper's: "event simulation" for the contention model and "few-station form" for the
finite-station form (Mohamed, 2026-12-26: one name per concept in the paper).

Each point is the capacity-equivalent value its registration scored, delivered / (1 - b) with b
the run's own background, so the figure shows what was scored. Stored files only; nothing is
simulated here. `docs/reports/2026-12-04_model_and_results/make_fig5.py` imports the loaders.
"""
from __future__ import annotations

import csv
import statistics as st
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "analysis"))

import figstyle  # noqa: E402

RAW = REPO / "results" / "raw"
HW = REPO / "results" / "hw" / "channel24"
OUT = REPO / "results" / "figures"

V = 0.95

# legend names by document; the data are the same
THESIS = {"sim": "Contention model, four boards", "cross": "Model's crossing",
          "few": "Finite-station form, $W$ = 32 (registered)",
          "few_pts": "Radios, test of the finite-station form (95 % interval)"}
PAPER = {"sim": "Event simulation, four boards", "cross": "Event simulation's crossing",
         "few": "Few-station form, $W$ = 32 (registered)",
         "few_pts": "Radios, test of the few-station form (95 % interval)"}
# The five valid four-radio sessions, in the order they ran. A void session is never read.
SESSIONS = ["w1i_w1j_2026-11-06_run.csv", "w1i_w1k_2026-11-06_run.csv",
            "w1i_w1n_2026-11-08_s2_run.csv", "w1ac_w1ac_2026-12-09_run1.csv",
            "w1ad_w1ad_2026-12-10_run1.csv"]
HS2_RUNS = {"HS2-L": ("hs2_2026-12-10_L_run1", "s"), "HS2-M": ("hs2_2026-12-10_M_run1", "^")}

BLUE, GREY, GREEN = "#1f4e9c", "#7a7a7a", "#1b7837"
W = figstyle.WIDTH
TICKS_IN = {"xtick.direction": "in", "ytick.direction": "in", "xtick.top": True,
            "ytick.right": True, "legend.frameon": False, "lines.linewidth": 1.3}

Points = dict[str, dict[float, list[float]]]


def rows(path: Path) -> list[dict[str, str]]:
    with open(path, encoding="utf-8") as fh:
        return list(csv.DictReader(line for line in fh if not line.startswith("#")))


def valid(rs: list[dict[str, str]]) -> bool:
    return any(r["what"] == "session" and r["group"] == "valid" and r["held"] == "True"
               for r in rs)


def hardware() -> tuple[Points, dict[str, list[tuple[float, float]]]]:
    """The five sessions' capacity-equivalent points and their (measured, predicted) crossings."""
    pts: Points = {"P": {}, "A": {}}
    cross: dict[str, list[tuple[float, float]]] = {"P": [], "A": []}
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


def hs2() -> dict[str, dict[str, dict[float, tuple[float, float, float]]]]:
    """Each HS2 run's points as the diamonds are made (W1f's form): the mean over usable windows of
    delivered / (1 - b), b from the run's own controls, with the range over those windows."""
    out: dict[str, dict[str, dict[float, tuple[float, float, float]]]] = {}
    for run, (name, _) in HS2_RUNS.items():
        score = rows(RAW / f"hs2_{name}.csv")
        assert valid(score), run
        ws = rows(HW / f"{name}_windows.csv")
        ctrl = [w for w in ws if w["label"][0] == "B" and w["label"][1:].isdigit()]
        assert all(w["power_ok"] == "True" and w["node4_ok"] == "True" for w in ctrl), run
        b = st.mean(float(w["loss"]) for w in ctrl)    # solo windows: the scorer's background
        b_scored = next(float(r["measured"]) for r in score if r["what"] == "background")
        assert abs(b - b_scored) < 5e-6, (run, b, b_scored)
        pts: dict[str, dict[float, tuple[float, float, float]]] = {"P": {}, "A": {}}
        for lab in {w["label"] for w in ws if w["label"][0] in "AP" and w["label"][1:2].isdigit()}:
            v = [float(w["delivered_frac"]) / (1 - b) for w in ws
                 if w["label"] == lab and w["usable"] == "True"]
            assert len(v) == 4, (run, lab, len(v))
            pts[lab[0]][float(lab[1:])] = (st.mean(v), min(v), max(v))
        out[run] = pts
    return out


def four_board_model() -> dict[str, dict[float, float]]:
    """The registered four-board prediction at HS2's points (results/raw/hs2_predictions.csv)."""
    m: dict[str, dict[float, float]] = {"P": {}, "A": {}}
    for r in rows(RAW / "hs2_predictions.csv"):
        m[r["label"][0]][float(r["label"][1:])] = float(r["model"])
    return m


def four_board_model_all() -> dict[str, dict[float, float]]:
    """HS2's registered predictions and W1g's at the crossing (A31, A32, P9.5, P9.75): the same
    model, registered twice where the two overlap, and checked equal there."""
    m = four_board_model()
    for r in rows(RAW / "w1g_predictions.csv"):
        if r["what"] != "capacity-equivalent (model, reported)":
            continue
        key, n = r["note"][0], float(r["n_eq"])
        if n in m[key]:
            assert m[key][n] == float(r["model"]), (r["note"], m[key][n], r["model"])
        m[key][n] = float(r["model"])
    return m


@figstyle.paper_figure
@matplotlib.rc_context(TICKS_IN)
def fig_four_radios(names: dict[str, str] = THESIS, name: str = "fig_hw_four_radios",
                    side_by_side: bool = False) -> None:
    """Delivered fraction on four radios against the equivalent N: model, HS2, the sessions.
    The paper sets the two panels side by side (plan of 2026-12-27); the thesis stacks them."""
    pts, cross = hardware()
    below, model = hs2(), four_board_model_all()
    panels = (("P", "(a) Per-record signing, 146 B frames", (2.5, 10.0)),
              ("A", "(b) AUTHBC, 173 B frames", (9.0, 33.0)))
    fig, axs = (plt.subplots(1, 2, figsize=(W, 2.9), sharey=True) if side_by_side
                else plt.subplots(2, 1, figsize=(W, 5.6)))
    for ax, (key, title, xlim) in zip(axs, panels, strict=True):
        mx = sorted(model[key])
        ax.plot(mx, [model[key][n] for n in mx], "-", color=GREY, marker="o", ms=2.5, mfc="white",
                lw=1.0, label=names["sim"])
        hw: dict[float, tuple[float, float, float]] = {}
        for run in HS2_RUNS:
            hw.update(below[run][key])
        for n, v in pts[key].items():
            hw[n] = (st.mean(v), min(v), max(v))
        hx = sorted(hw)
        ax.plot(hx, [hw[n][0] for n in hx], "-", color=GREEN, lw=0.6, zorder=1)
        for xs, mk, lab in ((sorted(n for r in HS2_RUNS for n in below[r][key]), "s",
                             "Radios, 4 windows (range)"),
                            (sorted(pts[key]), "D",
                             "Radios, 5 sessions (range)")):
            y = np.array([hw[n][0] for n in xs])
            err = [y - [hw[n][1] for n in xs], np.array([hw[n][2] for n in xs]) - y]
            ax.errorbar(xs, y, yerr=err, fmt=mk, ms=3.2, color=GREEN, mfc=GREEN, elinewidth=0.7,
                        capsize=1.5, label=lab)
        ax.axhline(V, color="0.5", lw=0.5, ls=":")
        ax.text(xlim[0] + 0.02 * (xlim[1] - xlim[0]), V + 0.002, "95 % delivery", fontsize=6,
                color="0.35", va="bottom")
        pred = cross[key][0][1]
        ax.plot([pred], [V], marker="v", ms=4.5, color=GREY, mfc="white", ls="none",
                label=names["cross"])
        ax.set_title(title.split(",")[0] if side_by_side else title, loc="left")
        ax.set_xlabel("Equivalent nodes $N$" if side_by_side else "Equivalent number of nodes $N$")
        if ax is axs[0] or not side_by_side:
            ax.set_ylabel("Fraction of frames delivered")
        ax.set_xlim(*xlim)
        ax.set_ylim(0.88, 1.0)
    h_, l_ = axs[1].get_legend_handles_labels()
    fig.legend(h_, l_, loc="outside upper center", ncol=2)
    fig.savefig(OUT / f"{name}.png", **figstyle.SAVE)
    plt.close(fig)


def three_radio_points() -> dict[str, list[dict[str, float | bool | str]]]:
    """Loss less the background on three radios: V1a's three points with the closed form's
    registered prediction (finite-station, W = 32), and V1b's and HS1's with the calibrated
    simulation's. Points without a score (HS1's P12, P13: no usable window) are left out."""
    out: dict[str, list[dict[str, float | bool | str]]] = {"v1a": [], "v1b": [], "hs1": []}
    pred = {float(r["u"]): r for r in rows(RAW / "v1a_predictions.csv")}
    for r in rows(RAW / "v1a_v1a_2026-11-28.csv"):
        if r["what"] != "point":
            continue
        u = float(r["item"].split("u = ")[1].rstrip(")"))
        assert abs(float(r["finite"]) - float(pred[u]["finite_w32"])) < 1e-9, r["item"]
        out["v1a"].append({"u": u, "loss": float(r["loss"]), "lo": float(r["ci_lo"]),
                           "hi": float(r["ci_hi"]), "model": float(r["finite"]),
                           "held": r["held"] == "True", "label": r["item"]})
    for r in rows(RAW / "v1b_v1b_2026-12-04.csv"):
        if r["what"] not in ("V1b", "HS1") or r["held"] not in ("True", "False"):
            continue
        out[r["what"].lower()].append({
            "u": float(r["u"]), "loss": float(r["measured"]), "lo": float(r["ci_lo"]),
            "hi": float(r["ci_hi"]), "model": float(r["sim"]), "held": r["held"] == "True",
            "label": r["item"].split(" at ")[0]})
    return out


@figstyle.paper_figure
@matplotlib.rc_context(TICKS_IN)
def fig_three_radios(names: dict[str, str] = THESIS,
                     name: str = "fig_hw_three_radios") -> None:
    """Loss on three radios against the offered load: measured, closed form, calibrated sim."""
    d = three_radio_points()
    a173 = d["v1b"] + [p for p in d["hs1"] if str(p["label"]).startswith("A")]
    p146 = [p for p in d["hs1"] if str(p["label"]).startswith("P")]
    fig, axs = plt.subplots(2, 1, figsize=(W, 5.4))

    def measured(ax: plt.Axes, ps: list[dict[str, float | bool | str]], mk: str,
                 lab: str) -> None:
        ps = sorted(ps, key=lambda p: float(p["u"]))
        x = [float(p["u"]) for p in ps]
        y = np.array([100 * float(p["loss"]) for p in ps])
        err = [y - [100 * float(p["lo"]) for p in ps], [100 * float(p["hi"]) for p in ps] - y]
        ax.errorbar(x, y, yerr=err, fmt=mk, ms=3.2, color=GREEN, mfc=GREEN, elinewidth=0.7,
                    capsize=1.5, label=lab)

    def line(ax: plt.Axes, ps: list[dict[str, float | bool | str]], ls: str, col: str,
             lab: str) -> None:
        ps = sorted(ps, key=lambda p: float(p["u"]))
        ax.plot([float(p["u"]) for p in ps], [100 * float(p["model"]) for p in ps], ls,
                color=col, marker="o", ms=2.5, mfc="white", lw=1.0, label=lab)

    a, b = axs
    line(a, d["v1a"], "--", BLUE, names["few"])
    line(a, a173, "-", GREY, "Calibrated simulation (registered)")
    measured(a, d["v1a"], "o", names["few_pts"])
    measured(a, a173, "s", "Radios, tests of the calibrated simulation (95 % interval)")
    a.set_title("(a) 173 B frames (AUTHBC's size)", loc="left")
    line(b, p146, "-", GREY, "Calibrated simulation (registered)")
    measured(b, p146, "s", "Radios, tests of the calibrated simulation (95 % interval)")
    b.set_title("(b) 146 B frames (per-record signing's size)", loc="left")
    for ax in axs:
        ax.set_yscale("log")
        ax.set_xlim(0.2, 1.0)
        ax.set_ylim(0.1, 10)
        ax.set_xlabel("Offered load $u$ (share of the channel's airtime)")
        ax.set_ylabel("Frames lost, less background (%)")
    h_, l_ = a.get_legend_handles_labels()
    fig.legend(h_, l_, loc="outside upper center", ncol=1)
    fig.savefig(OUT / f"{name}.png", **figstyle.SAVE)
    plt.close(fig)


def main() -> None:
    fig_four_radios()
    fig_three_radios()
    fig_four_radios(PAPER, "fig_hw_four_radios_paper", side_by_side=True)
    fig_three_radios(PAPER, "fig_hw_three_radios_paper")
    print("wrote fig_hw_four_radios, fig_hw_three_radios and their _paper copies")


if __name__ == "__main__":
    main()

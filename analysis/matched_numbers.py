#!/usr/bin/env python3
"""Every result the hardware-matched model document prints, computed from the stored files and
rounded once (docs/reports/2026-11-29_matched_model/). The document types no result by hand: it
uses the macros written to `numbers.tex` and the tables in `tables/`; `provenance.csv` names each
macro's source file.

    python analysis/matched_numbers.py
"""

from __future__ import annotations

import csv
import re
import sys
from collections.abc import Callable
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import matched_check as mc  # noqa: E402

from authbc.models import matched_station as ms  # noqa: E402

RAW = REPO / "results" / "raw"
DOC = REPO / "docs" / "reports" / "2026-11-29_matched_model"
RULE_NAME = {
    "standard": "standard",
    "H-post": "H-post",
    "H-all": "H-all",
    "H-post early": "H-post, early",
    "H-all early": "H-all, early",
}


def rows(path: Path) -> list[dict[str, str]]:
    with path.open() as fh:
        return list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))


def pct(x: float, d: int = 1) -> str:
    return f"{100 * x:.{d}f}"


def rng(xs: list[float], d: int = 2) -> str:
    return f"{min(xs):.{d}f}--{max(xs):.{d}f}"


def signed_rng(xs: list[float], d: int = 1) -> str:
    """A range of relative errors in per cent, with signs: −8.6 to +6.2."""
    lo, hi = min(xs), max(xs)
    return f"${100 * lo:+.{d}f}$ to ${100 * hi:+.{d}f}$".replace("-", "-")


def tex_escape(s: str) -> str:
    for a, b in (
        ("\\", r"\textbackslash{}"),
        ("&", r"\&"),
        ("%", r"\%"),
        ("_", r"\_"),
        ("#", r"\#"),
        ("$", r"\$"),
        ("{", r"\{"),
        ("}", r"\}"),
        ("~", r"\~{}"),
        ("^", r"\^{}"),
    ):
        s = s.replace(a, b)
    return s


class Macros:
    def __init__(self) -> None:
        self.items: list[tuple[str, str, str]] = []

    def add(self, name: str, value: object, source: str) -> None:
        if not name.isalpha():
            raise ValueError(f"a LaTeX macro name is letters only: {name}")
        self.items.append((name, str(value), source))


READINGS = (
    ("standard", "Std"),
    ("H-post", "Post"),
    ("H-all", "All"),
    ("H-post early", "PostE"),
    ("H-all early", "AllE"),
)


def _key(r: dict[str, str]) -> tuple[str, str, str, str]:
    return (r["form"], r["case"], r["hypothesis"], r["fps"])


def _three_near_half(r: dict[str, str]) -> bool:
    """The region of the three-station limit (Mohamed, 2026-11-30): N = 3, u ≥ 0.45."""
    return r["n"] == "3" and float(r["occupancy"]) >= 0.45


def check_numbers(m: Macros) -> None:
    src = "results/raw/matched_check.csv"
    chk = rows(RAW / "matched_check.csv")
    first_model = {_key(r): float(r["model"]) for r in rows(RAW / "matched_check_unsplit.csv")}
    recorded = rows(RAW / "matched_check_2026-11-29.csv")  # before the simulation fix
    m.add("mmCells", len(chk), src)
    m.add("mmCases", len(chk) // len(READINGS), src)
    m.add("mmReadings", len(READINGS) - 1, src)
    m.add("mmSeeds", len(mc.SEEDS), "analysis/matched_check.py")
    m.add("mmSimS", f"{mc.SIM_S:g}", "analysis/matched_check.py")
    m.add("mmDelta", f"{mc.DELTA * 1e6:g}", "analysis/matched_check.py")
    m.add("mmDeltaWide", f"{mc.DELTA_WIDE * 1e6:g}", "analysis/matched_check.py")
    m.add("mmSlot", f"{mc.SLOT * 1e6:g}", "analysis/matched_check.py")
    m.add("mmTf", f"{mc.TF * 1e6:.0f}", "analysis/matched_check.py")

    def sel(form: str, hyp: str, col: str = "model_over_sim") -> list[float]:
        return [float(r[col]) for r in chk if r["form"] == form and r["hypothesis"] == hyp]

    for hyp, tag in READINGS:
        for form, ftag in (("few", "Few"), ("many", "Many")):
            m.add(f"mmRng{tag}{ftag}", rng(sel(form, hyp)), src)
        both = sel("few", hyp, "mean_only_over_sim") + sel("many", hyp, "mean_only_over_sim")
        m.add(f"mmRngMean{tag}", rng(both), src)
    m.add("mmRngEvery", rng([float(r["model_over_sim"]) for r in chk]), src)
    outside = [
        float(r["model_over_sim"])
        for r in chk
        if r["hypothesis"] != "standard"
        and not _three_near_half(r)
        and not (r["form"] == "many" and r["hypothesis"].startswith("H-all"))
    ]
    m.add("mmMaxDevOutside", f"{100 * max(abs(x - 1) for x in outside):.0f}", src)
    three = [float(r["model_over_sim"]) for r in chk if _three_near_half(r)]
    m.add("mmRngThree", rng(three), src)
    m.add("mmThreeShort", f"{100 * (1 - min(three)):.0f}", src)
    m.add(
        "mmRngThreeStd",
        rng(
            [
                float(r["model_over_sim"])
                for r in chk
                if _three_near_half(r) and r["hypothesis"] == "standard"
            ]
        ),
        src,
    )

    for form, ftag in (("few", "Few"), ("many", "Many")):
        now = [
            first_model[_key(r)] / float(r["sim"])
            for r in chk
            if r["form"] == form and r["hypothesis"] == "H-all"
        ]
        m.add(f"mmRngOldAll{ftag}", rng(now), src + "; results/raw/matched_check_unsplit.csv")
        then = [
            first_model[_key(r)] / float(r["sim"])
            for r in recorded
            if r["form"] == form and r["hypothesis"] == "H-all"
        ]
        m.add(
            f"mmRngOldRec{ftag}",
            rng(then),
            "results/raw/matched_check_2026-11-29.csv; results/raw/matched_check_unsplit.csv",
        )
    m.add(
        "mmRngRecEvery",
        rng([float(r["model_over_sim"]) for r in recorded]),
        "results/raw/matched_check_2026-11-29.csv",
    )
    m.add("mmRecCells", len(recorded), "results/raw/matched_check_2026-11-29.csv")
    moved = {_key(r): r for r in chk}
    shifts = [
        (float(moved[_key(r)]["sim"]) - float(r["sim"])) / float(moved[_key(r)]["sim_se"])
        for r in recorded
    ]
    for form, ftag in (("few", "Few"), ("many", "Many")):
        mine = [x for x, r in zip(shifts, recorded, strict=True) if r["form"] == form]
        m.add(
            f"mmShift{ftag}",
            f"${min(mine):+.1f}$ to ${max(mine):+.1f}$",
            "results/raw/matched_check_2026-11-29.csv; results/raw/matched_check.csv",
        )

    many_all_half = [
        float(r["model_over_sim"])
        for r in chk
        if r["form"] == "many" and r["hypothesis"] == "H-all" and float(r["occupancy"]) > 0.4
    ]
    m.add("mmManyAllShort", f"{100 * (1 - min(many_all_half)):.0f}", src)
    mean_all = sel("few", "H-all", "mean_only_over_sim") + sel(
        "many", "H-all", "mean_only_over_sim"
    )
    m.add("mmMeanAllShort", f"{100 * (1 - min(mean_all)):.0f}", src)

    def cell(case: str, hyp: str, occ: float) -> dict[str, str]:
        (r,) = [
            r
            for r in chk
            if r["case"] == case
            and r["hypothesis"] == hyp
            and abs(float(r["occupancy"]) - occ) < 0.02
        ]
        return r

    for hyp, tag in (("H-all", "All"), ("standard", "Std"), ("H-post", "Post")):
        r = cell("30 x pi4", hyp, 0.5)
        m.add(f"mmSplit{tag}Same", pct(float(r["sim_tie_same"]), 2), src)
        m.add(f"mmSplit{tag}Other", pct(float(r["sim_tie_other"]), 2), src)
    shares = [
        float(r["sim_tie_same"]) / (float(r["sim_tie_same"]) + float(r["sim_tie_other"]))
        for r in chk
        if r["hypothesis"] == "H-all"
    ]
    m.add("mmShareSameAll", rng([100 * s for s in shares], 0), src)

    trio = [r for r in chk if r["case"] == "trio pi4 pi4 pi3"]
    sep = [
        float(a["model"]) / float(b["model"])
        for a in trio
        if a["hypothesis"] == "H-all"
        for b in trio
        if b["hypothesis"] == "H-post" and b["fps"] == a["fps"]
    ]
    m.add("mmTrioSep", rng(sep), src)
    m.add(
        "mmTrioLoads",
        ", ".join(f"{float(r['fps']):g}" for r in trio if r["hypothesis"] == "H-all"),
        src,
    )
    m.add(
        "mmTrioOcc", rng([float(r["occupancy"]) for r in trio if r["hypothesis"] == "H-all"]), src
    )

    wide_rec = rows(RAW / "matched_delta15_2026-11-29.csv")  # before the simulation fix
    m.add(
        "mmWideRecMax",
        f"{100 * (max(float(r['model_over_sim']) for r in wide_rec) - 1):.0f}",
        "results/raw/matched_delta15_2026-11-29.csv",
    )
    wide = rows(RAW / "matched_delta15.csv")
    for hyp, tag in READINGS:
        m.add(
            f"mmWide{tag}",
            rng([float(r["model_over_sim"]) for r in wide if r["hypothesis"] == hyp]),
            "results/raw/matched_delta15.csv",
        )


def input_numbers(m: Macros) -> None:
    src = "results/raw/c1_c1_2026-11-27.csv (via analysis/matched_check.py)"
    c1 = mc.c1_shapes()
    (q4, w4, d4), (q3, w3, d3) = c1["pi4"], c1["pi3"]
    m.add("mmQzeroFour", pct(q4), src)
    m.add("mmWmOneFour", w4, src)
    m.add("mmDFour", f"{d4 * 1e6:.0f}", src)
    m.add("mmQzeroThree", pct(q3), src)
    m.add("mmWmOneThree", w3, src)
    m.add("mmDThree", f"{d3 * 1e6:.0f}", src)
    m.add("mmOffset", f"{(d3 - d4) * 1e6:.0f}", src)
    pi4 = mc.radios("H-all")["pi4"][0]
    post = mc.radios("H-post")["pi4"][0]
    m.add("mmMeanAll", f"{pi4.mean_slots:.2f}", src)
    m.add("mmMeanPost", f"{post.mean_slots:.2f}", src)
    m.add("mmGeoZero", f"{100 / (1 + pi4.mean_slots):.0f}", src)
    k0 = ms.kappa(pi4, 0, pi4, mc.SLOT, mc.DELTA)
    same = sum(q * ms.kappa(pi4, k, pi4, mc.SLOT, mc.DELTA) for k, q in enumerate(pi4.p_defer))
    left = ms.kappa_left(pi4, pi4, mc.SLOT, mc.DELTA)
    m.add("mmKapZero", f"{k0:.3f}", src)
    m.add("mmKapSame", f"{same:.3f}", src)
    m.add("mmKapLeft", f"{left:.4f}", src)
    m.add("mmKapRatio", f"{same / left:.1f}", src)
    early = mc.radios("H-all early")["pi4"][0]
    m.add("mmKapLeftEarly", f"{ms.kappa_left(early, early, mc.SLOT, mc.DELTA):.4f}", src)
    post_e = mc.radios("H-post early")["pi4"][0]
    m.add("mmZeroPostEarly", pct(post_e.p_defer[0]), src)
    m.add("mmZeroPost", pct(post.p_defer[0]), src)


def gap_numbers(m: Macros) -> None:
    src = "results/raw/matched_fs_gap.csv"
    g = rows(RAW / "matched_fs_gap.csv")
    for std, tag in (("80211b", "B"), ("80211a", "A")):
        mine = [r for r in g if r["standard"] == std]
        m.add(f"mmTieGap{tag}", rng([100 * float(r["tie_gap"]) for r in mine]), src)
        (w,) = {r["w"] for r in mine}
        three = [float(r["tie_gap"]) for r in mine if r["m"] == "1"]
        if any(abs(t - 1 / int(w)) > 1e-12 for t in three):
            raise AssertionError("at N = 3 the per-count gap must be exactly 1/W")
        m.add(f"mmW{tag}", w, src)
    m.add("mmLossGap", rng([100 * float(r["loss_gap"]) for r in g], 1), src)
    m.add("mmFsErr", signed_rng([float(r["fs_err"]) for r in g]), src)
    m.add("mmMatchedErr", signed_rng([float(r["matched_err"]) for r in g]), src)
    m.add("mmFsCells", len(g), src)


def cross_numbers(m: Macros) -> None:
    src = "results/raw/matched_crosscheck.csv"
    (c,) = rows(RAW / "matched_crosscheck.csv")
    (r,) = [
        r
        for r in rows(RAW / "matched_check.csv")
        if r["case"] == c["case"] and r["hypothesis"] == c["hypothesis"] and r["fps"] == c["fps"]
    ]
    m.add("mmCrossHand", pct(float(c["hand_loss"]), 4), src)
    m.add("mmCrossModule", pct(float(c["module_loss"]), 4), src)
    m.add(
        "mmCrossDiff",
        f"{abs(float(c['hand_loss']) / float(c['module_loss']) - 1):.0e}".replace(
            "e-", r"\times10^{-"
        )
        + "}",
        src,
    )
    m.add("mmCrossSim", pct(float(r["sim"]), 3), "results/raw/matched_check.csv")
    m.add("mmCrossSimSe", pct(float(r["sim_se"]), 3), "results/raw/matched_check.csv")
    m.add("mmCrossFresh", pct(float(c["fresh_sim"]), 3), src)
    m.add("mmCrossFreshSe", pct(float(c["fresh_sim_se"]), 3), src)
    m.add("mmCrossFreshSeeds", c["fresh_seeds"].replace("-", "--"), src)
    m.add("mmCrossFps", f"{float(c['fps']):g}", src)


def next_numbers(m: Macros) -> None:
    """U-M1's design and C2's scoring constants, from their code."""
    import c2_predict as c2
    import um1

    m.add("mmUmCases", len(um1.CELLS), "analysis/um1.py")
    m.add("mmUmCells", len(um1.CELLS) * len(um1.READINGS), "analysis/um1.py")
    m.add("mmUmSeeds", f"{um1.SEEDS.start}--{um1.SEEDS.stop - 1}", "analysis/um1.py")
    scored = rows(RAW / "um1_scored.csv")
    ratios = [float(r["model_over_sim"]) for r in scored]
    m.add("mmUmHeld", sum(r["held"] == "1" for r in scored), "results/raw/um1_scored.csv")
    m.add("mmUmRange", rng(ratios, 3), "results/raw/um1_scored.csv")
    all_many = [
        float(r["model_over_sim"])
        for r in scored
        if r["form"] == "many" and r["reading"].startswith("H-all") and r["pi3"] == "0"
    ]
    m.add("mmUmAllMany", rng(all_many, 3), "results/raw/um1_scored.csv")
    closest = min(scored, key=lambda r: 0.10 - abs(float(r["model_over_sim"]) - 1))
    m.add("mmUmClosest", f"{float(closest['model_over_sim']):.3f}", "results/raw/um1_scored.csv")
    m.add(
        "mmUmClosestSe",
        f"{100 * float(closest['sim_se']) / float(closest['sim']):.1f}",
        "results/raw/um1_scored.csv",
    )
    fresh = {(r["cell"], r["reading"]): r for r in rows(RAW / "um1_fresh.csv")}
    again = fresh[(closest["cell"], closest["reading"])]
    m.add("mmUmClosestFresh", f"{float(again['model_over_sim']):.3f}", "results/raw/um1_fresh.csv")
    m.add("mmCtwoLR", f"{c2.LR_MIN:g}", "analysis/c2_predict.py")
    m.add("mmCtwoLoad", f"{max(c2.LOADS):g}", "analysis/c2_predict.py")


def c2_table(tab: Path) -> None:
    """C2's predicted slot-0 shares at the higher load, from results/raw/c2_predicted.csv."""
    import c2_predict as c2

    rows_ = rows(RAW / "c2_predicted.csv")
    load = max(c2.LOADS)
    mine = [r for r in rows_ if float(r["fps"]) == load]
    cols = [
        ("pi4", "defer_fresh"),
        ("pi4", "defer_frozen"),
        ("pi3", "defer_fresh"),
        ("pi3", "defer_frozen"),
    ]
    body = []
    for rd in c2.READINGS:
        cells = []
        for typ, kind in cols:
            zero = [
                float(r["prob"])
                for r in mine
                if r["reading"] == rd
                and r["type"] == typ
                and r["kind"] == kind
                and r["slot"] == "0"
            ]
            cells.append(f"{100 * zero[0]:.1f}" if zero else "0.0")
        body.append(f"{rd} & " + " & ".join(cells) + " \\\\")
    thr = []
    for typ, kind in cols:
        t = {r["threshold"] for r in mine if r["type"] == typ and r["kind"] == kind}
        thr.append(f"{float(t.pop()):.3f}" if t and typ in c2.FIT_TYPES else "--")
    body.append("\\midrule\nthreshold & " + " & ".join(thr) + " \\\\")
    write_table(
        tab.parent,
        "c2",
        "reading & Pi 4 fresh & Pi 4 frozen & Pi 3 fresh & Pi 3 frozen",
        body,
        "lrrrr",
    )


def survey_numbers(m: Macros) -> None:
    src = "docs/reports/2026-11-29_matched_model/survey_log.csv"
    log = rows(DOC / "survey_log.csv")
    m.add("mmScreened", len(log), src)
    m.add("mmIncluded", sum(r["decision"] == "included" for r in log), src)
    m.add("mmExcluded", sum(r["decision"] == "excluded" for r in log), src)
    m.add("mmExcludedRead", sum(r["reason"].startswith("after reading") for r in log), src)


# ------------------------------------------------------------------------------------------ tables
def write_table(
    out: Path, name: str, head: str, body: list[str], cols: str, long: bool = False
) -> None:
    tab = out / "tables"
    tab.mkdir(parents=True, exist_ok=True)
    if long:
        text = (
            f"\\begin{{longtable}}{{{cols}}}\n\\caption{{\\longcap}}\\\\\n\\toprule\n{head}\\\\\n"
            "\\midrule\n\\endfirsthead\n\\toprule\n" + head + "\\\\\n\\midrule\n\\endhead\n"
            "\\bottomrule\n\\endlastfoot\n" + "\n".join(body) + "\n\\end{longtable}\n"
        )
    else:
        text = (
            f"\\begin{{tabular}}{{{cols}}}\n\\toprule\n{head}\\\\\n\\midrule\n"
            + "\n".join(body)
            + "\n\\bottomrule\n\\end{tabular}\n"
        )
    (tab / f"{name}.tex").write_text("% generated by analysis/matched_numbers.py\n" + text)


def case_name(r: dict[str, str]) -> str:
    c = r["case"].replace(" x ", r"\,$\times$\,").replace("pi4", "Pi\\,4")
    return c.replace("trio Pi\\,4 Pi\\,4 pi3", "trio (2 Pi\\,4 + Pi\\,3)")


def tables(out: Path) -> None:
    chk = rows(RAW / "matched_check.csv")
    old = {
        (r["form"], r["case"], r["hypothesis"], r["fps"]): float(r["model"])
        for r in rows(RAW / "matched_check_unsplit.csv")
    }
    body, last = [], None
    for r in chk:
        key = (r["form"], r["case"], r["fps"])
        if last is not None and key != last:
            body.append("\\addlinespace[2pt]")
        last = key
        hyp = r["hypothesis"]
        if hyp == "H-all":
            first_s = f"{old[_key(r)] / float(r['sim']):.2f}"
        else:
            first_s = "--" if hyp.endswith("early") else "="
        sim = f"{pct(float(r['sim']), 3)}\\,$\\pm$\\,{pct(float(r['sim_se']), 3)}"
        body.append(
            f"{r['form']} & {case_name(r)} & {float(r['occupancy']):.2f} & "
            f"{RULE_NAME[r['hypothesis']]} & {pct(float(r['model']), 3)} & {sim} & "
            f"\\textbf{{{float(r['model_over_sim']):.2f}}} & {first_s} & "
            f"{float(r['mean_only_over_sim']):.2f} \\\\"
        )
    write_table(
        out,
        "check",
        "form & stations & $u$ & rule & model (\\%) & simulated (\\%) & ratio & "
        "first form & mean-only",
        body,
        "llrlrrrrr",
        long=True,
    )

    body = []
    for r in chk:
        if r["hypothesis"] != "H-all":
            continue
        s, o = float(r["sim_tie_same"]), float(r["sim_tie_other"])
        body.append(
            f"{r['form']} & {case_name(r)} & {float(r['occupancy']):.2f} & {pct(s, 3)} & "
            f"{pct(o, 3)} & {100 * s / (s + o):.0f} \\\\"
        )
    write_table(
        out,
        "split",
        "form & stations & $u$ & same period (\\%) & other periods (\\%) & same share (\\%)",
        body,
        "llrrrr",
    )

    body = []
    for r in rows(RAW / "matched_fs_gap.csv"):
        body.append(
            f"{r['cell']} & {r['m']} & {100 * float(r['tie_gap']):.2f} & "
            f"{pct(float(r['fs_loss']), 3)} & {pct(float(r['matched_loss']), 3)} & "
            f"{pct(float(r['ns3_loss']), 3)} & ${100 * float(r['fs_err']):+.1f}$ & "
            f"${100 * float(r['matched_err']):+.1f}$ \\\\"
        )
    write_table(
        out,
        "fsgap",
        "cell & $m$ & tie gap (\\%) & FS (\\%) & matched (\\%) & ns-3 (\\%) & "
        "FS err.\\ (\\%) & matched err.\\ (\\%)",
        body,
        "lrrrrrrr",
    )

    body = []
    for r in rows(DOC / "survey_log.csv"):
        if r["decision"] != "included":
            continue
        doi = r["doi"]
        link = (
            doi
            if doi.startswith("arXiv")
            else f"\\href{{https://doi.org/{doi}}}{{\\nolinkurl{{{doi}}}}}"
        )
        lead = re.match(r"((?:Q\d[ ,]*)+):\s*", r["reason"])
        qs = r["questions"] or (lead.group(1).replace(",", " ").strip() if lead else "--")
        why = r["reason"][lead.end() :] if lead else r["reason"]
        body.append(
            f"{r['year']} & {tex_escape(r['title'])} & {link} & {qs} & {tex_escape(why)} \\\\"
        )
    body.sort()
    write_table(
        out,
        "survey",
        "year & title & DOI & Q & what it gives",
        body,
        "rp{4.2cm}p{3.1cm}lp{4.6cm}",
        long=True,
    )


def collect() -> list[tuple[str, str, str]]:
    m = Macros()
    input_numbers(m)
    check_numbers(m)
    gap_numbers(m)
    cross_numbers(m)
    survey_numbers(m)
    next_numbers(m)
    names = [n for n, _v, _s in m.items]
    if len(names) != len(set(names)):
        raise AssertionError("a macro is defined twice")
    return m.items


def write(out: Path) -> list[tuple[str, str, str]]:
    """numbers.tex, provenance.csv and tables/*.tex into `out` (main: the document's folder)."""
    items = collect()
    out.mkdir(parents=True, exist_ok=True)
    tex = ["% generated by analysis/matched_numbers.py: do not edit"]
    tex += [f"\\newcommand{{\\{n}}}{{{v}}}" for n, v, _s in items]
    (out / "numbers.tex").write_text("\n".join(tex) + "\n")
    with (out / "provenance.csv").open("w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(["macro", "value", "source"])
        w.writerows(items)
    tables(out)
    c2_table(out / "tables")
    return items


def main() -> None:
    show: Callable[[tuple[str, str, str]], str] = lambda t: f"{t[0]:20s} {t[1]}"  # noqa: E731
    print("\n".join(show(t) for t in write(DOC)))


if __name__ == "__main__":
    main()

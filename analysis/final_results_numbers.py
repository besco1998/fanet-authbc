#!/usr/bin/env python3
"""The numbers and tables of the final-results report (docs/reports/2026-12-11_final_results/).

The report prints no result typed by hand. It inputs the paper's generated `paper/numbers.tex` and
this script's `numbers.tex`, which holds only what the paper does not define yet:
* the new hardware numbers, from `paper_numbers.hardware_sessions` and `hardware_models` (one
  source for both documents; once the paper's own list includes them, they are taken from there
  and not written twice);
* a few numbers only the report prints.

It also writes three tables:
* `tab_attempts.tex`: every registration aimed at the four-radio ratio, what each reached, and
  the deciding value read from its score file. A void run's ratio is never printed.
* `tab_hs2.tex`: HS2's points and W1ad's crossing points, measured against registered.
* `tab_registrations.tex`: every row of `predictions/README.md`, with the verdict as the index
  states it (its first bold phrase, else its first clause).

`provenance.csv` names each macro's source.

    python analysis/final_results_numbers.py            # write
    python analysis/final_results_numbers.py --check    # exit 1 if any output is stale
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "src"), str(REPO / "analysis")]

import paper_numbers as pn  # noqa: E402

OUT = REPO / "docs" / "reports" / "2026-12-11_final_results"
RAW = REPO / "results" / "raw"
INDEX = REPO / "predictions" / "README.md"
AS_OF = "2026-12-11"            # the report's date: a later registration is not part of it

SHARED = (pn.hardware_sessions, pn.hardware_models)

# Every registration aimed at the four-radio ratio, in order. Each row: registration, date, setup,
# what it reached, and either a score file with the (what, group) row whose value decided it, or
# None where no long run exists. The script checks each score file's session verdict against the
# row's kind; kinds: valid, void, partial (a valid session that did not measure the ratio), none.
NOVEMBER = "three Pis, the TP-Link on Blue 2"
FOUR_PIS = "four Pis (node 4 a Pi 3 B+)"
DECEMBER = "three Pis, the TP-Link on the Pi 3 B+"
ATTEMPTS: tuple[tuple[str, str, str, str, str, str | None, tuple[str, str] | None], ...] = (
    ("W1f", "5 Nov", NOVEMBER, "partial", "AUTHBC's crossing only; per-record's not determined",
     "w1f_w1f_2026-11-05.csv", None),
    ("W1g", "6 Nov", NOVEMBER, "void", "senders not balanced (V5)",
     "w1g_w1g_2026-11-06.csv", ("senders balanced (V5)", "A31")),
    ("W1h", "6 Nov", NOVEMBER, "void", "senders not balanced (V5)",
     "w1h_w1h_2026-11-06_a2.csv", ("senders balanced (V5)", "A31")),
    ("W1i", "6 Nov", NOVEMBER, "none", "five preflights, none balanced", None, None),
    ("W1j", "6 Nov", NOVEMBER, "valid", "", "w1i_w1j_2026-11-06_run.csv", None),
    ("W1k", "6 Nov", NOVEMBER, "valid", "", "w1i_w1k_2026-11-06_run.csv", None),
    ("W1l", "8 Nov", NOVEMBER, "none", "preflight NO-GO on balance", None, None),
    ("W1m", "8 Nov", NOVEMBER, "none", "not balanced in six tuning steps", None, None),
    ("W1n s1", "8 Nov", NOVEMBER, "void", "senders not balanced (V5)",
     "w1i_w1n_2026-11-08_s1_run.csv", ("senders balanced (V5)", "A31")),
    ("W1n s2", "8 Nov", NOVEMBER, "valid", "", "w1i_w1n_2026-11-08_s2_run.csv", None),
    ("W1n s3", "8 Nov", NOVEMBER, "none", "ended in tuning: node 4 heard too little", None, None),
    ("W1o", "8 Nov", NOVEMBER, "none", "not run: Blue 2 off the LAN after a power cut", None,
     None),
    ("W1t", "6 Dec", FOUR_PIS, "none", "not balanced in six tuning steps", None, None),
    ("W1u", "6 Dec", FOUR_PIS, "none", "not balanced in six tuning steps", None, None),
    ("W1v", "6 Dec", FOUR_PIS, "none", "NO-GO: the Pi 3 B under-voltage", None, None),
    ("W1w", "6 Dec", FOUR_PIS, "none", "not balanced in six tuning steps", None, None),
    ("W1x", "7 Dec", FOUR_PIS, "none", "NO-GO: the Pi 3 B under-voltage", None, None),
    ("W1y", "7 Dec", FOUR_PIS, "none", "NO-GO: the Pi 3 B under-voltage", None, None),
    ("W1z", "7 Dec", FOUR_PIS, "none", "not balanced in six tuning steps", None, None),
    ("W1aa", "7 Dec", DECEMBER, "void", "the run's own gate failed",
     "w1aa_w1aa_2026-12-07_run.csv", ("gate (decides whether this run is the session)", "ABORT")),
    ("W1ab", "9 Dec", DECEMBER + ", T70", "void", "node 4 left the Pis' cell during the run",
     "w1ab_w1ab_2026-12-09_run1.csv", None),
    ("W1ac", "9 Dec", DECEMBER + ", T70", "valid", "", "w1ac_w1ac_2026-12-09_run1.csv", None),
    ("W1ad", "10 Dec", DECEMBER + ", T70 fixed in advance", "valid", "",
     "w1ad_w1ad_2026-12-10_run1.csv", None),
)
KIND = {"valid": "valid", "void": "void", "partial": "valid"}

# Plain text of the index -> LaTeX. Characters the report's fonts cannot set are written as math.
UNICODE = {"×": r"$\times$", "−": "$-$", "≤": r"$\le$", "≥": r"$\ge$", "…": r"\ldots{}",
           "→": r"$\to$", "±": r"$\pm$", "µ": r"$\mu$", "κ": r"$\kappa$", "σ": r"$\sigma$",
           "Δ": r"$\Delta$", "≈": r"$\approx$", "’": "'", "‘": "`", "“": "``", "”": "''",
           "–": "--", "—": "---", "⚠️": "", "⚠": "", "·": r"$\cdot$", "β": r"$\beta$",
           "ε": r"$\varepsilon$", "γ": r"$\gamma$", "δ": r"$\delta$", "Γ": r"$\Gamma$",
           "ρ": r"$\rho$", "λ": r"$\lambda$", "Λ": r"$\Lambda$", "√": r"$\surd$", "°": r"$^\circ$",
           "₀": r"$_0$", "₁": r"$_1$", "₂": r"$_2$", "²": r"$^2$", " ": r"\,", " ": r"\,"}


def tex(text: str) -> str:
    """Markdown cell text as LaTeX: code spans to typewriter, emphasis dropped, struck text
    (a retracted value in the index) left out, special characters escaped."""
    text = re.sub(r"~~.*?~~", "", text)
    text = text.replace("**", "").replace("\\|", "|")
    parts = re.split(r"`([^`]*)`", text)
    out = []
    for i, part in enumerate(parts):
        for a, b in (("\\", r"\textbackslash{}"), ("&", r"\&"), ("%", r"\%"), ("#", r"\#"),
                     ("_", r"\_"), ("$", r"\$"), ("{", r"\{"), ("}", r"\}"), ("^", r"\^{}"),
                     ("~", r"\~{}")):
            part = part.replace(a, b)
        for a, b in UNICODE.items():
            part = part.replace(a, b)
        out.append(rf"\texttt{{{part}}}" if i % 2 else part)
    return "".join(out).strip()


def verdict(outcome: str, limit: int = 150) -> str:
    """The index's verdict: its first bold phrase, else its text up to the first clause break."""
    outcome = re.sub(r"~~.*?~~", "", outcome)
    m = re.search(r"\*\*(.+?)\*\*", outcome)
    text = m.group(1) if m else re.split(r"(?<=[^\d]);|: |\. ", outcome, maxsplit=1)[0]
    text = text.strip().rstrip(".;:,")
    if len(text) > limit:
        cut = text[:limit].rsplit(" ", 1)[0]
        text = cut.rstrip(".;:,(") + " …"
    return text


def index_rows() -> list[tuple[str, str, str]]:
    """(registration, where it was registered, verdict) for every row of the index registered by
    the report's date. The index keeps growing; the report is a record of that day."""
    out = []
    for line in INDEX.read_text(encoding="utf-8").splitlines():
        if not line.startswith("| `"):
            continue
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip().strip("|"))]
        dates = re.findall(r"20\d\d-\d\d-\d\d", cells[-2])
        if not dates:
            raise ValueError(f"{cells[0]}: the index row gives no registration date")
        if dates[0] > AS_OF:
            continue
        names = ", ".join(n.removesuffix(".md") for n in re.findall(r"`([^`]+)`", cells[0]))
        out.append((names, cells[-2], verdict(cells[-1])))
    return out


def registrations_table() -> str:
    rows = index_rows()
    # A file name such as CONTENTION_HW_FRAMEBURST_EXPECTATIONS is one word to TeX and overruns
    # its column; a break is allowed after each underscore.
    body = [rf"{tex(n).replace(chr(92) + '_', chr(92) + '_' + chr(92) + 'allowbreak{}')} & "
            rf"{tex(w)} & {tex(v)} \\" for n, w, v in rows]
    return "\n".join(["% GENERATED by analysis/final_results_numbers.py from predictions/README.md",
                      *body]) + "\n"


def attempts() -> tuple[str, dict[str, str]]:
    lines = ["% GENERATED by analysis/final_results_numbers.py from the score files named here"]
    counts = {"valid": 0, "void": 0, "partial": 0, "none": 0}
    for run, date, setup, kind, why, name, decided in ATTEMPTS:
        counts[kind] += 1
        ratio, value = "", ""
        if name is not None:
            table = pn.rows(RAW / name)
            got = pn.one(table, what="session")["group"].lower()
            if got != KIND[kind]:
                raise ValueError(f"{run}: the table says {kind}, {name} says {got}")
            if kind == "valid":
                ratio = pn.f(pn.one(table, what="ratio", group="AUTHBC/per-record")["measured"], 4)
            if decided is not None:
                value = pn.f(pn.one(table, what=decided[0], group=decided[1])["measured"], 3)
        elif kind != "none":
            raise ValueError(f"{run}: a long run needs its score file")
        reached = {"valid": "valid session", "void": "long run, void", "none": "no long run",
                   "partial": "valid session"}[kind]
        detail = why + (rf" ({value}$\times$)" if value else "")
        lines.append(rf"{run} & {date} & {setup} & {reached} & {detail} & {ratio} \\")
    n = len(ATTEMPTS)
    regs = len({a[0].split()[0] for a in ATTEMPTS})
    return "\n".join(lines) + "\n", {
        "frAttemptRegs": str(regs), "frAttemptRows": str(n),
        "frAttemptValid": str(counts["valid"]), "frAttemptVoid": str(counts["void"]),
        "frAttemptNone": str(counts["none"])}


def hs2_table() -> str:
    """HS2's points in load order: run, offered load, loss less b measured and registered,
    measured/model, and the verdict (scored points) or `reported`."""
    load = {r["label"]: r["offered_load"] for r in pn.rows(RAW / "hs2_predictions.csv")}
    run = {"hs2_2026-12-10_L_run1": "L", "hs2_2026-12-10_M_run1": "M",
           "w1ad_2026-12-10_run1": "W1ad"}
    rows = [r for r in pn.rows(RAW / "hs2_summary_w1ad_2026-12-10_run1.csv")
            if r["what"] in ("HS2-1", "point (reported)")]
    rows.sort(key=lambda r: (r["group"][0], float(load[r["group"]])))
    lines = ["% GENERATED by analysis/final_results_numbers.py from "
             "results/raw/hs2_summary_w1ad_2026-12-10_run1.csv and hs2_predictions.csv"]
    for r in rows:
        share = float(r["measured"]) / float(r["predicted"])
        verdict_ = {"True": "held", "False": "missed"}.get(r["held"], "reported")
        lines.append(rf"{r['group']} & {run[r['note_run']]} & {pn.f(load[r['group']], 2)} & "
                     rf"{pn.f(100 * float(r['measured']), 2)} & "
                     rf"{pn.f(100 * float(r['predicted']), 2)} & {pn.f(share, 2)} & {verdict_} \\")
    return "\n".join(lines) + "\n"


def report_only() -> dict[str, str]:
    """Numbers only the report prints."""
    v1a = [r for r in pn.rows(RAW / "v1a_v1a_2026-11-28.csv") if r["what"] == "point"]
    times = [float(r["loss"]) / float(r["finite"]) for r in v1a]
    hs2 = pn.rows(RAW / "hs2_summary_w1ad_2026-12-10_run1.csv")
    low = [float(r["measured"]) / float(r["predicted"]) for r in hs2
           if r["what"] == "point (reported)"]
    if len(low) != 4:
        raise ValueError("the text says HS2 reported four low points")
    rows = index_rows()
    return {"vaTimesLo": pn.f(min(times), 2), "vaTimesHi": pn.f(max(times), 2),
            "hsTwoLowLo": pn.f(min(low), 2), "hsTwoLowHi": pn.f(max(low), 2),
            "frIndexRows": str(len(rows))}


def macros() -> tuple[dict[str, str], dict[str, str], str]:
    """(macros, source of each, the attempts table)."""
    out: dict[str, str] = {}
    source: dict[str, str] = {}
    paper = set(pn.macros())
    for fn in SHARED:
        if fn in pn.SECTIONS:
            continue                    # the paper defines them now; numbers.tex is input
        for k, v in fn().items():
            out[k], source[k] = v, f"analysis/paper_numbers.py {fn.__name__}"
    table, counts = attempts()
    for part, where in ((counts, "the attempts table's score files"),
                        (report_only(), "analysis/final_results_numbers.py report_only")):
        for k, v in part.items():
            out[k], source[k] = v, where
    clash = sorted(set(out) & paper)
    if clash:
        raise ValueError(f"defined in paper/numbers.tex too: {clash}")
    return out, source, table


def render() -> dict[str, str]:
    m, source, attempts_tex = macros()
    numbers = ["% GENERATED by analysis/final_results_numbers.py — do not edit."]
    numbers += [f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(m.items())]
    prov = ["macro,value,source"] + [f"{k},{m[k]},{source[k]}" for k in sorted(m)]
    return {"numbers.tex": "\n".join(numbers) + "\n", "provenance.csv": "\n".join(prov) + "\n",
            "tab_attempts.tex": attempts_tex, "tab_registrations.tex": registrations_table(),
            "tab_hs2.tex": hs2_table()}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true", help="exit 1 if an output is stale")
    args = ap.parse_args()
    files = render()
    if args.check:
        stale = [n for n, t in files.items()
                 if not (OUT / n).exists() or (OUT / n).read_text(encoding="utf-8") != t]
        if stale:
            raise SystemExit(f"stale: {stale}; run analysis/final_results_numbers.py")
        print("final-results report numbers are current")
        return
    OUT.mkdir(parents=True, exist_ok=True)
    for name, text in files.items():
        (OUT / name).write_text(text, encoding="utf-8")
    print(f"wrote {', '.join(files)} in {OUT.relative_to(REPO)}")


if __name__ == "__main__":
    main()

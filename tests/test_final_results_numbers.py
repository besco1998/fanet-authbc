"""The final-results report (docs/reports/2026-12-11_final_results/): its numbers and tables must be
what `analysis/final_results_numbers.py` produces from the stored results today, every number it
prints must be generated, and its tables must cover the records they claim to cover."""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]

import final_results_numbers as fr  # noqa: E402

REPORT = REPO / "docs" / "reports" / "2026-12-11_final_results"


def defined(path: Path) -> set[str]:
    return set(re.findall(r"\\newcommand\{\\(\w+)\}", path.read_text(encoding="utf-8")))


def test_generated_files_match_the_committed_ones() -> None:
    for name, text in fr.render().items():
        assert (REPORT / name).read_text(encoding="utf-8") == text, name


def test_every_result_macro_the_report_uses_is_generated() -> None:
    tex = (REPORT / "results.tex").read_text(encoding="utf-8")
    used = set(re.findall(r"\\([A-Za-z]+)", tex))
    # every camel-case name the report did not define itself is a result
    candidates = {u for u in used if re.fullmatch(r"[a-z]+[A-Z]\w*", u)}
    local = set(re.findall(r"\\newcommand\{\\(\w+)\}", tex))
    known = defined(REPO / "paper" / "numbers.tex") | defined(REPORT / "numbers.tex") | local
    assert candidates - known == set(), sorted(candidates - known)


def test_no_macro_is_defined_by_both_generators() -> None:
    assert defined(REPO / "paper" / "numbers.tex") & defined(REPORT / "numbers.tex") == set()


def test_every_row_of_the_registrations_index_up_to_its_date_is_in_the_appendix() -> None:
    """The report is dated 2026-12-11. Registrations made later (UW1, UT1, 2026-12-20; A6b,
    2026-12-30) are in the index and must not enter it, or a dated record would change under its
    reader."""
    rows = [line for line in (REPO / "predictions" / "README.md").read_text(encoding="utf-8")
            .splitlines() if line.startswith("| `")]
    later = [r for r in rows if r.startswith(("| `UW1.md`", "| `UT1.md`", "| `A6b.md`"))]
    assert len(later) == 3
    index = [r for r in rows if r not in later]
    table = (REPORT / "tab_registrations.tex").read_text(encoding="utf-8").splitlines()[1:]
    assert len(table) == len(index) == int(fr.report_only()["frIndexRows"])


def test_the_attempts_table_counts_agree_and_prints_ratios_of_valid_sessions_only() -> None:
    m, _source, table = fr.macros()
    rows = [line.split("&") for line in table.splitlines()[1:]]
    assert len(rows) == int(m["frAttemptRows"])
    reached = [r[3].strip() for r in rows]
    assert reached.count("long run, void") == int(m["frAttemptVoid"])
    assert reached.count("no long run") == int(m["frAttemptNone"])
    # W1f is valid but determined one crossing; the five valid ratio sessions follow it
    assert reached.count("valid session") == int(m["frAttemptValid"]) + 1
    for r in rows:
        ratio = r[5].removesuffix("\\\\").strip()
        assert bool(ratio) == (r[3].strip() == "valid session" and r[0].strip() != "W1f"), r[0]
    assert {r[0].strip() for r in rows} >= {"W1j", "W1k", "W1n s2", "W1ac", "W1ad"}


def test_tex_escapes_specials_and_strikes_out_retracted_text() -> None:
    assert fr.tex("5 % & a_b #1") == "5 \\% \\& a\\_b \\#1"
    assert fr.tex("Δ ≥ 4 µs") == "$\\Delta$ $\\ge$ 4 $\\mu$s"
    assert fr.tex("held ~~3.31~~ 3.28") == "held  3.28"
    assert fr.tex("`prereg-W1j`") == "\\texttt{prereg-W1j}"


def test_the_verdict_is_the_first_bold_phrase_else_the_first_clause() -> None:
    assert fr.verdict("**Held, 552 of 552**: capture at 12 µs") == "Held, 552 of 552"
    assert fr.verdict("not run; Blue 2 was off") == "not run"

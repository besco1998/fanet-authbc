"""The hardware-matched model document (docs/reports/2026-11-29_matched_model/):
`analysis/matched_numbers.py` must reproduce the committed numbers.tex, provenance.csv and
tables/*.tex byte for byte from the stored results, and every result-like macro the document uses
must be one it generates, so that no number in it can drift from its file or be typed by hand."""

from __future__ import annotations

import re
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]

import matched_numbers  # noqa: E402

DOC = REPO / "docs" / "reports" / "2026-11-29_matched_model"


def test_generated_files_match_the_committed_ones(tmp_path: Path) -> None:
    matched_numbers.write(tmp_path)
    produced = sorted(p.relative_to(tmp_path) for p in tmp_path.rglob("*") if p.is_file())
    assert produced, "the generator wrote nothing"
    for rel in produced:
        assert (tmp_path / rel).read_bytes() == (DOC / rel).read_bytes(), str(rel)
    committed = sorted(p.relative_to(DOC) for p in (DOC / "tables").glob("*.tex"))
    assert committed == [p for p in produced if p.parts[0] == "tables"]


def test_every_macro_is_defined_once_and_has_a_source() -> None:
    found = matched_numbers.collect()
    names = [n for n, _v, _s in found]
    assert len(names) == len(set(names))
    assert all(s for _n, _v, s in found), "every number names its file"


def test_every_result_macro_the_document_uses_is_generated() -> None:
    tex = (DOC / "matched_model.tex").read_text()
    defined = {n for n, _v, _s in matched_numbers.collect()}
    notation = set(re.findall(r"\\newcommand\{\\(\w+)\}", (DOC / "notation.tex").read_text()))
    used = set(re.findall(r"\\(mm[A-Z][A-Za-z]*)", tex))
    assert used, "the document uses no generated number"
    assert not used - defined - notation, sorted(used - defined - notation)


def test_every_equation_is_followed_by_its_source() -> None:
    tex = (DOC / "matched_model.tex").read_text()
    tags = re.findall(r"\\tag\{(H\d+)\}", tex)
    assert tags == [f"H{i}" for i in range(1, len(tags) + 1)], tags
    for tag in tags:
        after = tex.split(f"\\tag{{{tag}}}", 1)[1]
        nxt = after.find("\\tag{")
        assert "\\src{" in (after if nxt < 0 else after[:nxt]), f"({tag}) has no Source line"

"""The long runs behind the four-radio ratio, and what the paper and the thesis say of them."""

from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]

import paper_numbers as gen  # noqa: E402


class TestEveryLongRunIsCountedForItsOwnReason:
    """The review of the final paper (2026-12-26, A2). The paper said ten long runs, five of them
    void on balance. There were twelve: the first gave no ratio, a discarded first attempt was not
    counted, and one void run's adapter had left the cell, which made its balance row fail too."""

    NUMBERS = dict(re.findall(r"\\newcommand\{\\(\w+)\}\{(.*)\}",
                              (REPO / "paper" / "numbers.tex").read_text(encoding="utf-8")))

    def test_the_counts_add_up(self) -> None:
        n = self.NUMBERS
        assert (n["hwLongRuns"], n["hwValidRuns"], n["hwVoidRuns"]) == ("twelve", "five", "six")
        assert (n["hwVoidBalance"], n["hwVoidRate"], n["hwVoidLeft"]) == ("five", "two", "one")
        assert len(gen.VALID_RUNS) + 1 + len(gen.VOID_RUNS) == 12

    def test_the_run_whose_adapter_left_is_not_taken_for_an_unbalanced_one(self) -> None:
        paths = {run: path for run, path, _ in gen.VOID_RUNS}
        assert not gen._balance_failed("W1ab", gen.rows(paths["W1ab"]))
        assert gen._balance_failed("W1aa", gen.rows(paths["W1aa"]))

    def test_a_wrong_reason_stops_the_build(self, monkeypatch: pytest.MonkeyPatch) -> None:
        wrong = tuple((run, path, "balance" if run == "W1ab" else reason)
                      for run, path, reason in gen.VOID_RUNS)
        monkeypatch.setattr(gen, "VOID_RUNS", wrong)
        with pytest.raises(ValueError, match="W1ab"):
            gen._excluded_runs()

    def test_the_paper_and_the_thesis_give_the_same_account(self) -> None:
        for name in ("paper/main.tex", "thesis/ch09_validation.tex"):
            text = (REPO / name).read_text(encoding="utf-8")
            for macro in ("hwLongRuns", "hwVoidRuns", "hwVoidBalance", "hwVoidLeft",
                          "hwVoidRatios", "hwEightRatio"):
                assert f"\\{macro}" in text, (name, macro)
            assert "check made afterwards" in " ".join(text.split())

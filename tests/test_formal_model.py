"""The one Tamarin model of the frame protocol (predictions/A6b.md): it differs from the older model
only by the listed additions, and each broken copy is the change it is named for. The proofs are not
run here: they need Tamarin and several minutes."""
from __future__ import annotations

import csv
import hashlib
import re
import sys
from pathlib import Path

import pytest

FORMAL = Path(__file__).resolve().parents[1] / "formal"
sys.path.insert(0, str(FORMAL))

import check_mutants  # noqa: E402
import compare_models  # noqa: E402

FULL = (FORMAL / "authbc_full.spthy").read_text(encoding="utf-8")
ONE = (FORMAL / "authbc_one.spthy").read_text(encoding="utf-8")


class TestTheModelIsTheOlderOnePlusAdditions:
    def test_nothing_else_differs(self) -> None:
        assert compare_models.compare(FULL, ONE) == []

    def test_all_items_are_compared(self) -> None:
        keys = [k.split() for k, _ in compare_models.items(FULL)]
        count = {kind: sum(kind in k for k in keys) for kind in ("rule", "restriction", "lemma")}
        assert count == {"rule": 11, "restriction": 6, "lemma": 16}

    @pytest.mark.parametrize(("old", "new"), [
        ("Less(%last %+ %1, %seq),", ""),                                    # a rule
        ("==> not (%t << %u)", "==> not (%u << %t)"),                        # a restriction
        ("    ==> #i = #j\"\n\n// With 1", "    ==> #i < #j\"\n\n// With 1"),  # a lemma
        ("#ifdef TIME\n// The receiver's", "#ifdef CLOCK\n// The receiver's"),
        ("\nend\n", "\nrestriction Extra: \"All #i. Tick(%1) @ #i ==> F\"\n\nend\n"),
    ])
    def test_a_change_is_seen(self, old: str, new: str) -> None:
        assert ONE.count(old) == 1
        assert compare_models.compare(FULL, ONE.replace(old, new)) != []

    def test_no_proof_is_skipped(self) -> None:
        code = "\n".join(body for _, body in compare_models.items(ONE))
        assert "sorry" not in code and "axiom" not in code


class TestTheBrokenModels:
    @pytest.mark.parametrize("name", sorted(check_mutants.MUTANTS))
    def test_each_change_applies_and_is_a_change(self, name: str) -> None:
        changes, without_helpers, _ = check_mutants.MUTANTS[name]
        assert compare_models.compare(FULL, check_mutants.broken(ONE, changes, without_helpers))

    def test_a_change_that_does_not_match_stops(self) -> None:
        with pytest.raises(SystemExit):
            check_mutants.broken(ONE, [("no such text", "", 1)], False)


class TestTheStoredProofs:
    """The stored output belongs to the model in the repository, and says what the text says."""

    ROWS = list(csv.DictReader((FORMAL / "proofs" / "authbc_one.csv").open(encoding="utf-8")))
    LEMMAS = re.findall(r"^lemma (\w+)", ONE, re.M)

    def test_every_lemma_has_its_registered_verdict_on_this_very_file(self) -> None:
        expected = {("plain", n): "verified" for n in self.LEMMAS if n != "bounded_delay_freshness"}
        expected |= {("TIME", n): "verified" for n in self.LEMMAS}
        expected["TIME", "delayed_frame_accepted"] = "falsified - no trace found"
        assert {(r["variant"], r["lemma"]): r["verdict"] for r in self.ROWS} == expected
        assert len(self.ROWS) == len(expected) == 43
        assert {r["model_sha256"] for r in self.ROWS} == {hashlib.sha256(
            (FORMAL / "authbc_one.spthy").read_bytes()).hexdigest()}
        assert {r["exit"] for r in self.ROWS} == {"0"}

    @pytest.mark.parametrize("variant", ["plain", "TIME"])
    def test_the_whole_file_gives_the_same_verdicts_and_steps(self, variant: str) -> None:
        log = (FORMAL / "proofs" / f"authbc_one_{variant}.out").read_text(encoding="utf-8")
        summary = log[log.rindex("summary of summaries"):]
        found = re.findall(r"^  (\w+) \([^)]*\): (.*) \((\d+) steps\)$", summary, re.M)
        assert found == [(r["lemma"], r["verdict"], r["steps"]) for r in self.ROWS
                         if r["variant"] == variant]
        assert "sorry" not in log

    def test_each_broken_model_gave_the_expected_verdict(self) -> None:
        with (FORMAL / "proofs" / "mutants.csv").open(encoding="utf-8") as fh:
            rows = list(csv.DictReader(fh))
        assert {(r["mutant"], r["lemma"]): r["verdict"] for r in rows} == {
            (name, lemma): verdict for name, (_, _, lemmas) in check_mutants.MUTANTS.items()
            for lemma, verdict in lemmas.items()}
        for r in rows:
            changes, without_helpers, _ = check_mutants.MUTANTS[r["mutant"]]
            text = check_mutants.broken(ONE, changes, without_helpers)
            assert r["mutant_sha256"] == hashlib.sha256(text.encode()).hexdigest()

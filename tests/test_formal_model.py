"""The one Tamarin model of the frame protocol (predictions/A6b.md): it differs from the older model
only by the listed additions, and each broken copy is the change it is named for. The proofs are not
run here: they need Tamarin and several minutes."""
from __future__ import annotations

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

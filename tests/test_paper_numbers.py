"""The paper prints no typed results (review 2026-10; replaces `test_paper_matches_artifacts.py`).

**Why this file exists, and what it replaced.** The previous paper typed its numbers into LaTeX,
and 44 tests parsed tables and sentences back out to compare them with the artifacts. That caught
drift one table at a time, after someone had thought to write the parser: a capacity table sat two
audits behind its CSV for weeks, and a count of excluded data rates outlived the arithmetic that
produced it. The rewritten paper has no typed results. Every one is a macro, every macro is
defined in `paper/numbers.tex`, and that file is written by `analysis/paper_numbers.py` from
`results/`. So the question "does the paper match the artifacts" reduces to three checks:

* `numbers.tex` is exactly what the generator writes now, with nothing missing;
* the paper contains no decimal number that is not a parameter;
* the generator's own cross-checks pass — where a sentence states a verdict rather than a number
  ("eight of twelve", "R = 4 does not meet V"), the generator refuses to run if the artifact
  no longer says so.

The remaining tests hold the claims the review found overstated or wrong out of the text.
"""

from __future__ import annotations

import importlib.util
import re
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
PAPER = REPO / "paper"

_spec = importlib.util.spec_from_file_location("paper_numbers",
                                               REPO / "analysis" / "paper_numbers.py")
assert _spec and _spec.loader
gen = importlib.util.module_from_spec(_spec)
sys.modules["paper_numbers"] = gen
_spec.loader.exec_module(gen)

TEX = (PAPER / "main.tex").read_text(encoding="utf-8")
SUPPLEMENT_TEX = (PAPER / "supplement.tex").read_text(encoding="utf-8")
FIG = (PAPER / "fig_system.tex").read_text(encoding="utf-8")
NUMBERS = (PAPER / "numbers.tex").read_text(encoding="utf-8")
DEFINED = dict(re.findall(r"\\newcommand\{\\([A-Za-z]+)\}\{(.*)\}", NUMBERS))


def _uncommented(tex: str) -> str:
    return "\n".join(ln for ln in tex.splitlines() if not ln.lstrip().startswith("%"))


BODY = _uncommented(TEX)
# The side studies are in a supplementary file since 2026-12-28 (plan approved 2026-12-27). A rule
# about what the paper may not say, or how it may say it, holds for both files (PRINTED).
SUPPLEMENT = _uncommented(SUPPLEMENT_TEX)
PRINTED = BODY + "\n" + SUPPLEMENT
# Topic headings (Mohamed, 2026-12-26, replacing the format decision L-01 of 2026-10-27): the
# related-work and limitations sections are named for what they hold
RELATED = "Related Work"
LIMITS = "Limitations of the evidence"


def _ci_index(text: str, needle: str) -> int:
    """Where `needle` starts, ignoring case: the 2026-10-12 rewrite sets run-in labels in Title
    Case ("What Is Protected"), and what these tests hold is the content, not the capitals."""
    return text.lower().index(needle.lower())


def _section(title: str) -> str:
    """The text of the section or subsection `title`, ignoring case, up to the next heading of
    either level. Since the Springer Nature layout (2026-10-27) most units of the old paper are
    subsections, with sentence-case titles."""
    start = BODY.lower().index(f"section{{{title.lower()}}}")
    nxt = min((i for i in (BODY.find("\\section", start + 10), BODY.find("\\subsection",
                                                                          start + 10)) if i > 0),
              default=len(BODY))
    return BODY[start:nxt]


def _whole_section(title: str) -> str:
    """The text of the section `title` with all its subsections."""
    start = BODY.lower().index(f"\\section{{{title.lower()}}}")
    end = BODY.find("\\section{", start + 10)
    return BODY[start:end if end > 0 else len(BODY)]


def _abstract() -> str:
    return BODY[BODY.index("\\abstract{"):BODY.index("\\keywords{")]


class TestNumbersAreGenerated:
    def test_numbers_tex_is_what_the_generator_writes(self) -> None:
        gen.MISSING.clear()
        fresh = gen.render()
        assert not gen.MISSING, f"no artifact holds: {sorted(set(gen.MISSING))}"
        assert fresh == NUMBERS, "paper/numbers.tex is stale — run analysis/paper_numbers.py"

    def test_no_value_is_a_placeholder(self) -> None:
        assert not [k for k, v in DEFINED.items() if "?" in v]

    def test_every_generated_number_is_used(self) -> None:
        """A number nobody prints is a number nobody will notice going wrong.

        The thesis reads the same file (`make thesis` copies it), so a macro may be its alone.
        """
        thesis = "".join(p.read_text(encoding="utf-8") for p in (REPO / "thesis").glob("ch*.tex"))
        used = set(re.findall(r"\\([A-Za-z]+)", TEX + SUPPLEMENT_TEX + FIG + thesis))
        assert not sorted(set(DEFINED) - used)

    def test_the_thesis_uses_no_number_the_generator_does_not_define(self) -> None:
        """A thesis macro that looks like a result but is not generated fails the build."""
        thesis = "".join(p.read_text(encoding="utf-8") for p in (REPO / "thesis").glob("*.tex"))
        prefixes = ("nmax", "nsat", "bpr", "frm", "cert", "fld", "hdr", "loss", "px", "lora",
                    "hw", "val", "ratio", "save", "ncpu", "cpu", "ex", "en", "fr")
        looks_generated = {u for u in re.findall(r"\\([A-Za-z]+)", thesis)
                           if u.startswith(prefixes) and any(c.isupper() for c in u)}
        stray = sorted(looks_generated - set(DEFINED) - {"frontmatter", "enspace", "ensuremath"})
        assert not stray, stray

    def test_the_paper_loads_the_generated_file(self) -> None:
        assert "\\input{numbers}" in BODY and "\\input{numbers}" in SUPPLEMENT


class TestNoTypedResults:
    # Parameters, thresholds and names of standards. Anything else with a decimal point is a
    # result and must be a macro.
    ALLOWED = {"0.05", "0.95", "0.02", "0.01", "0.2", "2.5", "97.5", "802.11", "802.15", "3.48",
               "22.125"}                       # 3GPP TS 22.125 (review of 2026-10-27, S-21)

    def test_every_decimal_in_the_text_is_a_parameter(self) -> None:
        # in the figure source a length ("1.10cm") or a coordinate ("(0,1.62)") places a box
        drawing = re.sub(r"\(\s*[\d.]+\s*,\s*[\d.]+\s*\)", "", FIG)
        # a requirement of a standard is named by its clause, "R-5.2.2-010"; that form only
        text = re.sub(r"\bR-\d+\.\d+\.\d+-\d{3}\b", "", PRINTED)
        # a source's own equation number, "\\cite[Eq.~(3.4)]{...}"; inside a citation only
        text = re.sub(r"\\cite\[Eq\.~\(\d+\.\d+\)\]", "", text)
        found = {m.group(0) for m in
                 re.finditer(r"(?<![A-Za-z])\d+\.\d+(?!\d*(?:cm|pt|em))", text + drawing)}
        assert not sorted(found - self.ALLOWED), (
            "typed results in the paper; define them in analysis/paper_numbers.py instead")

    def test_tables_hold_macros_not_numbers(self) -> None:
        for label in ("tab:ladder", "tab:ladder-all", "tab:loss", "tab:fresh", "tab:conditions",
                      "tab:capacityall", "tab:cost", "tab:energy", "tab:excl", "tab:phy"):
            start = PRINTED.index(f"\\label{{{label}}}")
            table = PRINTED[start:PRINTED.index("\\end{tabular}", start)]
            rows = [ln for ln in table.splitlines() if "&" in ln and ln.rstrip().endswith("\\\\")]
            assert rows, label
            cells = [c.strip() for ln in rows for c in ln.removesuffix("\\\\").split("&")]
            typed = [c for c in cells if re.fullmatch(r"[\d.,]{3,}", c)]
            assert not typed, f"{label} has typed cells {typed}"


class TestWhatTheReviewFoundIsNotInTheText:
    @pytest.mark.parametrize("phrase", [
        "Hardware Validation",          # the title promised a validation the paper does not hold
        "blockchain-grade",
        "Citation integrity",           # a claim that belongs in a check that runs
        "four of seven", "three of seven",   # the data-rate count was of seven; there are twelve
        "misses by six",
        "integer-keyed header",         # "…rescues DR3": withdrawn, audit F47
        "58.7",                         # the saving of a design that did not meet V (F46)
        "pre-registered",               # process history: methods paper and thesis (R12)
        "we resist", "honestly", "the honest", "honest answer",
    ])
    def test_phrase_is_gone(self, phrase: str) -> None:
        assert phrase.lower() not in PRINTED.lower()

    def test_the_wrong_attributions_are_gone(self) -> None:
        assert not re.search(r"\bBor\b|plos2025clas|bor2017", PRINTED)
        assert "haxhibeqiri2017lora" in BODY and "li2025clas" in BODY

    def test_rather_than_is_no_longer_a_tic(self) -> None:
        """The review counted it on 45 lines."""
        assert PRINTED.count("rather than") <= 3

    def test_the_abstract_is_short(self) -> None:
        abstract = _abstract()
        words = re.sub(r"\\[a-zA-Z]+(\{[^}]*\})?", " w ", abstract).split()
        assert len(words) <= 200, len(words)

    def test_authbc_is_defined_where_it_is_first_used_in_the_body(self) -> None:
        """The expansion changed on 2026-10-25 (Mohamed, review item T5): it now spells out the
        letters; it was "authenticated telemetry for a blockchain-style, hash-chained ledger"."""
        intro = _section("Introduction")
        first = intro.index("AUTHBC")
        assert "AUTHenticated telemetry for BlockChain-style ledgers" in intro[first:first + 160]


class TestWhatTheReviewAskedForIsInTheText:
    def test_related_work_covers_stream_signing_and_per_message_practice(self) -> None:
        # topic headings since 2026-12-26 (Mohamed): "Related work" is now this section
        related = _whole_section(RELATED)
        for key in ("mavlink2signing", "wong1999flows", "gennaro1997streams", "perrig2000emss",
                    "haber1991timestamp", "etsi_ts103097"):
            assert key in related, key

    def test_there_is_a_threat_model_that_says_what_is_not_protected(self) -> None:
        model = _section("System and threat model").lower()
        for needle in ("Adversary", "Security Goals", "Threats Not Addressed", "Replay",
                       "Equivocation"):
            assert needle.lower() in model, needle

    def test_the_802_11_result_comes_first_everywhere(self) -> None:
        """The review of 2026-10 asked for the exclusion first. On 2026-10-25 Mohamed moved the
        low-rate section after the 802.11 results (review item L5); on 2026-10-27 he decided the
        802.11 result comes first everywhere (review of 2026-10-27, L-02): abstract,
        contributions, body and conclusion."""
        assert BODY.index("\\label{sec:bytes}") < BODY.index("\\label{sec:lowrate}")
        for text in (_abstract(), _section("Introduction"), _section("Conclusion")):
            assert text.index("\\nmaxLeanDesign") < text.index("\\exclCount"), text[:60]

    def test_the_title_states_the_central_claim_and_claims_no_validation(self) -> None:
        """Mohamed, 2026-12-29 (docs/DECISIONS.md): the title names the central result. It
        replaces the question-like title of 2026-12-26, which replaced that of
        2026-10-08 (G1b), "AUTHBC: Feasibility Boundaries for Authenticated
        UAV Telemetry --- An Exclusion Bound and a Capacity Envelope". The thesis keeps its own."""
        title = " ".join(BODY[BODY.index("\\title["):BODY.index("\\author")].split())
        assert ("One Signature per Frame: Capacity of Authenticated UAV Telemetry Broadcast on a "
                "Shared Channel") in title
        assert "validation" not in title.lower()

    def test_the_body_names_the_rule_of_thumb_once_and_drops_the_envelope(self) -> None:
        """A title that names something the body never names is how "Hardware Validation" stood
        over a two-node airtime check. Since 2026-12-26 (Mohamed) the body calls Eq. (line) the
        airtime rule of thumb, and "capacity envelope" is dropped with the old title."""
        body = BODY[BODY.index("\\section{Introduction}"):]
        assert "airtime rule of thumb" in body
        assert "capacity envelope" not in body.lower() and "capacity law" not in body.lower()

    def test_the_paper_names_its_three_tools_one_way(self) -> None:
        """Mohamed, 2026-12-26: "capacity model" for the closed-form equations, "event simulation"
        for our simulator, "ns-3" for ns-3; the event simulation is never "contention model"."""
        assert "contention model" not in PRINTED.lower()
        for name in ("capacity model", "event simulation", "ns-3"):
            assert name in BODY, name

    def test_the_one_line_message_does_not_overclaim_about_signature_schemes(self) -> None:
        """'No signature scheme changes that' was the over-claim: a 48 B or 13 B authenticator
        changes the exclusion, and BLS is excluded by CPU. The claim is about 64 B schemes. Since
        2026-10-27 the introduction leads with the frame-not-authenticator insight (review L-35)
        and the scheme claim lives where the ladder shows it."""
        assert "no signature scheme" not in PRINTED.lower()
        scheme = BODY[_ci_index(BODY, "\\runin{Signature Scheme}"):][:200]
        assert "Among the 64\\,B schemes" in scheme

    def test_the_exclusion_states_its_four_scope_conditions(self) -> None:
        low = _section("Payload limits of LoRaWAN")
        assert all(f"({roman})" in low for roman in ("i", "ii", "iii", "iv"))
        assert "255" in low                       # the LoRa PHY itself is not excluded

    def test_the_capacity_model_cites_the_broadcast_model_not_the_unicast_one(self) -> None:
        constraints = _section("Metrics and constraints")
        label = "\\runin{Channel}" if "\\runin{Channel}" in constraints else "\\textbf{Channel.}"
        channel = constraints[constraints.index(label):]
        assert "machen2008" in channel[:900]

    def test_the_clas_table_says_whose_numbers_it_reports(self) -> None:
        start = SUPPLEMENT.index("\\label{tab:clas}")
        table = SUPPLEMENT[SUPPLEMENT.rfind("\\begin{table}", 0, start):
                           SUPPLEMENT.index("\\end{table}", start)]
        assert "as reported in" in table and table.count("$^\\ast$") >= 5

    def test_limitations_say_what_is_simulated_and_what_is_synthetic(self) -> None:
        # topic headings since 2026-12-26 (Mohamed): "Limitations" is now this section
        limits = _section(LIMITS)
        for needle in ("Capacities are simulated", "Telemetry is synthetic", "Multi-hop",
                       "Only the sender is metered"):
            assert needle.lower() in limits.lower(), needle
        # until 2026-10-09 this read "Contention is simulated"; two radios were then measured; on
        # 2026-11-06 the capacity ratio was measured on four radios (F132, F133), and the limitation
        # is that only that ratio, on that link, has been
        assert "measured on four\nradios only" in limits or "measured on four radios only" in limits

    def test_the_abstract_is_about_180_words(self) -> None:
        """The review asked for about 180; the looser bound above let it stand at about 200 as
        printed. This counter gives 179 for the abstract that prints as about 180 words."""
        abstract = _abstract()
        plain = re.sub(r"\\[a-zA-Z]+", "w", abstract.replace("\\abstract{", "", 1))
        assert len(re.sub(r"[{}$~]", " ", plain).split()) <= 185

    def test_captions_are_one_or_two_lines(self) -> None:
        """The review asked for captions of one or two lines. A column holds about eleven words
        a line; the one full-width table holds about twenty-three. The review of 2026-10-27
        (L-24) asked each figure caption to end with its finding, and the Springer Nature layout
        holds about fifteen words a line, so a caption may now take three lines."""
        too_long = {}
        for caption, label in re.findall(r"\\caption\{(.*?)\}\s*\\label\{([^}]+)\}", PRINTED, re.S):
            plain = re.sub(r"\\cite\{[^}]*\}", "", caption)
            words = len(re.sub(r"[{}$~]", " ", re.sub(r"\\[a-zA-Z]+", "w", plain)).split())
            if words > 46:
                too_long[label] = words
        assert not too_long, too_long

    def test_the_hash_chain_is_not_credited_to_the_bitcoin_paper(self) -> None:
        related = _whole_section(RELATED)
        assert "haber1991timestamp" in related and "nakamoto2008" not in PRINTED

    def test_the_ladder_marks_every_size_that_is_not_an_emitted_frame(self) -> None:
        """The caption once said "all lean sizes are emitted frames"; row 7 is a sum of parts,
        and so is every first-format row."""
        ladder = {(r["format"], r["rung"]): r["sized_from"]
                  for r in gen.rows(gen.RAW / "design_ladder.csv")
                  if r["op"] == "adopted" and r["scheme"] == "ed25519"}
        start = SUPPLEMENT.index("\\label{tab:ladder-all}")
        table = SUPPLEMENT[start:SUPPLEMENT.index("\\end{table}", start)]
        # "first format" was renamed "record-linked format" on 2026-10-25 (Mohamed)
        first_header = table[table.index("Record-linked format"):table.index("\\\\", table.index(
            "Record-linked format"))]
        assert "\\footnotemark[1]" in first_header
        assert all(ladder["first", r] != "emitted frames"
                   for r in ("inline-1", "inline-b", "batch-cbor", "batch-delta"))
        marked = {"batch-keys": True, "inline-1": False, "inline-b": False, "batch-delta": False}
        # the paper's own table holds the frame-linked rows alone, numbered 1 to 4
        start = BODY.index("\\label{tab:ladder}")
        own = BODY[start:BODY.index("\\end{table}", start)]
        for text, numbers in ((table, "5-8"), (own, "1-4")):
            rows_by_rung = dict(zip(
                ("inline-1", "inline-b", "batch-keys", "batch-delta"),
                re.findall(rf"^[{numbers}] & (.*?) & [14] &", text, re.M), strict=True))
            for rung, is_marked in marked.items():
                assert ("footnotemark[1]" in rows_by_rung[rung]) is is_marked, rung
                assert (ladder["lean", rung] != "emitted frames") is is_marked, rung

    def test_the_twelve_data_rates_are_named_by_modulation(self) -> None:
        """The review asked for a note on DR7, which is FSK and not LoRa."""
        low = _section("Payload limits of LoRaWAN")
        assert "seven LoRa (DR0--DR6), one FSK (DR7) and four LR-FHSS (DR8--DR11)" in low
        kind = {r["dr"]: r["modulation"].strip('"').split()[0]
                for r in gen.rows(gen.RAW / "exclusion_matrix.csv")}
        assert len(kind) == 12
        assert [dr for dr, k in kind.items() if k == "FSK"] == ["7"]
        assert sorted(int(dr) for dr, k in kind.items() if k == "LoRa") == list(range(7))
        assert sorted(int(dr) for dr, k in kind.items() if k == "LR-FHSS") == [8, 9, 10, 11]

    def test_the_lora_capacity_names_the_configuration_that_was_simulated(self) -> None:
        """The paragraph gave the 242 B frame's rate and the 222 B simulation's total, the same
        kind of mismatch the review listed under inconsistencies."""
        # the configuration moved to the supplement on 2026-12-28, one paragraph with the result
        start = SUPPLEMENT.index("\\runin{Nodes per Collision Domain at DR5}")
        carry = SUPPLEMENT[start:SUPPLEMENT.index("\n\n", start)]
        assert "\\loraNmax" in carry
        for macro in ("\\loraSimBytes", "\\loraSimRecs", "\\loraSimRate", "222"):
            assert macro in carry, macro
        assert carry.index("\\loraSimRate") < carry.index("\\loraAgg")


class TestTheCaveatsStayInTheMainText:
    """The caveats that the plan of 2026-12-27 keeps, each in the section it names. A move to the
    supplement or a cut while shortening fails here."""

    @pytest.mark.parametrize(("section", "needles"), [
        ("Accuracy of the capacity model",
         ("only \\umNewCells{} of them were registered before they were simulated",
          "mostly optimistic", "\\umHighOcc")),
        ("Absolute loss", ("\\vaBelowLo--\\vaBelowHi", "\\vaEqBelowLo--\\vaEqBelowHi",
                           "outside the $\\pm$\\vaTolPct\\% pass criterion")),
        ("Interpretation of the ratio", ("This is wide: it also admits a plain count of airtime",
                                  "\\hwCountRatio")),
        ("Experimental setup", ("\\hwLongRuns{} long runs", "valid but did not determine it",
                   "\\hwVoidRuns{} were excluded")),
        ("Limitations of the evidence", (
                                    "Capacity and delay come from two send rules, and no single "
                                    "simulation", "\\airPenalty{} times as often",
                                    "Telemetry is synthetic",
                                    "a sensor never checked against a reference load")),
        # one model since 2026-12-30 (F153); what it leaves out took the place of "not composed"
        ("Security analysis", ("in one symbolic model", "The model is simpler than the protocol: "
                               "a frame is one unit, and key and delta records and the group MAC "
                               "are left out")),
        ("Formal analysis", ("still proven when the receiver does not check the link",
                             "all parties read one global clock", "Each key has one session",
                             "follow closely from the receiver's own checks",
                             "A proof about the model is not a proof about the implementation")),
    ])
    def test_caveat(self, section: str, needles: tuple[str, ...]) -> None:
        start = BODY.index(f"section{{{section}}}")
        end = BODY.find("section{", start + 10)
        text = " ".join(BODY[start:end].split())
        for needle in needles:
            assert needle in text, (section, needle)

"""Show that formal/authbc_one.spthy differs from formal/authbc_full.spthy only by additions
(predictions/A6b.md): the same builtins, rules and restrictions, and the same statement for every
lemma of the older model. Comments and white space are ignored; nothing else is.

    python formal/compare_models.py        # exit 1 on any difference that is not allowed
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

HERE = Path(__file__).parent
ITEM = re.compile(r"^(?=(?:builtins|functions|equations|heuristic|tactic|rule|restriction|axiom|"
                  r"predicates?|macros?|options|lemma|theory|begin|end|#ifdef|#endif)\b"
                  r"|#ifdef|#endif)", re.M)
NEW_ATTRIBUTES = {
    "receiver_session_counter_increases":
        ("[use_induction, reuse]", "[use_induction, reuse, heuristic={rcvinv}]"),
    "a_skipped_frame_is_detected": ("", "[heuristic={gapfirst}]"),
}
NEW_LEMMAS = {"link_origin", "accept_seq_increases", "gap_reachable",
              "two_receivers_same_successor_reachable", "accepted_link_is_the_held_frames_hash",
              "chain_fixes_the_predecessor"}
NEW_TACTICS = {"rcvinv", "pred", "gapfirst"}


def items(text: str) -> list[tuple[str, str]]:
    """The theory as (heading, body) pairs in file order; `#ifdef` state is part of the heading."""
    text = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    text = re.sub(r"//[^\n]*", "", text)
    out, guard = [], ""
    for part in ITEM.split(text):
        body = " ".join(part.split())
        if body.startswith("#ifdef"):
            guard = body + " "
        elif body.startswith("#endif"):
            guard = ""
        elif body:
            kind = body.split()[0]
            name = re.split(r"[\s:\[]", body[len(kind):].lstrip(": "), maxsplit=1)[0]
            out.append((f"{guard}{kind.rstrip(':')} {name}".strip(), body))
    return out


def lemma(body: str) -> tuple[str, str]:
    """A lemma's attributes and its statement (quantifier kind and formula)."""
    m = re.match(r"lemma \w+\s*(\[.*?\])?\s*:\s*(.*)$", body)
    assert m, body[:80]
    return m[1] or "", m[2]


def compare(full: str, one: str) -> list[str]:
    """Every difference that is not one of the listed additions."""
    a, b = items(full), items(one)
    for name, model in (("full", a), ("one", b)):
        keys = [k for k, _ in model]
        assert len(keys) == len(set(keys)), f"a name occurs twice in {name}"
    A, B, bad = dict(a), dict(b), []
    for key, body in A.items():
        if key.startswith("theory"):
            continue
        if key not in B:
            bad.append(f"missing: {key}")
        elif "lemma" in key.split()[:-1]:
            name = key.split()[-1]
            (attr0, state0), (attr1, state1) = lemma(body), lemma(B[key])
            want = NEW_ATTRIBUTES.get(name, (attr0, attr0))
            if state0 != state1:
                bad.append(f"statement changed: {name}")
            if (attr0, attr1) != want:
                bad.append(f"attributes changed: {name}: {attr0} -> {attr1}")
        elif body != B[key]:
            bad.append(f"changed: {key}")
    allowed = {f"lemma {n}" for n in NEW_LEMMAS} | {f"tactic {n}" for n in NEW_TACTICS}
    added = {k for k in B if k not in A and not k.startswith("theory")}
    bad += [f"not a listed addition: {k}" for k in sorted(added - allowed)]
    bad += [f"listed addition absent: {k}" for k in sorted(allowed - added)]
    kept = [k for k in B if k in A]
    if kept != [k for k in A if not k.startswith("theory")]:
        bad.append("the order of the shared items changed")
    return bad


def main() -> int:
    full, one = ((HERE / f"authbc_{n}.spthy").read_text(encoding="utf-8") for n in ("full", "one"))
    bad = compare(full, one)
    keys = [k for k, _ in items(full)]
    for kind in ("builtins", "rule", "restriction", "lemma"):
        print(f"{kind}: {sum(kind in k.split() for k in keys)} compared")
    print("\n".join(bad) if bad else "identical apart from the listed additions")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())

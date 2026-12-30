"""Break formal/authbc_one.spthy on purpose, one change at a time, and check that Tamarin finds the
attack (predictions/A6b.md). A proof that survived every such change would say nothing.

The broken copies are made in a temporary folder. A replacement that does not match exactly the
expected number of times stops the script. Without TIME. Each process has 2 GB and 300 s.

    scripts/capped.sh NAME 7G LOG -- .venv/bin/python formal/check_mutants.py
"""
from __future__ import annotations

import csv
import hashlib
import os
import re
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).parent
MODEL = HERE / "authbc_one.spthy"
OUT = HERE / "proofs"
FOUND, PROVEN = "falsified - found trace", "verified"
# Every lemma that Tamarin assumes when it proves the continuity lemma. That proof counts only
# if these are verified in the same broken model.
ASSUMED = ("link_origin", "sender_session_counter_increases", "sender_session_has_start",
           "one_session_per_sender", "receiver_session_counter_increases",
           "receiver_session_has_start", "one_session_per_receiver", "accept_seq_increases")

Change = tuple[str, str, int]          # old text, new text, times it must occur
# name: (changes, whether the helper lemmas are removed, {lemma: expected verdict})
MUTANTS: dict[str, tuple[list[Change], bool, dict[str, str]]] = {
    "signature_not_checked": (
        [("--[ Eq(verify(sig, frame, pkS), true), Latest(%now),", "--[ Latest(%now),", 3)],
        False, {"origin_and_integrity": FOUND}),
    "old_numbers_accepted": (
        [("      Less(%last %+ %1, %seq),\n", "", 1)],
        True, {"no_replay": FOUND, "injective_agreement": FOUND}),
    "counter_not_increased": (
        [("Snd(~sid, $S, %seq %+ %1, h(frame))", "Snd(~sid, $S, %seq, h(frame))", 1)],
        True, {"equivocation_implies_revealed_key": FOUND}),
    "link_not_checked": (
        [("let frame = <'authbc', $S, %last %+ %1, last_hash, data, %t>",
          "let frame = <'authbc', $S, %last %+ %1, link, data, %t>", 1),
         ("Accept($R, $S, %last %+ %1, last_hash, data, %t, %now)",
          "Accept($R, $S, %last %+ %1, link, data, %t, %now)", 1)],
        False, {"accepted_link_is_the_held_frames_hash": FOUND,
                "continuity_follows_the_senders_chain": PROVEN,
                **{name: PROVEN for name in ASSUMED}}),
    "gap_not_recorded": (
        [(",\n      Gap($R, $S, %last, %seq) ]->", " ]->", 1)],
        False, {"a_skipped_frame_is_detected": FOUND}),
}


def broken(model: str, changes: list[Change], without_helpers: bool) -> str:
    """The model with the changes made; stops if a text does not occur as often as it must."""
    for old, new, times in changes:
        if model.count(old) != times:
            raise SystemExit(f"{model.count(old)} matches, {times} expected: {old!r}")
        model = model.replace(old, new)
    if without_helpers:
        # A helper that is false in the broken model would be assumed and hide the attack.
        start, end = "lemma sender_session_counter_increases", "lemma executable_two_frames"
        if model.count(start) != 1 or model.count(end) != 1:
            raise SystemExit("the helper lemmas are not where they are expected")
        model = model[:model.index(start)] + model[model.index(end):]
    return model


def prove(job: tuple[str, str, str, Path]) -> dict[str, object]:
    name, lemma, expected, path = job
    start = time.monotonic()
    run = subprocess.run(
        ["timeout", "300", "tamarin-prover", "--derivcheck-timeout=0", f"--prove={lemma}",
         str(path), "+RTS", "-N1", "-M2g", "-RTS"],
        capture_output=True, text=True, env={**os.environ, "LANG": "C.UTF-8"})
    text = run.stdout + run.stderr
    (OUT / "mutants" / f"{name}_{lemma}.out").write_text(text, encoding="utf-8")
    m = re.search(rf"^  {lemma} \([^)]*\): (.*) \((\d+) steps\)$", text, re.M)
    settled = run.returncode == 0 and m is not None
    return {"mutant": name, "lemma": lemma, "expected": expected,
            "verdict": m[1] if settled and m else "not settled",
            "steps": m[2] if settled and m else "",
            "seconds": f"{time.monotonic() - start:.1f}", "exit": run.returncode,
            "mutant_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}


def main() -> int:
    model = MODEL.read_text(encoding="utf-8")
    (OUT / "mutants").mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        jobs = []
        for name, (changes, without_helpers, lemmas) in MUTANTS.items():
            path = Path(tmp) / f"{name}.spthy"
            path.write_text(broken(model, changes, without_helpers), encoding="utf-8")
            jobs += [(name, lemma, verdict, path) for lemma, verdict in lemmas.items()]
        with ThreadPoolExecutor(3) as pool:
            rows = list(pool.map(prove, jobs))
    with (OUT / "mutants.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    bad = [r for r in rows if r["verdict"] != r["expected"]]
    for r in rows:
        print(r["mutant"], r["lemma"], r["verdict"], r["steps"], f"{r['seconds']} s",
              "DIFFERS" if r in bad else "")
    return bool(bad)


if __name__ == "__main__":
    sys.exit(main())

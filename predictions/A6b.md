# A6b — every property of the frame protocol in one Tamarin model

*Registered 2026-12-30, before the run of this repository. ⚠️ **This is a confirmation, not a blind
prediction:** the verdicts below were seen in an exploration on another machine earlier the same
day (Tamarin 1.12.0, Maude 3.5.1). On this machine the model had only been parsed, with every
wellformedness check successful in both variants, and its sources precomputed. Requested by
Mohamed on 2026-12-30. Outcomes are appended below a line at the end.*

## Goal

`predictions/A6.md` ended with the properties proven across three models that are not composed. The
one model with the chain and the clock together, `formal/authbc_full.spthy`, did not settle within
1 GB and ten minutes per lemma. Here every property is to be proven in one model, and the proofs
are to be shown not to be empty.

## Why the earlier model did not settle

Not for want of memory alone. `tamarin-prover --precompute-only` on the models as committed,
repeated on this machine:

| model | partial deconstructions left |
|---|---|
| `authbc_counters`, `authbc_time` (every lemma finished) | none |
| `authbc`, `authbc_base` | 9 |
| `authbc_full` | 18 |

The sender sends a `link` that it reads from its state. Tamarin does not know what the link can
hold, so it must consider that any secret came out through it.

## The model (`formal/authbc_one.spthy`)

`authbc_full.spthy` with **no rule, restriction or lemma statement changed**
(`formal/compare_models.py` checks it). Added:

1. `link_origin [sources]`: a link is `'genesis'` or a hash. It is proven, not assumed. After it no
   partial deconstruction is left.
2. Three proof tactics (`rcvinv`, `pred`, `gapfirst`), which set only the order of the goals, and
   the attributes that apply two of them to `receiver_session_counter_increases` and
   `a_skipped_frame_is_detected`.
3. Five lemmas: `accept_seq_increases`, `accepted_link_is_the_held_frames_hash`,
   `chain_fixes_the_predecessor`, and two traces that show the cases can happen, `gap_reachable`
   and `two_receivers_same_successor_reachable`.

## How it is run

`formal/prove_one.sh` under a 6 GB cap: one process per lemma and variant, 1 GB heap, 600 s. Then
`formal/prove_one.sh whole`: the whole file once per variant, 4 GB heap. A timeout or a full heap is
**not settled**, neither proven nor refuted; such a lemma is run once more alone, with 6 GB and 30
minutes. An all-traces proof, or "no trace found", counts only if every `[sources]` and `[reuse]`
lemma before it is verified in the same variant. If a verdict differs from the ones below, the work
stops and the difference is reported; the model is not adjusted.

## Expected verdicts

* **Without TIME, 21 lemmas: all verified**, `delayed_frame_accepted` included. That is the attack
  trace: without the window a delayed frame is accepted.
* **With TIME, 22 lemmas: 21 verified**, `bounded_delay_freshness` included, and
  `delayed_frame_accepted` **falsified, no trace found**: the window stops the attack.

Step counts seen in the exploration (the same verdict with another count is not a failure, and is
reported):

| lemma | without TIME | with TIME |
|---|---|---|
| `link_origin` | 15 | 15 |
| `receiver_session_counter_increases` | 170 | 1187 |
| `origin_and_integrity` | 43 | 105 |
| `injective_agreement` | 53 | 115 |
| `equivocation_implies_revealed_key` | 126 | 327 |
| `continuity_follows_the_senders_chain` | 268 | 589 |
| `a_skipped_frame_is_detected` | 96 | 633 |
| `bounded_delay_freshness` | – | 157 |

## The model broken on purpose (`formal/check_mutants.py`)

Without TIME, 2 GB and 300 s each. Expected:

| change | expected |
|---|---|
| the receiver does not check the signature (all three accept rules) | `origin_and_integrity` falsified, trace found |
| the `Less` check removed from `Accept_gap` | `no_replay` and `injective_agreement` falsified, trace found |
| the sender does not increase its counter | `equivocation_implies_revealed_key` falsified, trace found |
| `Accept_next` takes any link | `accepted_link_is_the_held_frames_hash` falsified, trace found |
| `Accept_gap` does not record `Gap` | `a_skipped_frame_is_detected` falsified, trace found |

In the second and third, the helper lemmas are removed and `link_origin` is kept: Tamarin would
otherwise assume helpers that are false in the broken model.

**One expected result says what a lemma does not show.** In the fourth broken model,
`continuity_follows_the_senders_chain` is still **verified** (1201 steps in the exploration). For an
honest sender it follows from the signature and the counter, so it is no evidence for the link
check. What the link adds is `accepted_link_is_the_held_frames_hash` and
`chain_fixes_the_predecessor`: two receivers that hold the same frame, each taken directly after its
predecessor, hold the same predecessor, even when the sender's key is revealed. The eight lemmas
that Tamarin assumes in that proof are run in the same broken model too.

## What the model still leaves out

* Perfect cryptography; canonical encoding assumed injective (A1 of `predictions/A6.md`).
* One global clock that every party reads.
* A frame is one unit, so the link is the hash of the whole previous frame, not of its last record.
* One session per key: one sender per name and one receiver per name and sender.
* The counter counts frames, not records.
* Key and delta records, the rebuilding of the records, and the group MAC are not modeled.
* A proof about the model is not a proof about the Python code.
* `a_skipped_frame_is_detected` and the one-tick bound of `bounded_delay_freshness` follow closely
  from the receiver's own checks.

---

## Outcome (2026-12-30)

**Every verdict is as registered: 43 of 43, and 15 of 15 on the broken models.** All fifteen step
counts listed above came out the same. No lemma needed the second run with more memory. Tamarin
1.12.0, Maude 3.5.1, at the registered commit; the model file was not touched after it.

### One process per lemma (`formal/proofs/authbc_one.csv`, complete output in `formal/proofs/one/`)

Verdict (steps), seconds and the peak memory of the Tamarin process:

| lemma | without TIME | | with TIME | |
|---|---|---|---|---|
| `link_origin` | verified (15) | 1.1 s, 62 MB | verified (15) | 1.0 s, 62 MB |
| `sender_session_counter_increases` | verified (2) | 0.2 s, 33 MB | verified (2) | 0.2 s, 33 MB |
| `sender_session_has_start` | verified (14) | 1.3 s, 64 MB | verified (14) | 2.1 s, 63 MB |
| `one_session_per_sender` | verified (2) | 0.2 s, 33 MB | verified (2) | 0.2 s, 34 MB |
| `receiver_session_counter_increases` | verified (170) | 3.1 s, 117 MB | verified (1187) | 18.6 s, 801 MB |
| `receiver_session_has_start` | verified (117) | 4.1 s, 156 MB | verified (188) | 5.2 s, 230 MB |
| `one_session_per_receiver` | verified (2) | 0.2 s, 33 MB | verified (2) | 0.2 s, 33 MB |
| `accept_seq_increases` | verified (41) | 1.5 s, 64 MB | verified (100) | 2.2 s, 89 MB |
| `executable_two_frames_in_order` | verified (20) | 6.0 s, 153 MB | verified (22) | 15.9 s, 266 MB |
| `gap_reachable` | verified (17) | 19.0 s, 368 MB | verified (19) | 21.0 s, 356 MB |
| `two_receivers_same_successor_reachable` | verified (22) | 6.6 s, 199 MB | verified (25) | 16.4 s, 346 MB |
| `origin_and_integrity` | verified (43) | 1.9 s, 64 MB | verified (105) | 2.4 s, 88 MB |
| `no_replay` | verified (10) | 1.1 s, 64 MB | verified (10) | 1.1 s, 68 MB |
| `injective_agreement` | verified (53) | 1.8 s, 66 MB | verified (115) | 2.7 s, 94 MB |
| `equivocation_implies_revealed_key` | verified (126) | 5.4 s, 120 MB | verified (327) | 11.3 s, 220 MB |
| `equivocation_evidence_reachable` | verified (7) | 2.3 s, 66 MB | verified (8) | 1.9 s, 73 MB |
| `continuity_follows_the_senders_chain` | verified (268) | 14.4 s, 325 MB | verified (589) | 22.6 s, 690 MB |
| `accepted_link_is_the_held_frames_hash` | verified (45) | 1.9 s, 65 MB | verified (273) | 6.1 s, 172 MB |
| `chain_fixes_the_predecessor` | verified (2) | 0.3 s, 34 MB | verified (2) | 0.6 s, 35 MB |
| `a_skipped_frame_is_detected` | verified (96) | 3.3 s, 107 MB | verified (633) | 17.6 s, 425 MB |
| `delayed_frame_accepted` | verified (16) | 7.5 s, 177 MB | falsified - no trace found (16) | 1.3 s, 67 MB |
| `bounded_delay_freshness` | – | – | verified (157) | 5.9 s, 115 MB |

`delayed_frame_accepted` is an exists-trace lemma: *verified* means that the attack trace exists,
*falsified* that there is none. Every `[sources]` and `[reuse]` lemma is verified in both variants,
so every all-traces proof, and "no trace found", counts.

### The whole file at once

`formal/proofs/authbc_one_plain.out` (20.5 s, 0.44 GB of live heap) and
`formal/proofs/authbc_one_TIME.out` (53 s, 1.06 GB): the same verdicts and step counts.

### The broken models (`formal/proofs/mutants.csv`, output in `formal/proofs/mutants/`)

| change | lemma | verdict | steps | s |
|---|---|---|---|---|
| signature not checked | `origin_and_integrity` | falsified - found trace | 6 | 1.3 |
| `Less` removed from `Accept_gap` | `no_replay` | falsified - found trace | 16 | 2.2 |
| `Less` removed from `Accept_gap` | `injective_agreement` | falsified - found trace | 15 | 14.2 |
| counter not increased | `equivocation_implies_revealed_key` | falsified - found trace | 16 | 24.9 |
| `Accept_next` takes any link | `accepted_link_is_the_held_frames_hash` | falsified - found trace | 14 | 13.9 |
| `Accept_next` takes any link | `continuity_follows_the_senders_chain` | verified | 1201 | 35.2 |
| `Accept_next` takes any link | `link_origin` | verified | 15 | 0.6 |
| `Accept_next` takes any link | `sender_session_counter_increases` | verified | 2 | 0.1 |
| `Accept_next` takes any link | `sender_session_has_start` | verified | 14 | 0.8 |
| `Accept_next` takes any link | `one_session_per_sender` | verified | 2 | 0.2 |
| `Accept_next` takes any link | `receiver_session_counter_increases` | verified | 170 | 2.3 |
| `Accept_next` takes any link | `receiver_session_has_start` | verified | 117 | 2.6 |
| `Accept_next` takes any link | `one_session_per_receiver` | verified | 2 | 0.2 |
| `Accept_next` takes any link | `accept_seq_increases` | verified | 41 | 1.2 |
| `Gap` not recorded | `a_skipped_frame_is_detected` | falsified - found trace | 14 | 14.6 |

With the link not checked, `continuity_follows_the_senders_chain` is still proven, and so are the
eight lemmas it rests on. **It is therefore no evidence for the link check**, as registered.

### What this replaces

The statement of `predictions/A6.md` that the properties are proven across three models that are not
composed. That file stays as it was. What the model leaves out is listed above and is unchanged.

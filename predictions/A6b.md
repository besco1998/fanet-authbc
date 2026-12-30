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

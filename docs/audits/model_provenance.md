# Model provenance audit — cited vs. home-derived (2026-07-28)

**Why this exists.** F9 was caused by *deriving* a broadcast channel model in-house when a published
one existed whose abstract warns against exactly the reduction we made. That class of error is
invisible to testing: the code was correct, the tests passed, the model was wrong. This audit walks
every model and formula in docs/01–02 and asks one question — **is it cited, or did we build it?** —
and where we built it, whether that is safe.

Verdict summary: **no second F9.** The remaining home-derived items are elementary algebra where
that is appropriate. Two real findings came out of the exercise (F10, F11) plus three positioning
fixes.

---

## Provenance table

| model | provenance | assessment |
|---|---|---|
| **T1** overhead fraction φ = g/(s+g); φ≥α ⇔ s ≤ g(1−α)/α | home-derived | **Safe.** A definition plus a one-line rearrangement. Nothing to cite; nothing to get wrong. |
| **T2** ω(b)=(g_a+H_f)/b; amplification A = M/(M−H_f−g_a) | home-derived | **Safe arithmetic, but see P1 below.** Substituting b=b_max and factoring. The *idea* (per-frame overhead amortised against MTU) is standard networking; only the packaging is ours. |
| **T3** V_B = 1−p, V_D = (1−p)^n, n_max = ⌊ln(1−ε)/ln(1−p)⌋ | home-derived | **Safe algebra, but rests on an assumption — see F11.** Elementary given *independent* frame loss. |
| **T4** κ\* = ΔCPU/ΔRADIO crossover | home-derived | **Safe.** Elementary energy accounting; the inputs (sizes, timings, powers) are all measured. ΔRADIO carries a documented ±5 % quantisation caveat (D9) against a ~90× verdict margin. |
| **T5** co-design separability | **asserted in prose** | **See P2.** The docs read as though separability is proven. It is not — it is *verified exhaustively*: `optimizer.solve` evaluates the full 4 encodings × 3 schemes × 4 placements × 32 batches = 1536-point grid, so a non-separable optimum would be found. That is strong evidence, and it should be described as such rather than as a theorem. |
| **§6** Bianchi DCF | **cited** ✓ | Bianchi (IEEE JSAC 2000) + Tinnirello, Bianchi & Xiao (IEEE TVT 2010) for the anomalous-slot refinement. Validated against NS-3 to +0.6/−2.9 %. |
| **§6a** broadcast DCF | **cited** ✓ | Ma & Chen (IEEE Comm. Lett. 2007; IEEE TVT 2008). Was the F9 gap; closed 2026-07-28. |
| **§7** energy E = P_c·(…) + P_r·T_air/b | home-derived | **Safe.** Additive accounting over measured terms. |
| **§7** latency M/M/1 queueing approximation | **uncited standard model — and NOT IMPLEMENTED** | **F10 below.** |
| **§8** median + bootstrap 95 % CI | standard method, uncited | **Safe.** Ubiquitous practice; a citation would be cosmetic. |

---

## F10 — the headline configuration violates the documented freshness bound, and never said so

docs/02 §7 specifies a soft freshness bound **D(b) ≤ D_max = 250 ms** and a latency model
`D(b) = b/Λ + T_air + queueing (M/M/1 approx)`. Two defects:

1. **The queueing term was never implemented.** `optimizer.py` computes `batch/λ + radio_airtime`
   with the comment `# queueing: P5b` — a deferral that was never picked up. The model in the docs
   and the model in the code are not the same model.
2. **The result was computed and then discarded.** `Candidate.meets_latency` existed but no
   experiment ever wrote it out, so `e5_codesign.csv` reported the byte win with no hint of what it
   cost in freshness.

**Measured at Λ = 20 records/s:**

| configuration | auth cut | freshness | meets 250 ms? |
|---|---|---|---|
| byte-optimal ignoring freshness — delta+Ed25519, B, **b=31** *(the headline until F10)* | **96.77 %** | **1552 ms** | ❌ **6.2× over** |
| **the headline now** — byte-optimal *subject to* D ≤ 250 ms, **b=4** | **75.00 %** | 200 ms | ✓ |
| A+CBOR baseline | — | 50 ms | ✓ |

Only **160 of 521** feasible configurations meet the freshness bound.

**The success criterion passes either way** (75 % ≫ 40 %), so nothing is retracted. But "96.77 %"
and "1.55 s of staleness on the oldest record in a batch" belong in the same sentence, and until now
they were not. For UAV telemetry that is an operational fact, not a footnote.

**Resolved by Mohamed the same day — see the F10 resolution at the end of this document.**
`e5_codesign.csv` now carries `latency_ms` and `meets_d_max` for every row, and freshness is both a
hard constraint and a Pareto objective in the optimizer.

---

## F11 — RESOLVED analytically: independence is the WORST case for D, so T3 is unconditional

V_D = (1−p)^n is exact **iff** frame losses are independent. Our emulator implements independent
Bernoulli draws, so E3 measures V against a channel built on the same assumption the theorem makes:
the agreement in `e3_loss.csv` (V_meas ≈ V_theory) is a **consistency check, not a validation**.

Real 802.11 loss is bursty (fading, interference, collision trains), and burstiness *helps*
block-level D relative to the independent prediction — losses cluster into fewer frames. So T3's
conclusion (B Pareto-dominates D) is **conservative** under burstiness rather than wrong, which is
the safe direction. It should nonetheless be stated as an assumption, not left implicit.

**Resolved 2026-07-28 — the conclusion needs no independence assumption at all.** For *any*
stationary loss process of mean rate p, whatever its correlation:

> V_D(n) = P(all n frames arrive) ≤ P(one given frame arrives) = 1−p = V_B,

because a joint probability cannot exceed a marginal. Equality only at n=1. So block-level can never
out-verify frame-level, and when ε ≤ p it can never become feasible at n ≥ 2 — **T3's direction is
correlation-independent**, and the (1−p)^n form is merely the *tightest* (worst-for-D) case.

Quantified by Gilbert–Elliott simulation at matched mean p=0.05: V_D(n=2) rises 0.9025 (independent)
→ 0.9447 (mean burst 10 frames) → 0.9498 (burst 160), asymptotic to 1−p and never reaching the 0.95
threshold. Pinned by `test_block_verifiability_can_never_exceed_frame_verifiability_under_any_loss_model`.
Measuring a real loss process on hardware remains useful for *quantifying* the gap, not for the verdict.

---

## Positioning fixes (no numbers change)

* **P1 — "amplification law" (T2) — FIXED.** Reworded to "amplification, see T2a for when it
  applies", with an explicit note that it is MTU-efficiency algebra rather than a new law. The
  investigation also produced **T2a**, a genuine refinement: A applies only in the MTU-limited
  regime, and on 802.11 that regime is never reached (see below). The stale A values were
  recomputed and one (LoRa ≈1.35) could not be reproduced at any g_a — flagged in docs/02.
* **P2 — T5 "separable" — FIXED.** Now reads "empirically separable — verified by exhaustive search
  over the full 1536-point grid, not proven".
* **P3 — §7 latency — FIXED.** The M/M/1 term is implemented (`energy.queueing_delay_s`,
  `energy.freshness_delay_s`) and used by the optimizer and by E5's baseline rows. Measured
  W_q ≈ 1.2 µs against a 250 ms budget, so it does not move the optimum — but docs and code now
  agree, and implementing it exposed a real gap: the model had **no transmit-throughput constraint
  at all**, so a station whose frame queue was 12× oversubscribed (ρ ≈ 11.9) was previously
  reported as feasible. ρ ≥ 1 now yields W_q = ∞ and is filtered.

---

## Method note for the future

The cheap, general check is: **for every model, name the source in the docstring.** Where the source
is "us", the docstring should say so explicitly. A model whose docstring cannot name a source is a
model nobody has checked against the literature — and that is exactly the F9 signature.

---

## F10 — RESOLVED (Mohamed, 2026-07-28): freshness is enforced and optimized

Mohamed's ruling: *"we must take freshness into the optimization problem and must optimize all the
parameters."* The spec supports it — docs/02 §7's verb is **enforce**, and the optimizer's own
docstring had softened that to "annotated, not filtered".

Applied, both ways:

* **Hard constraint.** A configuration that misses D_max is inadmissible, exactly like one that
  misses V. Feasible set 521 → **160**.
* **Fourth Pareto objective.** Alongside bytes, energy and verifiability, so the bytes↔freshness
  trade-off is visible *inside* the feasible region. Frontier 82 → **18** points. Without this the
  largest admissible batch dominates every smaller one and the trade-off disappears.

**Headline: 96.77 % → 75.00 %** (b=31 → b=4, 200 ms, 111.86 µJ). Still ≫ the 40 % criterion.

The co-design frontier this exposes is a better result than the single number was:

| b | auth B/record | cut | freshness | energy |
|---|---|---|---|---|
| 1 | 103.998 | 0.00 % | 50.3 ms | 317.38 µJ |
| 2 | 51.998 | 50.00 % | 100.4 ms | 180.37 µJ |
| 3 | 34.665 | 66.67 % | 150.4 ms | 134.70 µJ |
| **4** | **25.998** | **75.00 %** | **200.5 ms** | **111.86 µJ** |

And a closed form worth stating in the thesis: since fill time dominates D(b), the admissible batch
obeys **b ≲ Λ·D_max**, *independent of encoding and scheme*. At telemetry rates **freshness binds
long before the MTU does** — which reframes T2/T5: the MTU knee is not the operative limit.

Still open: the M/M/1 queueing term docs/02 §7 specifies is not implemented (P3 above). Omitting it
makes D(b) a **lower** bound on true delay, so the constraint is conservative — the safe direction.


---

## T2a — the regime finding (arose from F10, 2026-07-28)

Enforcing freshness raised a question the provenance sweep had to answer: **T2's amplification law
A = M/(M−H_f−g_a) is derived AT the MTU limit. Does it survive when freshness caps the batch first?**

**It does not.** With b fixed by freshness at ⌊Λ·D_max⌋ — independent of s — per-record cost is
C(s) = s + (g_a+H_f)/b and **dC/ds = 1 exactly**. Compression pays 1×, not A×, and the residual
authentication cost becomes a **floor that compression cannot touch**.

Verified numerically: on 802.11 the marginal rate between adjacent encodings is **1.0000** to 12
decimal places, against T2's predicted A = 1.0745.

| link | boundary s < (M−H_f−g_a)/(⌊Λ·D_max⌋+1) | encodings in study | binds | A operative? |
|---|---|---|---|---|
| 802.11 (M=1500) | 232.7 B | 45 – 191 B | **freshness** | **no** — dC/ds = 1 |
| LoRa (M=222) | 19.7 B | 45 – 66 B feasible | **MTU** | **yes** — A = 1.881 |

**This sharpens the thesis rather than weakening it.** The "compression pays ×A" leverage that
motivates the LoRa arm (docs/30) is real *and exclusive to it*: on 802.11 at telemetry rates the MTU
knee is simply never reached. Implemented as `optimizer.binding_constraint` /
`effective_amplification`; four tests pin the regimes and the boundary.

---

## F5 — DECIDED (2026-07-28): adopted on the LoRa arm only; 802.11 keeps per-record chaining

> **Outcome.** Mohamed adopted per-frame chaining **on LoRa only**. The analysis below stands as
> written; what changed is the verdict. On LoRa the regional payload limit binds, so the saving
> converts into **2.7× the sustainable record rate** (b 3→8 at DR5, Λ 0.076→0.203 rec/s) — worth the
> trade. On 802.11 freshness binds (T2a, dC/ds = 1), so the same change buys ~6 % total energy and
> **no extra records**, which does not pay for losing independent per-record tamper-evidence.
> The "−34 % airtime" row below is the **802.11** figure and is the one now declined.
> See docs/02 §9b and DECISIONS.md.

### The original investigation, unchanged


**The measurement.** Every record carries `prev_hash` = SHA-256 of the previous record — 32 bytes
that no encoder can shrink, because a hash is indistinguishable from noise:

| encoding | record | of which is the 32 B chain hash |
|---|---|---|
| JSON | 191.09 B | 16.8 % |
| CBOR | 66.25 B | 48.3 % |
| **delta** | **45.00 B** | **71.1 %** |

So delta compresses the *telemetry* to ≈13 B and then carries 32 B of hash. **Compression has
already hit a floor it cannot cross**, and that floor is the chain, not the codec.

**The redundancy.** Records travel b=4 to a frame under one signature. Inside a frame the receiver
can *derive* every prev_hash except the first, because `prev_hash_{i+1} = H(record_i)` and record_i
is fully known once its own prev_hash is known. Only the first link — which ties this frame to the
previous one — must be transmitted.

**Proven, not argued** (`test_chain_reconstructs_from_one_link_per_frame`): shipping one link per
frame plus the record bodies reconstructs records that are **byte-identical** to the originals, and
the rebuilt ledger satisfies `Chain.verify()`. A companion test pins that the *first* link is not
redundant — dropping it would let frames be reordered or lost undetected.

**What it would be worth** (delta, b=4):

| | now | one link per frame |
|---|---|---|
| record | 45.00 B | **21.00 B** (−53 %) |
| total on-air per record | 71.00 B | **47.00 B** (−34 % airtime and radio energy) |
| auth fraction φ | 58.7 % | **75.3 %** — T1 gets *stronger* |
| auth-byte headline | 75.00 % | **75.00 % — unchanged** (prev_hash is payload, not auth) |

**The honest trade-off.** This is a **wire-format** change, not a ledger change: the receiver
reconstructs and stores full per-record hashes, so the stored ledger and `Chain.verify()` are
untouched. What changes is that *within* a frame, tamper-evidence then rests on the frame signature
rather than on independently transmitted hashes. Since a frame is atomic (all-or-nothing, which is
exactly T3's V_B = 1−p) and signed over its ordered records, the two are equivalent in strength —
but they are no longer *independent* mechanisms, and the reconstruction assumes frames stay atomic.

⚠️ **Decision for Mohamed — the wire format is frozen under D6, so this is not mine to take.**
1. **Adopt it.** ~34 % less airtime and radio energy per record; re-freeze every size-dependent
   artifact (E1, E2, E3, framesizes, E5) and update T1's φ table. Large blast radius.
2. **Leave it, and state it.** Document that per-record chaining costs ~34 % of on-air bytes, and
   say what it buys (independent, per-record tamper-evidence that does not rely on the signature).
   *This is the current state and needs no re-freeze.*
3. **Adopt it for the LoRa arm only**, where 34 % of airtime is worth far more and the MTU binds.

Either way the *finding* is worth reporting: **the chain, not the codec, is what limits how small an
authenticated telemetry record can get.**

---

## F12 — the arrival rate was one number doing two jobs (2026-07-28, FIXED)

**The defect.** docs/01 §5 defines the aggregate arrival **Λ = Λ_i·N_local**, but
`experiments/e5/config.yaml` set `lam: 20` and the optimizer used that single value for two
different quantities:

| constraint | correct rate | what it got |
|---|---|---|
| freshness `b/Λ ≤ D_max` | **per-node** — a UAV batches its own records | 20 ✓ |
| verify throughput `t_vf·Λ ≤ 1` | **aggregate** — a receiver verifies everyone's | 20 ✗ (should be 1000) |

The verify-throughput constraint was under-counted by a factor of N_local: it was silently testing
a **one-sender network**.

**It changed results.** With the aggregate rate counted, verification capacity scales with fleet
size and slow verifiers drop out:

| N_local | Λ aggregate | schemes still feasible | placements |
|---|---|---|---|
| 1 *(the old behaviour)* | 20 | bls, ecdsa, ed25519 | A,B,C,D |
| 10 | 200 | bls, ecdsa, ed25519 | A,B,D — **C gone** |
| 25 | 500 | **ecdsa, ed25519 — BLS gone** | A,B,D |
| 50 | 1000 | ecdsa, ed25519 | A,B,D |

**This strengthens T4.** Ed25519 does not merely win on energy: beyond ~17 neighbours BLS
cross-signer aggregation is **not verifiable at all** — the receiver cannot keep up. The previous
model hid that by checking against one sender's output.

**Fixed:** `Constraints` now carries `lam` (per-node) and `n_local`, with `lam_aggregate` as a
derived property used only by the verify-throughput constraint. `n_local: 50` added to the E5
config. Two tests pin the split and the fleet-size behaviour.

---

## Channel capacity is now a constraint, and the baselines fail it

The NS-3-validated broadcast model was used to *check* the airtime model but never to *constrain*
the optimizer. It now is (docs/02 §6b): `channel_utilisation` computes offered ÷ deliverable frames
at each configuration's own frame size, and U ≤ 1 is hard.

**The finding this produced.** At the stated operating point (N_local=50, Λ_i=20 rec/s):

| configuration | frames needed | channel delivers | U | |
|---|---|---|---|---|
| A+JSON (naive) | 1000 /s | 438 /s | **2.28** | **cannot run** |
| A+CBOR (Pillar-1) | 1000 /s | 654 /s | **1.53** | **cannot run** |
| optimized delta+Ed25519 B b=4 | 250 /s | 452 /s | **0.55** | fits |

**The baselines are not merely wasteful at fleet scale — they are unrunnable.** That reframes the
headline: the co-design is the difference between a system that works at 50 UAVs and one that does
not, which is a stronger claim than "75 % fewer authentication bytes".

**Method note (Law 6).** My first version of this calculation compared 284–644 B configurations
against the goodput measured at 1400 B frames and concluded everything fitted with ~2× headroom.
Capacity is strongly frame-size dependent, so that was wrong by about 2× at the critical corner. It
was caught because the frame-rate arithmetic disagreed with the byte arithmetic. Capacity is now
always evaluated at the configuration's own frame size, and a test pins that smaller frames get
*less* capacity.

⚠️ **Open: DCF access delay is not modelled.** D(b) covers fill + airtime + the node's own frame
queue, not waiting for a contended medium. At U → 1 real latency rises far above D(b) invisibly, so
the freshness figure is credible only at low U. `channel_util` is now reported next to it.

---

## F13 — the auth-byte headline is placement×batching ALONE; encoding and scheme contribute zero ⚠️
*Found 2026-07-28 during the pre-P8 full audit. **Not a bug — a framing error.** No number changes;
what changes is what we are allowed to claim.*

**The arithmetic.** On-air authentication overhead per record is

        auth(b) = (H_f + g_a) / b            for placements B/C/D
        auth(1) = H_f + g_a                  for placement A (inline, b=1)

`s` — the encoded record — **does not appear**. So the headline metric is a function of placement
and batch only. Ed25519 and ECDSA-P256 are both 64 B, so the *scheme* axis cannot move it either
(BLS's 96 B moves it the wrong way).

**Verified against frozen E2, independently of the model code** (`bytes_per_rec − s`, M=1500):

| | JSON | CBOR | MessagePack | delta |
|---|---|---|---|---|
| placement A, b=1 | 103.995 | 104.002 | 104.000 | 103.998 |
| **placement B, b=4** | **25.995** | **26.002** | **26.000** | **25.998** |

**Identical to three decimal places across all four encodings.** The 75.00 % cut is
(104 − 26)/104 — it would be reported unchanged if the encoding axis were deleted from the study.

### The sharpest form: the headline is algebraically **1 − 1/b**

Both the baseline and the optimized configuration carry the *same* per-frame cost H_f + g_a. The
baseline divides it by 1, the optimized by b. So the reported cut is

        cut = [(H_f+g_a) − (H_f+g_a)/b] / (H_f+g_a)  =  **1 − 1/b**

**Every symbol cancels.** Verified by substitution over H_f ∈ {20,40,80,200} × g_a ∈ {48,64,96}:
all twelve give **75.0000 %**. The number is invariant to the header size, the signature size, the
encoding and the scheme. At b = 4, 1 − 1/4 = 0.75 exactly — which is why the headline reads
75.00 % and not 74.8 % or 75.3 %.

**So the headline carries exactly one piece of information: b = 4.** And b = 4 is not an
optimization outcome either — it is ⌊Λ·D_max⌋ = ⌊20 × 0.25⌋ = 5, reduced to 4 because b=5 puts fill
time at exactly 250.0 ms and the airtime term pushes it over the bound. **b is fixed by two model
inputs, Λ and D_max.** The optimizer confirms it; it does not discover it.

*(Corollary, useful elsewhere: because H_f cancels, the headline is immune to it. This was later
confirmed the hard way — B1 measured H_f = 44 B, not the assumed 40, and the headline did not move
at all. H_f still matters for T6, b_max, total bytes and channel utilisation.)*

**Why this was not visible earlier.** T2a is the same fact seen from the other side: when freshness
binds, b = ⌊Λ·D_max⌋ is *independent of s*, so dC/ds = 1 and the encoding decouples from the batch.
T2a stated the consequence for compression leverage; it did not state the consequence for **the
headline metric's attribution**, which is stronger and more damaging to the claim as written.

**What each axis actually buys** (A+CBOR baseline 170.252 B/rec → optimized delta/B/b=4 70.998):

| axis | metric it moves | magnitude |
|---|---|---|
| placement × batching | **auth bytes** 104 → 26.0 | 75.00 % — the headline; **78.6 %** of the total saving |
| encoding | **payload bytes** 66.25 → 45.0 | 32.1 % — **21.4 %** of the total saving |
| scheme | *neither* (64 B either way) | selected on **energy / verify-throughput / feasibility**, not bytes |
| | **total bytes/record** | **58.3 %** |

**The honest claim, and the dishonest one.**

* ✗ *"Co-optimizing encoding × authentication placement × signature scheme × batching cuts on-air
  authentication by 75 %"* — implies four contributing axes. **Two of them contribute nothing to
  that number, and the number itself is 1 − 1/b.** This phrasing is in docs/00, the abstract and
  the conclusion, and must go. Presented as a headline it invites the fatal reviewer question
  *"is your main result just the definition of batching?"* — to which, for this metric alone, the
  answer is yes.
* ✓ *"Authentication placement and batching cut on-air **authentication** bytes 75.0 %; encoding
  cuts **payload** bytes a further 32.1 %; together, **total** on-air bytes fall 58.3 %. The scheme
  axis is byte-neutral and is decided on energy and verify-throughput."*

**This does not weaken the thesis — it relocates the contribution.** The defensible co-design claim
is the *joint feasibility* one, which genuinely needs all four axes plus the channel: **at N=50 and
Λ=20 the baselines are not merely wasteful, they are unrunnable** (U = 2.28 for A+JSON, 1.53 for
A+CBOR, vs 0.55 optimized — F12/§6b), and the frontier is 4-objective (bytes, freshness, V, energy)
with hard constraints from three different physical sources. A single-axis study cannot produce that
result. The error was compressing a four-objective feasibility result into a one-number byte claim
and then attributing that number to all four axes.

**Actions.** (i) headline sentence corrected in docs/00, docs/archive/NARRATIVES_2026-08.md, paper abstract +
conclusion; (ii) the decomposition table above added to the results section — it is *more*
informative than the single number; (iii) `test_headline_decomposition.py` pins the encoding-
independence so the claim cannot silently regress.

---

## F14 — the energy model under-predicts CPU energy by ~32 %, uniformly across configurations
*Opened 2026-07-29 from the composition check; **CLOSED the same day by the first end-to-end
measurement**, which corrected the interim conclusion. Both halves are recorded — the wrong
inference and the measurement that overturned it.*

### What D1 asked
P7b measured every *input* to the energy model — `p_cpu_w`, `p_radio_w`, all per-operation timings —
but nothing measured its *output*. `models.energy.per_record` composes `t_enc + t_sign/b + t_verify/b`
and multiplies by power. A model can be built from correct pieces and still be wrong, because
composition is where the assumptions live.

### Two defects in the harness, found by running it
1. **The prediction included `t_verify`; the pipeline never verifies.** The first run compared a
   sender-side measurement against a sender+receiver model, inflating the prediction ~1.9×. The
   harness now predicts the sender side only and says so in its banner.
2. **The manifest schema did not match the reducer** (`label` vs `kind`/`op`), so windows could not
   be paired. Fixed at source rather than by hand-editing the artifact.

### The measurement (INA219, pi-A, 5 reps per configuration, 60 s windows)

| configuration | predicted | measured | gap | ΔP |
|---|---|---|---|---|
| optimized delta/B, b=4 | 44.25 µJ/rec | **58.38** | **+31.95 %** | 0.732 W |
| A+CBOR baseline, b=1 | 87.83 µJ/rec | **118.83** | **+35.30 %** | 0.755 W |

Well outside the ±10 % acceptance band. It decomposes into two roughly equal factors, both pushing
the same way:

* **Time (+13.3 %)** — measured pipeline 81.0 µs/record against the model's 71.5 µs (components
  re-measured on the Pi in the same process, so like-for-like). The **chain hash is 4.64 µs/record
  and the model has no term for it**; frame assembly accounts for the rest. This is the original
  F14 defect and it stands.
* **Power (+15.5 %)** — the composed pipeline draws **0.732 W**, not the **0.634 W** `p_cpu_w` from
  P7b. That constant is the *median incremental power over eight isolated primitives*; a real
  pipeline has a different instruction mix (bytes/list churn between crypto calls) and draws more.
  **Using one `p_cpu_w` for every configuration is itself a modelling simplification**, and this is
  the first evidence of its size.

Cross-check (Law 6): the energy run's own throughput implies 79.9 µs/record against 81.0 µs from an
independent benchmark — 1.4 % apart, so the two routes corroborate.

### ⚠️ RETRACTION: the interim claim about direction was wrong
Between the composition check and the measurement, this audit stated that the model **"overstates
the optimized configuration's energy advantage by ~4 points."** That was inferred from an *x86
timing* check (+6.73 % at b=4 vs +2.52 % at b=1) on the reasoning that the omitted per-record costs
do not amortize over b. **The end-to-end measurement does not support it:**

| | predicted | measured |
|---|---|---|
| advantage (baseline ÷ optimized) | 1.985× | **2.035×** |

Both configurations are under-predicted by a similar factor, and the **baseline slightly more**
(+35.30 % vs +31.95 %), so the model very slightly **understates** the advantage — 2.5 % in the
opposite direction. The reason the x86 inference misled: at b=1 the omitted framing is charged once
per *record* rather than once per *four*, but the base it is measured against is also ~2× larger
(one full signature per record), and on ARM the second effect dominates. **The claim is withdrawn
and replaced by the measurement.** It was propagated to `models/energy.py`, the paper's limitations
section, OPEN_ITEMS and the status board; all four are corrected.

### What this means for the thesis
* **Byte results are power-free and entirely unaffected.**
* **The energy column is systematically ~32 % low in absolute terms**, and this must be stated. It
  is *not* a fabricated correction factor — nothing is rescaled — it is a measured, reported gap.
* **Relative energy comparisons survive**, because the bias is near-uniform across configurations
  (31.95 % vs 35.30 %). T4's scheme crossover, which compares verify times with the same omitted
  terms on both sides, is unaffected to first order.
* A correct fix needs an **ARM SHA-256 measurement** plus a per-configuration `p_cpu_w`, neither of
  which exists yet. Patching with the x86 hash figure would be the fabrication Law 7 forbids, so the
  gap is documented rather than closed.

*Artifacts: `results/hw/energy/e2e/energy_d1{,_baseline}-summary.csv`, manifests and raw samples.
Harness: `hw/validate_energy_e2e.py`.*

### CLOSURE (same day): both causes found and fixed, gap 32 % → 7.5–14.3 %

**D7 — the chain-hash term.** SHA-256 of one chain link measured on authbc-pi4a with the P1 harness:
**2745.5 ns** over a 45 B input (prev_hash 32 + delta body 13). Added as `Measured.t_hash_s` and
charged **2× per record** — the sender hashes to extend the chain, the receiver re-hashes to verify
it — and it does **not** amortize over b, because the chain is per-record by construction. E5's
optimized row moved 112.0818 → 115.5631 µJ/record, matching the predicted +3.481 exactly.

**D6 — and the premise of D6 was wrong.** The item asked whether `p_cpu_w` is
configuration-dependent. Metered on all four E5 configurations:

| configuration | b | ΔP |
|---|---|---|
| optimized delta/B | 4 | 0.732 W |
| D-over-agg cbor/D | 40 | 0.744 W |
| A+CBOR (Pillar-1) | 1 | 0.755 W |
| A+JSON naive | 1 | 0.760 W |

**A 3.8 % spread — so no, it is not configuration-dependent.** What was wrong is that 0.634 W was
the median over eight *isolated primitives*, which understates any *composed* pipeline by **18.2 %**.
Adopted **0.749 W** (median of the four). Keeping one constant matters: a per-configuration power
would require building and metering a design before it could be modelled, which defeats the model.

**Residual after both fixes**, model vs measurement, sender side:

| configuration | model | measured | gap |
|---|---|---|---|
| optimized delta/B, b=4 | 54.33 µJ/rec | 58.38 | **+7.5 %** |
| A+CBOR, b=1 | 105.81 | 118.82 | **+12.3 %** |
| A+JSON, b=1 | 106.53 | 121.77 | **+14.3 %** |
| D-over-agg, b=40 | 41.46 | 47.02 | **+13.4 %** |

**All of the residual is frame assembly** — list building, byte concatenation and slicing between
crypto calls. It is **deliberately not charged**: that is CPython overhead of a prototype, and a
compiled implementation would carry a fraction of it. Charging it would make the model describe
*our Python code* rather than the design under study. Every energy figure is therefore a **lower
bound by roughly 10–14 %**, and is reported as such.

*Independence note: the timings (`t_enc`, `t_sign`, `t_hash`) come from the P1 micro harness, not
from these energy runs, so the time-residual column above is an independent comparison. `p_cpu_w`
is a measured input taken from these runs, so the power term is not independently validated by
them — that is stated rather than papered over.*

---

## ~~F15~~ — **RETRACTED THE SAME DAY IT WAS WRITTEN (2026-07-29). The finding was wrong.**
*Kept in full, because a retracted finding is evidence about the process and deleting it would hide
an error rather than correct it.*

**What F15 claimed.** That the "≤0.36 % on every quantity" validation of Ma & Chen's broadcast model
was really one comparison (throughput) restated three times, because the p_s and idle-slot columns
had been *back-derived from the measured throughput* rather than measured independently. Two pieces
of "evidence" were offered: (i) the trace columns in `ns3_dcf_residual.csv` disagreed with the model
by +10…+121 %, and (ii) the NS-3/model ratio for p_s tracked the ratio for throughput to 2 parts in
10 000 across all five N.

**Both were wrong.**

**(i) was a data-handling error of mine.** `ns3_dcf_residual.csv` contains **both unicast and
broadcast rows**. I aggregated across all of them; the validation is broadcast-only. Filtering
correctly (`mode == "broadcast"`, median, exactly as `test_broadcast_residual.py` does) reproduces
the audit's published table *to the digit*:

| N | model p_s | measured p_s (ns-3.41) | audit's published value |
|---|---|---|---|
| 5 | 0.7703 | 0.7712 | 0.7712 ✓ |
| 10 | 0.5551 | 0.5564 | 0.5564 ✓ |
| 20 | 0.3154 | 0.3143 | 0.3143 ✓ |
| 35 | 0.2195 | 0.2195 | 0.2195 ✓ |
| 50 | 0.2227 | 0.2234 | 0.2234 ✓ |

The measurements are genuine, independent, and reproduce. Idle-slots-per-busy-period likewise.

**(ii) was an invalid test.** Throughput and success probability are computed from the *same trace*
and are linked by construction — S is a monotone function of the success rate at fixed slot
structure. Their ratios to the model **must** track each other. I treated an expected correlation as
evidence of fabrication. That is the substantive error: the hypothesis was untestable in the form I
tested it.

**What is actually true, having redone it properly** (broadcast-only, median):

| quantity | ns-3.41 | ns-3.48 |
|---|---|---|
| p_success | ≤0.36 % | **≤2.49 %** (at N=35) |
| idle slots / busy period | ≤0.75 % | **≤0.47 %** |
| saturation throughput | ≤0.36 % | ≤1.44 % |

Two small real corrections survive, and only these:

1. **"≤0.36 % on every quantity" was always slightly optimistic** — the idle-slot column reaches
   **0.75 %** at N=10, a figure visible in the p7 audit's own table. The bound should read ≤0.75 %
   for ns-3.41.
2. **On ns-3.48 the agreement widens to ≤2.49 %**, driven by p_s at N=35.

**Process note.** The failing test `test_broadcast_residual.py` is what exposed this: it expected
p_s ≈ 0.214 where my analysis had produced 0.506, and that contradiction is what sent me back to
the data. The tests caught an error in my *analysis*, which is what they are for. The sequence —
publish a finding, propagate it to five documents, then have a test refute it — is the argument for
running the suite *before* propagating, not after.

---

## F16 — T6 is NOT novel. Prior art found before publication, unlike F9 ⚠️
*2026-07-30, from the prior-art check Mohamed asked for. The result is negative and that is the
point: F9 taught this project to search **before** claiming, and this time we did.*

**What T6 claimed to contribute.** An "authentication-exclusion threshold": a link admits
per-frame-verifiable telemetry only if `s_max = M − H_f − g_a ≥ s_min`, with fragmentation closed
off by T3.

**The inequality is established prior art.** Gündoğan, Amsüss, Schmidt and Wählisch (ACM ICN 2021)
perform exactly this computation for 802.15.4/NDN:

> "we assume the 802.15.4 MTU, a data name of 16 bytes, a structural NDN encoding overhead of
> another 16 bytes, and the link-layer header further consumes 23 bytes … This sums up to 55 bytes
> and leaves 73 bytes for the payload and signature. … Ed25519 … 64 bytes … Yet this reduces the
> available space for application data down to 9 bytes"

That is `M − H_f − g_a = s_max`, computed and used to motivate a design. The same reasoning appears
in the post-quantum literature, where NIST signatures are reported as incompatible with the 372 B
maximum of 5G SIB1 — our "tier 1", the signature alone overflowing the frame.

**The fragmentation step is also known.** That a fragmented unit needs every fragment, giving
`(1−p)^n` delivery, is standard in the 6LoWPAN literature ("the loss of only a single fragment can
render the entire packet invalid"), and "sliced signatures" are an actively proposed workaround.

**So T6 is a synthesis of two established facts, not a new theorem.** Demoted accordingly: it is
stated as an *applied threshold* with prior art cited, not as a contribution.

**What survives as ours, stated conservatively:**

1. **The composition made explicit** — that the sliced-signature escape the literature proposes is
   unavailable whenever `ε ≤ p`, because the verifiability target is then spent entirely on the
   first frame (`n_max = 1`). Each half is known; we have not found the two combined into a
   feasibility condition.
2. **The EU868 partition** — which specific LoRa data rates are excluded and by which tier
   (DR0–DR2 by the signature alone; DR3 by six bytes). That is application of a known bound to a
   link nobody had applied it to, and it is a useful negative result, but it is engineering, not
   theory.

**T2a is left flagged, not cleared.** The searches targeted T6. T2a (amplification `A` is operative
only in the MTU-limited regime; under a freshness bound `dC/ds = 1`) has *not* had an equivalent
check and must get one in the A3 pass before any novelty is implied for it.

**Why this matters more than the finding itself.** F9 cost a retraction because a claim was
published before the literature was read. The correct outcome here is unglamorous — we searched,
found prior art, and downgraded a claim we liked. That is the process working.

---

## F17 — a static type gate found three real defects the test suite could not (2026-07-30, FIXED)

**What prompted it.** Housekeeping, not suspicion: `mypy` was added to the toolchain to close a
professionalism gap. It was expected to find nothing, because the suite was green at 1077 tests.
**Expected before running: 0 substantive findings, some annotation noise.** That expectation was
wrong, and the reason it was wrong is the interesting part.

**What it found.** 18 errors, of which three were genuine design defects rather than annotation
noise:

1. **A Liskov violation across the whole `Framer` hierarchy.** The base class declared
   `unpack(frame, **verifier)` and `pack(records, *, b)`; the subclasses declared incompatible
   narrower signatures — `unpack(frame, *, pk)` in A/B/D but `unpack(frame)` in C, and
   `pack(..., sigs, pks, b)` in C alone. Any code holding a `Framer` and calling it polymorphically
   could therefore raise `TypeError` depending on which placement it was handed. The tests never
   caught it because every call site instantiates a *concrete* placement.
   **Root cause — and it is a modelling fact, not an oversight:** placement C is genuinely
   different. It aggregates signatures produced by *other* senders, so it cannot sign internally
   (needs `sigs`/`pks` on `pack`) and it carries its own public keys in the frame (needs no `pk` on
   `unpack`). The hierarchy had encoded that asymmetry by silently diverging instead of stating it.
   **Fix:** one signature for all four placements, with the placement-specific arguments optional
   and *checked at run time* with a message naming the placement. The asymmetry is now documented
   in the base-class docstring rather than implied by a signature mismatch.

2. **BLS-only methods called through the general protocol.** `micro.py` called `.aggregate()` and
   `.aggregate_verify()` on the result of `get_scheme("bls")`, typed as `SignatureScheme` — a
   protocol that does not declare them. The `crypto/base.py` docstring already said "BLS
   additionally exposes aggregate/aggregate_verify", so the *documentation* was ahead of the
   *types*. **Fix:** an `AggregateScheme(SignatureScheme, Protocol)`, so handing a non-aggregating
   scheme to placement C or the aggregation benchmarks is now a type error rather than a runtime
   `AttributeError`.

3. **Three stale `# type: ignore[arg-type]` suppressions** in `encodings/`, silently dead. Found
   only because `warn_unused_ignores = true` was set. A suppression that no longer suppresses
   anything is a claim that the code is unsafe when it is not.

Also fixed, less interesting: `b_max`/`b_max_inline` were annotated `s: int` while every caller
passes a **measured mean** (float) and relies on the floor being taken on the *quotient* — flooring
`s` first gives a different answer. The annotation was wrong, not the code; widening it to `float`
documents why the `//` is where it is.

**What this says about the test suite.** Nothing bad: 1077 tests are the reason the *numbers* are
trustworthy. But tests exercise the paths that are called, and the LSP defect lives exactly in the
path nobody calls — polymorphic use of a base class. Types and tests fail differently, which is why
both are now in `make all`.

**Standing change:** `make typecheck` is part of `make all` and `.pre-commit-config.yaml`. Config in
`pyproject [tool.mypy]` with `warn_unused_ignores`/`warn_redundant_casts` on, so dead suppressions
cannot accumulate again. Zero suppressions remain in `src/` beyond one documented cast in
`encodings/json_enc.py`, where the JSON wire dict is legitimately a different type from the record
dict (`prev_hash` becomes a hex string).

---

## ~~F18 — the LoRa capacity result corroborated against published measurements~~ ⚠️ **RETRACTED 2026-07-30, same day, by Mohamed**

**The claim was: "our simulation is slightly more optimistic than Haxhibeqiri et al.'s measurement-based
model, so N_max = 5 is not an artifact." That is false, and it was false in the direction that
flattered us.** Superseded by F19. Kept visible because the *way* it went wrong matters more than
the finding did.

**What I did wrong.** I extracted this sentence from the PDF and attributed it to their LoRaWAN
result: *"For 1000 nodes per gateway, around 90 % of packets collide, while the average throughput
per device is around 20 frames per hour."* It is from **§6.2, Figure 14 — their PURE ALOHA model**,
not their LoRa model. Their LoRa figure for the same configuration is **~32 %**.

**The aggravating part.** A search snippet had reported exactly the correct split — 32 % LoRaWAN
versus 90 % pure ALOHA. I overrode it from the PDF, got it backwards, and then wrote a ⚠️ warning
into `docs/literature/README.md` telling future readers that the *snippet* had lied. **The snippet
was right. I was the one who misquoted.** "Quote the PDF" is still the rule; it is not a licence to
stop reading which section the sentence came from — a quotation without its figure number is not a
quotation, it is a fragment.

**Why it survived my own check.** The Law 6 gate asks for an expected value stated in advance. I
stated one for the *arithmetic* (offered-load ratio) and it was correct — 25×, reproduced below in
F19. I never stated an expectation for the *attribution*, so there was nothing for the evidence to
contradict. **A number can be right while the sentence around it is wrong.**

---

## F18 (original text, retained for the record — DO NOT CITE)

**The exposure.** `N_max = 5` at DR5 is one of the two load-bearing claims of the low-rate chapter,
and LoRaWAN scalability papers routinely quote node counts in the hundreds to thousands. A reviewer
who knows that literature will read `5` as evidence of a broken simulation. Until now the number
rested on our own NS-3 runs alone.

**What we checked it against.** Haxhibeqiri, Van den Abeele, Moerman & Hoebeke, *LoRa Scalability: A Simulation Model
Based on Interference Measurements*, Sensors 17(6), 2017 — a model built on measured interference
rather than an analytical idealisation, i.e. an independent and unfavourable comparison.

⚠️ **A secondary source misreported it, and reading the paper mattered.** A search summary
attributed "32 % loss at 1000 nodes" to this paper. The paper says: *"For 1000 nodes per gateway,
around 90 % of packets collide, while the average throughput per device is around 20 frames per
hour."* Had the 32 % figure been used, we would have overstated the disagreement with our own
result. **Quote the PDF, never the summary** — the same discipline as F9 and F16.

**The reconciliation.** Normalising both studies to per-node channel occupancy, computed with our
own `lora.frame_time_on_air_s`:

| | Haxhibeqiri et al. | AUTHBC |
|---|---|---|
| payload / ToA | 20 B / 71.9 ms | **218 B / 363.8 ms** (5.1×) |
| send interval | 180 s at their 1000-node point | **36.4 s** (the 1 % duty-cycle maximum) |
| per-node occupancy | 0.040 % | **1.000 %** (**25×**) |
| criterion | any non-zero throughput | **V ≥ 0.95** |

**Their 1000 nodes carry the same offered load as ≈40 of ours**, and at that load they report ~90 %
collisions. We measure 59 % loss at N=30 and 75 % at N=50. **Our simulation is therefore slightly
more optimistic than their measurement-based model, not more pessimistic** — so `N_max = 5` is not
a simulator artifact. It is what a 218 B frame sent at the maximum legal rate costs.

**Second, independent check** against the textbook pure-ALOHA success curve `e^(−2G)`: measured
0.866 vs predicted 0.852 at N=8; 0.580 vs 0.670 at N=20; 0.253 vs 0.368 at N=50. Better than pure
ALOHA at low load (LoRa capture lets the stronger of two overlapping frames survive), worse at high
load (a gateway has finitely many demodulation paths). **Both deviations are in the physically
expected direction**, which is the useful part — a model that matched pure ALOHA exactly would mean
the simulator was ignoring LoRa physics.

**Limitation this exposed, now stated rather than discovered by a reviewer.** Because the data rate
is a *design variable* here, each run holds one DR fixed, which forfeits the SF quasi-orthogonality
that supplies much of a real deployment's capacity. `N_max = 5` is a **within-one-spreading-factor
bound at the maximum legal rate, not a LoRaWAN network capacity.** Tracked as `OPEN_ITEMS` E7 and
stated in the low-rate chapter.

---

## F19 — what our LoRa simulation actually models, and why `N_max = 5` is a worst case (2026-07-30)

**Supersedes the retracted F18.** Prompted by Mohamed asking two questions I could not answer from
the documentation: *"Haxhibeqiri et al. said 90 % is pure ALOHA and 32 % is LoRaWAN — what is our actual model, and
did we use pure ALOHA or LoRaWAN?"* Both answers required reading source, not notes.

### What Haxhibeqiri et al. report, by figure

| figure | configuration | access | loss @ 1000 nodes |
|---|---|---|---|
| Fig. 6 (§6.1) | 1 channel, 1 SF, 20 B | **LoRa** | ~90 % |
| Fig. 15 (§6.3) | 3 ch × 6 SF = 18 logical | **LoRa** | **~32 %** |
| Fig. 14 (§6.2) | 18 logical | **pure ALOHA** | ~90 % |
| Fig. 11 (§6.2) | 1 channel, 1 SF | **pure ALOHA** | total by 200 nodes |

Their abstract: *"the losses will be up to 32 %. In such a case, pure Aloha will have around 90 %
losses."* **F18 attributed the Figure-14 pure-ALOHA sentence to their LoRa model.** Mohamed was
right; the retraction stands above.

### What we actually simulate

`ns3/authbc-lora-capacity.cc` called `macHelper.SetRegion(LorawanMacHelper::ALOHA)`. Reading
`lorawan-mac-helper.cc::ConfigureForAlohaRegion`, that preset provisions the gateway with
**`maxReceptionPaths = 1`** and **one frequency (868.1 MHz)**. The `EU` preset
(`ConfigureForEuRegion`) provisions **8 reception paths and 3 frequencies**.

So the answer is: **we simulate the LoRaWAN PHY** — real LoRa modulation with the module's
interference and capture model, *not* an abstract ALOHA analysis — **on the module's harshest MAC
preset: one channel, one demodulator, one forced spreading factor.**

### The like-for-like comparison, which does not flatter us

Both studies transmit at the 1 % duty-cycle ceiling (Haxhibeqiri et al.: *"packets were transmitted as soon as
possible, just after the waiting time imposed by the radio duty cycle mechanism"*), so per-node
occupancy is 1 % in both and offered load scales identically as `G = N × 0.01`. **The 25× per-node
load ratio asserted in F18 was an artifact of assuming their traffic was sparse; it is not.**

Their own curve fit `f_MCH_MSF(x) = f_SCH_SSF(x/18)` maps the multi-channel 1000-node point onto
**56 nodes on 1 channel / 1 SF at ~32 % loss**. We measure **74.7 % at N = 50**.

> **We are ≈2.3× more pessimistic than their measurement-based LoRa model.** Most likely cause: the
> single demodulation path. A second concurrent arrival is rejected outright rather than being given
> the capture chance their SX1301 measurements grant it.

**Expected-before-checking (Law 6), stated properly this time:** if the single-demodulator hypothesis
is right, re-running with the `EU` preset (8 paths, 3 channels, same forced SF) must raise `N_max`
**substantially** — and if it does not, the hypothesis is wrong and the loss is coming from the
interference model instead. A `gwRegion` flag has been added to the scenario to run exactly that.

### Consequence for the claim

`N_max = 5` is **not** "LoRaWAN capacity". It is a **worst-case bound: one channel, one demodulator,
one spreading factor.** Labelled that way in the paper, the register and `OPEN_ITEMS` (E8 single-SF,
**E9** single-channel/single-path). The qualitative conclusion the low-rate chapter rests on — that
LoRa is a different regime, not a slow 802.11 — is *strengthened* by being conservative, but the
number must carry its configuration or it is misleading.

### The process lesson, which is the expensive part

F18 passed my Law 6 check because I stated an expectation for the **arithmetic** (the offered-load
ratio) and verified it, while stating none for the **attribution**. The arithmetic was internally
correct and completely irrelevant, because its input premise — that their nodes were sparse — came
from a sentence I had misread. **A verified number inside a misattributed sentence is still wrong,
and it is more dangerous than an obvious error because the verification feels like diligence.**
Extend the rule: when a comparison rests on a source's operating point, state and check the
**operating point**, not only the derived quantity.

---

## F20 — the LoRa arm now has an external baseline, and it agrees (2026-07-30)

**Prompted by Mohamed:** *"why didn't we use Haxhibeqiri et al.'s model and test it with our optimizer and
add them as a comparison?"* There was no good reason. I read the paper *after* the LoRa result
existed and treated it as a yardstick to quote rather than a model to run. It is stated in closed
form and was implementable all along.

### What was implemented

`lora.haxhibeqiri2017_loss_pct()` and `lora.haxhibeqiri2017_n_max()` implement their **Eq. (8)** — a degree-5
polynomial fitted at R² = 0.997 to *total* packet loss (collisions **plus** wrong-payload-CRC),
measured on real SX1301 hardware — together with the scaling laws Eqs. (9)–(11) that generalise it
by the number of non-interfering logical channels.

**Why it is applicable to us despite their 20 B frames and our 218 B ones:** the model is
parameterised by *node count at the 1 % duty-cycle ceiling*. At that ceiling every node occupies
1 % of the channel whatever its SF or frame length, so offered load is `0.01·N` in both studies.
This is the same normalisation that F19 established; here it is load-bearing rather than incidental.

### Validation — against the paper's own prose, not against our expectations

| logical channels | Eq. (8) at N = 1000 | what the paper states |
|---|---|---|
| 1 (1 ch × 1 SF) | **86.6 %** | "around 90 % of all packets are collided" (Fig. 6) |
| 6 (1 ch × 6 SF) | **65.3 %** | "around 68 % for 1000 nodes per gateway" (Fig. 7) |
| 3 (3 ch × 1 SF) | **80.0 %** | "around 75 % … **lost due to collisions**" (Fig. 8) |
| 18 (3 ch × 6 SF) | **32.4 %** | "In total, **32 %** of packets are lost" (Fig. 9) |

Three land within ~3 points. The fourth looks 5 points high until you read the quantity that
sentence names: Fig. 8's 75 % is **collisions only**, while Eq. (8) fits the *total*, so the model
*must* come out above it. Asserted as such in `tests/test_haxhibeqiri2017_external_model.py`.

### The result

| | AUTHBC ns-3 | Haxhibeqiri et al. 2017 |
|---|---|---|
| **N_max at V ≥ 0.95** | **5** | **4** |

**Two independent methods — a discrete-event simulation of the LoRa PHY, and a polynomial fitted to
hardware interference measurements — land one node apart on the number the low-rate chapter rests
on.** That is the external baseline item A7 was missing, and it is a far stronger statement than the
one retracted in F18.

**Do not over-read the agreement.** Below N ≈ 10 their polynomial is dominated by its 1.7833
intercept, which is a fitting artifact (it predicts 1.78 % loss at zero nodes), so their N_max = 4
carries the fit's error rather than a measurement. The agreement is the right *order*, obtained
independently; it is not a precision result.

### The shape disagreement, which is the informative part

There is a **crossover at N ≈ 8**:

| N | AUTHBC loss | Haxhibeqiri et al. loss | |
|---|---|---|---|
| 5 | 0.0 % | 5.1 % | we are **more optimistic** |
| 8 | 13.4 % | 7.0 % | we are 1.9× more pessimistic |
| 30 | 59.0 % | 19.9 % | 3.0× |
| 50 | 74.7 % | 29.9 % | 2.5× |

Consistent with F19's diagnosis: at low load our capture model saves frames their fit's intercept
penalises; at high load our **single demodulation path** rejects concurrent arrivals outright, which
their SX1301-based model does not. The two disagreements have different causes and both are in the
direction the configurations predict — which is why this is corroboration rather than coincidence.

### One defect found in their published model

⚠️ **Eq. (8) is not monotone.** It peaks at x ≈ 723 (86.61 %), falls to 85.01 % at x ≈ 923, then
rises again — i.e. it says adding 200 nodes *reduces* loss. The excursion is 1.6 points on a 0–90 %
curve at R² = 0.997, so it sits inside the fit's own residual and is an artifact of fitting a
quintic, not a claim about LoRa. It is asserted in the test suite rather than smoothed away, so a
future reader meets the explanation instead of suspecting our implementation. It does not touch any
AUTHBC result: our operating region is N ≤ 50, an order of magnitude below the turning point.

### Consequence

`make exp-lora-external` emits `results/raw/lora_external_check.csv`. **A7 is closed for the LoRa
arm** (the 802.11 arm already had Bianchi and Ma & Chen). `N_max = 5` remains labelled as a
worst-case, single-channel/single-demodulator/single-SF bound per F19 — but it is now a
*corroborated* worst case.

---

## F21 — the LoRa arm is a star topology, and what that does and does not invalidate (2026-07-30)

**Prompted by Mohamed:** *"we suppose to do this work to a decentralized ad hoc network — does the
LoRa model and what we simulated apply for this?"* It is the sharpest question asked of this work so
far, and the answer required reading the scenario rather than the notes.

### The mismatch is real

`authbc-lora-capacity.cc` creates `nGateways = 1` and reports
`delivered_frac = received_by_gateway / sent`. It is **N end devices → 1 gateway**. Meanwhile the
802.11 arm is a genuine single-collision-domain broadcast among peers, and the thesis framing —
FANET, 3GPP TS 22.125 §5.2.2 *direct UAV-to-UAV local broadcast* — is decentralised.

This is not a simulator artifact that can be configured away: **LoRaWAN is by specification a
star-of-stars topology and has no peer-to-peer mode.** UAV-to-UAV over LoRa means *raw LoRa* — the
PHY without the LoRaWAN MAC — which the module does not implement. So the two arms of the thesis
were, until now, answering topologically different questions without saying so.

### What transfers anyway, and why

**Collision statistics at a receiver depend on how many transmitters are concurrently in range, not
on what the receiver is plugged into.** From the viewpoint of a single receiver, `N` end devices
sending to a gateway and `N` peers sending to one peer produce the same arrival process. The star
simulation is therefore a valid model of **one receiver in an ad hoc network**, with the mapping

> star with N end devices ≈ ad hoc with N+1 nodes, from one receiver's viewpoint

because in ad hoc the receiver is itself one of the nodes and does not interfere with itself.

### ⚠️ This inverts E9

E9 recorded the `ALOHA` preset (1 channel, **1 demodulation path**) as unrealistically harsh, on the
grounds that a real gateway has 8. That reasoning was right for a *gateway* and wrong for our actual
system. **A UAV peer has one radio and one demodulator.** The preset I flagged as a limitation is the
*appropriate* model for the decentralised case, and the `EU` preset (3 channels, 8 paths) answers a
different question — infrastructure collection — rather than a more realistic version of ours.

`N_max = 5` therefore stands as the **ad hoc** number, and it now stands for the right reason rather
than by accident.

### What the star simulation still does not model

1. **Half-duplex.** A LoRa radio cannot receive while transmitting. Each node is blind for its own
   364 ms frame, ≈1 % of the time, so it misses roughly **2 %** of any given peer's frames (the
   ALOHA vulnerability window is twice the frame time). Small at N = 5, and it is a loss the
   gateway never suffers.
2. **Full replication.** Our `V` is a *per-receiver* metric, identical in definition to the 802.11
   arm. A record reaching **every** peer in one broadcast has probability ≈ `p^(N-1)`: at
   `p = 0.95, N = 5` that is **0.815**, not 0.95. A ledger that requires every node to hold every
   record in a single hop would need gossip or relay, which is an application-layer mechanism
   outside this thesis's scope — but the paper must say so rather than let "decentralised" imply it.
3. **Spatial diversity.** Peers sit at different distances, so capture resolves differently at each
   receiver; a gateway is a single, usually well-sited, vantage point.

### Also found while checking

The `ALOHA` preset sets its sub-band duty cycle to **1 (100 %)** —
`AddSubBand(SubBand(868.0e6, 868.6e6, 1, 14))` — so the MAC does **not** enforce the 1 % limit in our
runs. The 1 % offered load comes from our application period (`appPeriodS = 38.4` s against a
≈384 ms frame) instead. Self-consistent and correct, but it was undocumented, and anyone changing
`appPeriod` without changing the preset would silently violate the regulation the whole LoRa arm is
built around.

### Consequence

E9 is **reframed, not closed**: the `EU`-preset run is still worth doing, but as an
*infrastructure-variant comparison*, not as a correction to the ad hoc number. New item **E10**
records the half-duplex and full-replication gaps. The paper's low-rate section now states the
topology explicitly instead of leaving "LoRaWAN uplinks" to imply it.

---

## F22 — the "LoRaWAN has no peer-to-peer mode" claim, checked against the literature (2026-07-30)

**Prompted by Mohamed:** before accepting F21's reframing (*"what if a ground gateway collected the
ledger instead?"*) and spending an NS-3 rebuild on it, verify that the claim underneath it is
actually true. It was asserted from the specification and from module source, not from literature.

**Verdict: the claim holds, in almost the words used.** Three peer-reviewed sources, all now held in
`docs/literature/`, all Crossref-verified.

### 1. LoRaWAN is star-only — confirmed

Paredes, Kaushal, Vakilinia & Prodanoff, *LoRa Technology in Flying Ad Hoc Networks: A Survey of
Challenges and Open Issues*, Sensors 23(5):2403, 2023:

> "LoRaWAN—a protocol used to create a **star topology** network using LoRa technology. However, when
> it comes to MANETs and FANETs, **LoRaWAN presents some limitations regarding its star topology, its
> medium access control (MAC) layer and its lack of routing procedures**."

> "These network elements typically connect in a **star-of-stars topology**."

Berto, Napoletano & Savi, *A LoRa-Based Mesh Network for Peer-to-Peer Long-Range Communication*,
Sensors 21(13):4314, 2021, in its abstract:

> "A LoRaWAN network **assumes a star topology** where each of the nodes communicates with multiple
> gateways" — and their contribution is a mesh "**not relying on LoRaWAN**… **without the use of
> gateways**."

So peer-to-peer LoRa exists and is an active area, but it is built by *discarding* the LoRaWAN MAC.
That is exactly what F21 asserted.

### 2. Half-duplex and pure ALOHA are specification properties, not our modelling choices

Paredes et al., on LoRaWAN device classes:

> "**Class A**: The end devices of this class are **half-duplex transceivers that implement pure
> ALOHA** for their uplink transmissions… The receiver remains off, except for [the receive windows]."

Berto et al., on their peer-to-peer implementation:

> "Since the employed controller **only permits half-duplex communication**, the overall transceiver
> system should be designed to spend as much time as possible in an active listen state so that
> expensive retransmissions [are avoided]."

**This independently validates two things we had derived ourselves:** our use of a pure-ALOHA uplink
(it is what Class A specifies), and E10's half-duplex caveat (it is a real design constraint that
peer-to-peer LoRa implementers have to engineer around).

### 3. The gap is real, which is useful positioning

Paredes et al.'s own conclusion, from a 2023 survey:

> "Though **not much research work has been conducted on using LoRa as a mesh backhaul for air-to-air
> links**, this technology can be useful to maximize the communications range between UAVs in
> low-data-rate applications."

and earlier: "there is **little research activity on FANETs using LoRa technology**."

### What this changes

**Nothing needs retracting.** F21's reframing stands and is now cited rather than asserted. Three
consequences:

1. The paper's topology caveat now carries `\cite{paredes2023lorafanet,berto2021loramesh}` instead of
   resting on our reading of the specification.
2. **The gateway framing is the honest one for a LoRaWAN simulation.** A LoRa UAV-to-UAV ledger is
   possible, but it is a *different system* — raw LoRa plus a custom MAC and routing — not a
   configuration of what we simulated. Presenting our result as an ad hoc LoRa capacity without that
   caveat would have been wrong.
3. ⚠️ **A limitation of scope, now stated:** where the 802.11 arm is genuinely decentralised, the
   low-rate arm answers the *infrastructure-collected* variant. The two arms bracket the design space
   rather than being the same experiment at two data rates, and the paper says so.

⚠️ **Identified but NOT read, so not cited for any specific number:** *Swarm of Drones Using LoRa
Flying Ad-Hoc Network* (IEEE, 2021) builds a LoRa FANET with DSDV routing; secondary summaries report
it uses listen-before-talk and dedicated TX/RX radios on a single channel — which would corroborate
both our single-channel argument and E10's half-duplex point. **Not claimed here, because the F18
lesson is that a summary is not a source.** Worth obtaining before the defence.

---

## F23 — hardware says the LoRa capacity result is range-limited, and our own radius breaks it (2026-07-30)

**Mohamed supplied the paper** (`zirak2021.pdf`, a scanned IEEE copy with no text layer — read by
rendering the pages) after F22 listed it as identified-but-unread. It turned out to carry more than
the corroboration it was fetched for.

**Zirak, Shashev & Shidlovskiy, "Swarm of Drones Using LoRa Flying Ad-Hoc Network", 2021 ICIT,
pp. 400–405, DOI 10.1109/ICIT52682.2021.9491655.**

### It confirms F21/F22 in the strongest terms yet — from the abstract

> "the Media Access Control (MAC) level protocol **LoRaWAN only supports star topology**. This paper
> contributes towards decentralization by creating a Flying Ad-Hoc Network (FANET) using LoRa … with
> a customized Destination Sequenced Distance Vector (DSDV) routing protocol **optimized for a single
> channel**. Results show that … **Listen Before Talk (LBT) reduces idle wait time**, and **dedicated
> transmitter/receiver improves Packet Delivery Ratio (PDR)**."

Four of our positions, independently stated by people who built the thing:
* **LoRaWAN is star-only** — F21/F22.
* **A single channel is the right choice for an ad hoc LoRa swarm** — `TRADEOFFS.md` §1a (now the trade-off register in `docs/DECISIONS.md`), which we
  argued from the sub-band duty cycle and single-radio reception. They reached it by building one.
* **Half-duplex is a real cost with a known fix** — E10. Their fix is *dedicated TX and RX radios*,
  and they measure the improvement (their Fig. 10).
* Their intro also notes LoRaWAN assumes transmission "**in hours or days** … But the frequency of
  data transmission in a swarm will be much greater … **in seconds or milliseconds**" — precisely the
  mismatch our low-rate arm quantifies.

⚠️ One position of ours it **does not** support: they use **LBT**, not pure ALOHA. Our uplink is pure
ALOHA (correct for LoRaWAN Class A, per F22), so a real LoRa FANET with carrier sense would collide
*less* than we model. One more respect in which `N_max = 5` is conservative.

### The finding it actually delivered: we do not model link loss at all

Their **Table I** is a hardware PDR-versus-range measurement over 1000 packets, first hop, field
test — with two drones and a base station, so contention is negligible and the numbers isolate
**range-dependent link loss**:

| range | 200 m | 500 m | 600 m | 1000 m |
|---|---|---|---|---|
| measured PDR | 0.9711 | **0.9550** | **0.9399** | **0.9045** |

**Our scenario is configured with `radiusMeters = 1000` and `realisticChannelModel = false`.** At
that range we simulate **zero** link loss and report delivered = 1.0000 at N ≤ 5. Hardware measures
**0.9045**. *Our idealised channel is 9.6 percentage points optimistic at our own deployment radius.*

**Stated before computing (Law 6):** link loss and collision loss are independent, so delivery is
`P_link(range) × P_no_collision(N)`; therefore any range whose measured link PDR is already below
0.95 must make V ≥ 0.95 unreachable at *every* node count, and their table crosses 0.95 between 500
and 600 m. Computed:

| range | N_max at V ≥ 0.95 |
|---|---|
| 200–500 m | **5** |
| 600–1000 m | **0** |

Exactly as predicted, which is the useful part: the prediction was structural, not fitted.

### Consequence — the headline survives, with a qualifier it did not have

**`N_max = 5` holds only within ≈500 m.** Beyond that the criterion fails on path loss alone, before
a single collision, and capacity cannot rescue it. At the 1000 m radius our own scenario configures,
`N_max = 0`.

This does not overturn the low-rate chapter's argument — LoRa remains a different regime, and the
result is *conservative* in every other respect (single channel, single demodulator, pure ALOHA
rather than LBT). But a capacity number quoted without its range is incomplete, and ours was. It is
the LoRa counterpart of the 802.11 arm's known result that the idealised channel is 39 % optimistic
at 500 m — the same class of error, now caught on both arms.

Implemented as `lora.zirak2021_link_pdr()` and `lora.max_range_for_verifiability()`, with the table
asserted in tests and the range sweep emitted by `make exp-lora-external`. Tracked as **E12**.

---

## F24 — a supplied PDF was the wrong paper, and the filename is why it nearly slipped (2026-07-30)

Mohamed supplied two sources. One (`pueyo2021_beyond_star_of_stars.pdf`) is correct and is now the
strongest confirmation the topology claim has. The other, saved as **`klimiashvili2020.pdf`** and
intended to be *"LoRa vs. WiFi Ad Hoc: A Performance Analysis and Comparison"*, is a **different
paper entirely**:

> Sikder & Haque, *"Optimization of Idealized Quantum Dot Intermediate Band Solar Cells Considering
> Spatial Variation of Generation Rates"*, IEEE Access, 2013, DOI 10.1109/ACCESS.2013.2265094.

**Checked across the whole document, not just page 1:** 8 pages, **0** occurrences of "LoRa",
"WiFi", "Wi-Fi" or "ad hoc"; **54** of "solar", 20 of "intermediate band". It is a solar-cell physics
article. The repository served the wrong file, or the wrong file was saved.

**Why this is worth a finding rather than a shrug.** The filename encoded a plausible
author-year (`klimiashvili2020`) matching what was requested. Had the sweep been done at volume —
or had the file been registered from its name and read later — a citation to a solar-cell paper
could have entered the bibliography under a networking claim. That is the same failure mode as F18
(trusting a label instead of the content), reached by a different route.

**Standing rule, now applied to every supplied PDF:** *open it and confirm the title, authors and
venue against the record before it is registered or cited* — cheap, and it has now caught something
twice.

**Consequence:** "LoRa vs. WiFi Ad Hoc" remains **wanted, not held** (`docs/literature/README.md`
§4c, item 1). It is still the highest-value outstanding source, because it is our two-arm structure
as somebody else's entire paper.

---

## F25 — the NS-3 variant runs: E9 answered, E12 answered differently than expected (2026-07-30)

Four sweeps, expectations written to `EXPECTATIONS.md` **before** launching (Law 6), DR5, 218 B,
36.378 s period, 3600 s, 3 seeds, N ∈ {2,3,5,8,10,15,20,30,50}.

### 0. The baseline reproduces byte-for-byte

`aloha/ideal/r=1000` re-run against the frozen `lora_capacity.csv`: **identical on every row**. All
the scenario edits since (the `gwRegion` flag, the `channelModel` flag, the payload guard) are
behaviour-preserving for the frozen configuration.

⚠️ **A trap found on the way, now fixed.** The scenario's default `payloadBytes` was **231 B**, above
the module's enforced RP002 Table 12 limit of **222 B** at DR5. The MAC silently rejects every
oversized packet, so a manual run with the defaults sent *nothing* and surfaced only as the generic
"no packets were sent" abort 3600 simulated seconds later. Default corrected to 218 B and an
**early, explicit guard** added that names the limit and the DR. This cost real debugging time and
would have cost more later.

### 1. E9 — the gateway preset: N_max = 8, and my prediction was wrong

**Predicted N_max ≥ 14**, from Haxhibeqiri et al. Eq. (10) (3 channels ≈ 3× nodes) plus the removal of the
single-demodulator bottleneck. **Measured: 8.**

| N | `aloha` (1 ch, 1 path) | `EU` (3 ch, 8 paths) | ratio |
|---|---|---|---|
| 8 | 0.8656 | **0.9958** | 1.15× |
| 10 | 0.7731 | 0.9370 | 1.21× |
| 20 | 0.5795 | 0.8322 | 1.44× |
| 50 | 0.2532 | **0.6781** | **2.68×** |
| 100 | — | 0.5308 | — |

**Why the prediction failed, and it is the interesting part.** The gateway preset *does* deliver
roughly the 3× the channel count implies — but only in **aggregate delivery at high load** (2.68× at
N=50, still rising). It buys almost nothing at the **V ≥ 0.95 threshold**, because that threshold
sits on a very steep part of the curve: EU passes at N=8 with 0.9958 and fails at N=10 with 0.9370.
A 3× reduction in offered load moves a near-vertical curve sideways by very little.

**This is the same duality the 802.11 arm shows between saturation (U<1) and the measured V≥0.95
boundary:** a capacity metric and a strict-reliability metric respond very differently to the same
change. Reporting only N_max would have hidden a 2.68× improvement; reporting only aggregate
delivery would have implied a threshold gain that does not exist.

⇒ **Infrastructure collection (a ground gateway) buys ~2.7× the aggregate delivery at high load but
only 5 → 8 nodes at V ≥ 0.95.** E9 answered.

### 2. E12 — shadowing changes *nothing* at our ranges, and that is the finding

`shadowing` at r = 1000 and r = 500 returned results **identical to `ideal` on every row**. The
falsifier stated in advance was: *"if shadowing changes nothing at N=2, the shadowing model is not
active and the run is invalid — do not report it as no-effect."* So it was tested rather than
believed:

| range | `ideal` | `shadowing` |
|---|---|---|
| 3500 m | 1.0000 | 1.0000 |
| **4000 m** | **1.0000** | **0.5152** |
| 5000 m | 0.0303 | 0.0152 |

**Shadowing is correctly wired.** It simply cannot bite at 500–1000 m, and the link budget says why:
with `LogDistance(n = 3.76, 7.7 dB @ 1 m)`, 14 dBm TX and the module's **−130 dBm** SF7 gateway
sensitivity, the margin is **28.8 dB at 500 m and 17.5 dB at 1000 m**. An ~8 dB shadowing σ cannot
erode that. Simulated failure onset is ≈4200 m — confirmed, ideal drops to 0.626 at 4000 m.

**⇒ The correct conclusion is not "shadowing was missing". It is that our propagation parameters
describe a far better link than a real drone-to-drone channel, and no option the scenario exposes
fixes that.** Hardware measures 9.6 % loss at 1000 m (F23) where our model, with or without
shadowing, has 17.5 dB of margin and loses nothing.

**E12 resolution:** the range qualifier stands and is now **empirically justified rather than merely
stated** — we asked whether the simulator could produce the measured link loss and established that
it cannot at these ranges. Composing the two terms remains the honest treatment: our simulation
supplies `P_no_collision(N)`, hardware supplies `P_link(range)`, and `exp-lora-external` multiplies
them. Recalibrating the path-loss exponent against Zirak's table would be the alternative, and is
recorded as future work rather than done here, because fitting a propagation model to nine points
from one field campaign would trade a stated limitation for a hidden one.

---

## F26 — intensive audit of the NS-3 simulations: two errors of mine, one broken number (2026-07-30)

Mohamed asked for the simulations to be revised, audited and attacked. Seven issues found across the
four scenarios. **One invalidates a headline number, two are errors in my own earlier write-ups.**

### ⚠️⚠️ A1 (CRITICAL) — `N_max = 5` is not supported: frozen phases + a 3-seed sample

Every device shares **one exact period** (`Simulator::Schedule(m_interval, …)`, no jitter, no drift)
and LoRaWAN ALOHA has **no backoff to re-randomise**. Relative phases are therefore **frozen for the
entire run**: a pair that collides on its first transmission collides on *every* transmission, and a
pair that misses never collides. Delivery is consequently **bimodal**, not noisy-around-a-mean.

Per-seed `delivered_frac`, 30 seeds, the exact frozen configuration:

| N | reported (3 seeds) | **30-seed mean** | median | σ | min | seeds failing V≥0.95 |
|---|---|---|---|---|---|---|
| 4 | 1.0000 | **0.8981** | 1.0000 | 0.200 | 0.2500 | **27 %** |
| 5 | **1.0000** | **0.8905** | 1.0000 | 0.211 | 0.2000 | **27 %** |

**Seeds 1–3 happened to land on 1.0000 for both. That is luck, and it is the whole basis of
`N_max = 5`.** On a 30-seed mean, *N = 4 also fails*. Three seeds cannot characterise a bimodal
distribution, and comparing its **mean** against a hard threshold is the wrong statistic regardless
of sample size.

**Is the bimodality physical or an artifact?** Partly both, and the arithmetic decides it:

| crystal tolerance | relative drift over 3600 s | enough to clear a 2×364 ms collision? |
|---|---|---|
| ±20 ppm (realistic SX127x) | 144 ms | **no** |
| ±100 ppm | 720 ms | marginal |
| ±500 ppm | 3600 ms | yes — and measured values stop being quantised |

So for a *naive exact-period sender*, frozen phases are **physically plausible within a one-hour
window**. But real LoRaWAN Class A devices are specified to randomise transmission timing precisely
to avoid this, and the module's `PeriodicSender` does not model that. An opt-in `--clockPpm` flag was
added (**default 0, so the frozen configuration is bit-for-bit unchanged** — verified: N=8 still
gives 0.8656).

**⚠️ This is a decision for Mohamed.** `N_max = 5` should be either (a) re-derived from ≥30 seeds and
reported as a distribution rather than a mean, or (b) re-run with a sender that randomises timing as
the standard requires — probably both. It is the same artifact class the 802.11 arm already guards
against, with this comment in `authbc-delay.cc`: *"De-synchronise the sources: identical start times
would make every node's periodic transmission collide deterministically, which is an artifact, not
DCF behaviour."* **We fixed it on one arm and never applied it to the other.**

### ⚠️ A2 (MAJOR, my error) — there is no capture in our LoRa runs, and I claimed there was

The scenario selects `LoraInterferenceHelper::ALOHA`, whose matrix is `+inf` on the same-SF diagonal
and `−inf` off it: **any co-SF overlap is unconditionally fatal, and different SFs never interfere.**
Since we force a single SF, **every overlap destroys both packets — there is no capture whatsoever.**
Goursaud's diagonal is 6 dB, which *is* capture.

**I repeatedly attributed our low-N behaviour to capture** — in F19, F20, F25, the literature register
and the paper ("capture working", "our capture model saves frames"). **All of it is wrong.** Measured
cost of the choice:

| N | ALOHA matrix (used) | Goursaud (capture) | gain |
|---|---|---|---|
| 8 | 0.8656 | 0.8984 | +3.3 pts |
| 50 | 0.2532 | **0.3453** | **1.36×** |

The real reason we beat the Poisson curve `e^(−2G)` at low N is that **traffic is periodic, not
Poisson**: for periodic sources the escape probability is `(1−2τ/T)^(N−1)` = 0.868 at N=8, against
0.8656 measured — a near-exact match, and nothing to do with capture. Capture is a *further* 3–9
points we are giving away, so this makes our result more conservative than stated, for a reason we
now understand rather than guess at.

### A3 (MAJOR) — nothing moves, in a *Flying* ad-hoc network study

All four scenarios use `ConstantPositionMobilityModel`. No Doppler, no link churn, no distance
variation over time. Defensible for the 802.11 saturation analysis (MAC contention in one collision
domain is mobility-independent to first order, provided nodes stay in range) but a real gap for the
LoRa arm, where F23 established that range dominates.

### A4 (MODERATE, latent) — `n_max` takes the *last* passing N, not the first failure

`run_lora_capacity.py` does `if ok: n_max = n` inside the sweep with **no break**. On a monotone
curve this is harmless; under the noise A1 documents it would silently report a higher capacity than
the data supports. It has not bitten yet only because the reported means happened to be monotone.

### A5 (MODERATE) — no variance is reported anywhere

None of the NS-3 drivers emit a standard deviation, confidence interval, or min/max — only means
over 3 seeds. A1 is the direct consequence: a σ of 0.21 was invisible in the output.

### A6 (MINOR, latent) — `sent` counts PHY transmissions, so MAC drops are invisible

`sent` hooks `StartSending` on the device PHY, so a packet dropped by the MAC (e.g. duty-cycle
refusal) never enters the denominator and `delivered_frac` would flatter the result. **Verified not
biting today**: `sent_mean` is identical between the `aloha` and `EU` presets at every N and matches
`n × 3600/36.378` analytically, so no drops occur at the current app period. It would mislead
silently if `appPeriod` were reduced below the duty limit.

### A7 (MINOR) — no warm-up exclusion

No scenario discards a startup transient. Negligible at present durations (queues fill in
milliseconds against 30–3600 s runs) and the 802.11 counting window is correctly matched to its
denominator, so this is noted rather than actioned.

---

### What the audit confirmed as *correct*

Worth recording, because these were checked rather than assumed:

* **Seeding**: `SetSeed(1)` + `SetRun(seed)` in all four, and in every case **before** any object
  creation — the standard ns-3 replication idiom, correctly applied.
* **802.11 counting window**: sinks stop *with* sources and the denominator is exactly the source
  window (the F8 tail-drain fix); the head is clean too.
* **802.11 de-synchronisation**: jitter present and explicitly justified in a comment.
* **Broadcast scaling**: `rxScale = N−1` correctly converts summed sink bytes to channel goodput.
* **Baseline reproducibility**: the frozen `lora_capacity.csv` reproduces **byte-for-byte** after all
  scenario edits.
* **EU preset not inflated**: hypothesised that duty-cycle drops might flatter it; tested and
  rejected — `sent` is identical across presets.

---

## F27 — second audit pass: methods and scientific honesty, both arms (2026-07-30)

F26 attacked the simulations as engineering. This pass attacks the *methods* — whether what we claim
matches what we computed, and whether the two arms mean the same things by the same words.

### 1. The published validation bands reproduce exactly — but nothing was enforcing them

Recomputed from the frozen `ns3_matrix.csv`, using the convention docs/02 uses,
**(simulation − model) / model**:

| mode | N=5 | N=10 | N=20 | N=35 | N=50 | band |
|---|---|---|---|---|---|---|
| unicast (Bianchi) | +0.46 | **+1.28** | +0.94 | +0.42 | **−0.49** | **+1.28 / −0.49 %** |
| broadcast (Ma & Chen) | +0.25 | +0.06 | +0.20 | **−1.44** | −1.12 | **+0.25 / −1.44 %** |

The unicast band is **exactly** the +1.28/−0.49 % the abstract claims. ✅

⚠️ **The denominator matters and was never stated.** With `(sim − model)/sim` the same data gives
−1.26/+0.49 %. Same magnitudes, opposite signs. A reader cannot check our arithmetic without knowing
which we used, so the convention is now asserted in a test.

⚠️ **The abstract's "confirmed to within 2.49 %" is the *success-probability* deviation, not
goodput.** Goodput agrees to **1.44 %**. Quoting the worse of two metrics is the conservative
direction, but they are different quantities and the sentence does not say which. Both are now
pinned separately.

**The actual gap: no test asserted any of this.** The frozen gate re-derives the CSVs and the unit
tests exercise the models in isolation, but nothing compared the two. A model change could have left
a stale validation claim in the abstract with every gate green. `tests/test_validation_bands.py`
(16 tests) now closes that, including a test that the naive Bianchi-reduced-to-broadcast is badly
optimistic — the F9 result, previously asserted nowhere.

### 2. ⚠️ "V ≥ 0.95" means three different things, and the paper uses one symbol for all three

| where | what it is | epistemic status |
|---|---|---|
| optimizer constraint (802.11) | `V = 1 − p_loss`, with **p = 0.05 assumed** | **an input**, not a result |
| capacity boundary (802.11) | V measured in NS-3 as channel load rises; crosses 0.95 at U ≈ 2.80 | measured |
| LoRa capacity | `delivered_frac` measured at the gateway | measured |

**The consequence is uncomfortable and should be stated.** For placements A, B and C the optimizer's
`verifiability()` returns `1 − p` — **independent of encoding, batch size and scheme**. With p fixed
at 0.05 it returns exactly 0.95. So the "keep V ≥ 0.95" half of the pre-registered criterion is
satisfied *by construction, with zero margin*, for every configuration we actually adopt. It can only
fail for placement D, where V = (1−p)^n.

That does not make the byte result wrong — the ≥40 % byte cut is the falsifiable half and it was met.
But **the criterion is weaker than it reads**, and a reader entitled to think both halves were at risk
was not told otherwise. Stated plainly rather than left to be discovered.

### 3. ⚠️ Two `Placement` enums, and identity comparisons that fail silently between them

`models/energy.py` defines `Placement(StrEnum)`; `placement/wire.py` defines `Placement(IntEnum)`
whose integer values are part of the frozen frame format. **They share member names.** Seven
`is Placement.X` comparisons across `optimizer.py` and `energy.py` therefore evaluate `False` when a
caller imports the wrong one — with **no error**.

Concretely: `verifiability(wire.Placement.D, 4, 0.05)` returned **0.95** instead of **0.8145** —
overstating block-level loss robustness by 17 %.

**Live or latent?** Latent. `bench/experiments.py` imports the correct one, no `src/` file imports
both, and `mypy` covers `src/`. **But it is not hypothetical: it caught me during this session**, in
ad-hoc analysis code, which is exactly where it would catch anyone — such scripts are not
type-checked and the failure is silent. `verifiability()` now raises `TypeError` naming both modules.
The remaining six comparisons are unguarded and tracked.

### 4. Confirmed correct on this pass

* **Ma & Chen implementation is faithful.** τs = 2/W₀ (eq. 5), p_bs (eq. 7), p_ss = nτs(1−τs)^(n−1)
  (eq. 8 — the journal version, and the docstring records that the 2007 letter's eq. (6) misprints
  it as a collision probability). CFP truncation at 12 stages is justified: τ_f falls by W₀ per
  stage, so stage 6 is below 1e-9 of the first.
* **No correction, calibration or fudge factors anywhere** in `src/authbc/models/` — grepped for.
* **Throughput units are consistent**: the model returns *payload* bits/s and `channel_utilisation`
  divides by `8 × frame_bytes` of the same payload.
* **`channel_utilisation` uses a saturation model for a non-saturated load** — a deliberate and
  documented conservatism, since S_sat(n) assumes all n backlogged. Its direction was independently
  validated by D3 (98.8 % delivery still at U = 1), so it is conservative by a *measured* ≈2.8×,
  not an assumed factor.
* ⚠️ Minor: `channel_utilisation` returns exactly `0.0` for `n_local == 1`. A lone sender does not
  contend, but it does occupy airtime, so the true utilisation is small-but-positive. Harmless (N=1
  is not an operating point) and noted rather than changed.

---

## F28 — E13 fixed: `N_max` corrects from 5 to 3, and the simulation now matches theory (2026-07-30)

The fix for the frozen-phase artifact (F26/A1). **A headline number changes.**

### What was done

1. **`JitteredSender`**, a small application in our own scenario file — the module's `PeriodicSender`
   could not be subclassed (`SendPacket()` non-virtual, interval and event handle private).
   ⚠️ **The jitter is one-sided by construction**, `[T, T+J]`, never earlier. A symmetric ±J would
   let half the transmissions arrive sooner than the duty-cycle interval and silently violate the
   1 % EU868 limit that the whole LoRa arm's Λ and batch argument rest on.
2. **Seeds raised from 3 to 30** as the driver default, with min/max/σ/failing-count now emitted.
3. Default `--tx-jitter` = 1.0 s ≈ 2.7 % of the duty interval.

### The result

| N | old (3 seeds, exact period) | **new (30 seeds, jittered)** | analytic `(1−2τ/T)^(N−1)` |
|---|---|---|---|
| 2 | 1.0000 | 0.9717 | 0.9800 |
| 3 | 1.0000 | **0.9598** ✅ | 0.9604 |
| 5 | 1.0000 | **0.9167** ❌ | 0.9224 |
| 10 | 0.7731 | 0.8292 | 0.8337 |
| 50 | 0.2532 | 0.3755 | 0.3716 |

> ### ⚠️ `N_max` = **3**, not 5.
> The old 5 came entirely from seeds 1–3 landing on 1.0000 by luck against a bimodal distribution.
> A 30-seed control **without** jitter gives 3 as well, so the correction is the sampling, not the
> jitter; the jitter fixes the *shape* (the catastrophic tail at N=5 lifts from 0.20 to 0.70).

### The strongest evidence that the fix is right

Mean absolute deviation from the closed-form periodic-ALOHA escape probability:

* old data: **0.0688** (6.9 points)
* corrected data: **0.0059** (0.6 points) — a **12× improvement**

The frozen-phase artifact was exactly what pushed the simulation away from the analytical model it
should track. Correcting it brings the two into agreement across the whole sweep, and the corrected
`N_max = 3` is precisely what theory predicts: `0.98² = 0.960 ≥ 0.95`, `0.98³ = 0.941 < 0.95`.

### Three independent lines now agree

| method | N_max |
|---|---|
| our corrected NS-3 simulation | **3** |
| closed-form periodic ALOHA | **3** |
| Haxhibeqiri et al. 2017, measurement-fitted | **4** |

Stronger corroboration than the retracted F18 ever claimed, and obtained by fixing our own defect
rather than by reinterpreting someone else's figure.

### A second benefit that was not the goal

The frozen configuration sat at **exactly 1.0000 %** duty cycle. EU868 requires **< 1 %**, strictly.
One-sided jitter raises the mean interval to 36.878 s and the duty to **0.9864 %** — the corrected
configuration is strictly compliant where the old one sat on the boundary.

### Artifacts

`results/raw/lora_capacity.csv` regenerated (30 seeds, jittered) and now carries min/max/σ per row.
The superseded 3-seed file is kept as `lora_capacity_3seed_SUPERSEDED.csv`; `lora_capacity_30seed.csv`
is the no-jitter control. **Historical findings F19–F26 still quote 5 in their narratives and are
left untouched — they are the record of how the error was found.**

---

## F29 — the channel model was validated at 1400 B but applied at 72–288 B. Now measured. (2026-07-30)

**The gap.** Every published agreement band came from `ns3_matrix.csv`, which contains **frameSize
1400 only** — as do `ns3_dcf_residual` and `ns3_sensitivity`. But `N_max`, the feasibility region and
the whole co-design result are computed at **72–288 B**, where per-frame overhead (preamble, DIFS,
backoff) dominates instead of payload: the model puts broadcast at 1.50 Mb/s at 72 B against
3.13 Mb/s at 1400 B. Validating in one regime and applying in another is a real methodological hole,
and it was not stated anywhere.

**Now measured**, 3 seeds × N ∈ {5,10,20,35,50}, both modes, at both ends of the operating range:

| frame | unicast (Bianchi) | broadcast (Ma & Chen) |
|---|---|---|
| **72 B** | **−2.37 .. −1.51 %** | **−0.21 .. +0.35 %** |
| **288 B** | −1.19 .. +0.06 % | −1.25 .. +0.36 % |
| 1400 B (published) | +1.28 .. −0.49 % | +0.25 .. −1.44 % |

**The load-bearing answer is favourable.** `N_max` depends on the *broadcast* model through
`channel_utilisation`, and broadcast agrees to **±0.36 %** across 72–288 B — **tighter than the
±1.44 % measured at 1400 B**. The model does not degrade in the regime we actually use; it improves.

⚠️ **One real finding: unicast carries a systematic negative bias at small frames** — every N at
72 B over-predicts by 1.5–2.4 %, which is outside the published +1.28/−0.49 band and is a *bias*,
not scatter. Plausibly the anomalous-slot effect (Tinnirello et al.), whose relative weight grows as
the frame shrinks. It does not touch the headline, because the co-design result runs on broadcast,
but the unicast band should be quoted **as measured at 1400 B** rather than as general.

**Artifacts:** `ns3_matrix_72B.csv`, `ns3_matrix_288B.csv`. `run_matrix.py` gained `--out` so
small-frame sweeps are additive rather than overwriting the frozen 1400 B matrix.

---

## F30 — E22/E23/E24 re-run at 30 seeds: one band was noise, one headline number moves (2026-07-30)

Mohamed asked whether the simulation stage was clean. It was not: the LoRa arm had been sampled
hard (F26/F28) and **the 802.11 arm never had.** Re-run at 30 seeds.

### E22 — the published bands, re-measured

| frame | mode | 10-seed (published) | **30 seeds** | worst SE |
|---|---|---|---|---|
| 1400 B | unicast | +1.28 / −0.49 % | **+1.29 / −0.40 %** | ±0.13 % |
| 1400 B | broadcast | +0.25 / **−1.44 %** | **+0.24 / −0.51 %** | ±0.39 % |

**The unicast band is confirmed.** ✅ The broadcast band's −1.44 % endpoint was **sampling noise**:
at 30 seeds it tightens to **−0.51 %**. So the broadcast model agrees *better* than we published,
and the abstract's "within 2.49 %" was doubly conservative — it quoted the success-probability
figure (F27) *and* a noise-inflated goodput endpoint.

### E24 — small frames, confirmed at 30 seeds

| frame | unicast | broadcast |
|---|---|---|
| 72 B | −1.40 / −2.60 % | **+0.21 / −0.03 %** |
| 288 B | +0.33 / −1.07 % | **+0.09 / −0.12 %** |

**Broadcast — the model `N_max` depends on — holds to ±0.21 % across the whole operating range**,
tighter than at 1400 B. The F29 conclusion survives a 10× larger sample. ⚠️ Unicast's systematic
negative bias at 72 B is **confirmed, not noise**: −1.40/−2.60 % with SE ±0.06 %.

### ⚠️ E23 — the delay crossing moves, and it feeds a headline number

The measured `V = 0.95` crossing was read off **5 seeds**: `U ≈ 2.797`. At 30 seeds it is
**`U = 2.435`** — a 13 % shift, and the same under-sampling class as E13.

| operating point | published (U=2.797) | **corrected (U=2.435)** | ratio then → now |
|---|---|---|---|
| compliant 50 Hz/100 ms | 35 → **116** | 31 → **100** | 3.29× → **3.23×** |
| relaxed 20 Hz/250 ms | 103 → **233** | 88 → **213** | 2.26× → **2.42×** |

**The absolute capacity figures fall by 10–14 %; the co-design ratio is essentially unchanged.**
That is the reassuring part: the *claim* is the ratio, and it is robust to the correction, while the
absolute numbers — which we already report at two thresholds precisely because they are
threshold-sensitive — need restating as **213** and **100**.

**Pattern worth naming.** Three separate headline numbers (`N_max`, the delay crossing, a validation
band endpoint) were each distorted by small-sample means. None was a modelling error; all were
sampling. The fix in every case was more seeds and reporting spread, and the drivers now default to
30 seeds and emit min/max/σ.

---

## F31 — the 30-seed data promoted to frozen; hardware stage accepted as designed (2026-07-30)

Closing out the three items F30 left open.

### 1. The 30-seed matrices are now the frozen artifacts

`ns3_matrix.csv` (300 rows) and `ns3_delay.csv` replaced their 5/10-seed predecessors, which are
kept as `*_SUPERSEDED_lowseed.csv`. The small-frame sweeps `ns3_matrix_72B/288B.csv` are likewise
30-seed.

**Reasoning for promoting rather than footnoting:** the frozen gate exists to catch *drift*, not to
preserve a worse measurement. Keeping a 10-seed matrix as canonical while citing 30-seed numbers in
the text would have left two values for one quantity — exactly the drift the gate is for.

Bands re-baselined everywhere — paper, `docs/02`, and the 19 tests in `test_validation_bands.py`:

| | was (low seed) | **now (30 seeds)** |
|---|---|---|
| unicast | +1.28 / −0.49 % | **+1.29 / −0.40 %** |
| broadcast goodput | +0.25 / −1.44 % | **+0.24 / −0.51 %** |
| V=0.95 crossing | U ≈ 2.797 | **U = 2.435** |
| capacity at V≥0.95 (compliant) | 35 → 116 | **31 → 100** |
| capacity at V≥0.95 (relaxed) | 103 → 233 | **88 → 213** |

### 2. The unicast small-frame bias is now stated, not absorbed

The abstract now says the band is quoted **at the 1400 B frame it was measured on**, that broadcast
tightens to ±0.21 % at 72 B, and that unicast carries a systematic −1.4 to −2.6 % bias there.

Reporting it costs nothing — the co-design result runs on the *broadcast* model — and absorbing it
would have been the kind of quiet correction Law 7 forbids. Its likely cause (the anomalous-slot
effect, whose relative weight grows as the frame shrinks) is a hypothesis we have **not** tested, and
it is labelled as such rather than asserted.

### 3. Hardware stage accepted as designed

No further work. The audit's conclusion stands: the rig measures what `RIG.md` designed it to
measure, and the TX/RX radio figure was obtained correctly with the single documented sync wire.
Two real defects were found and fixed (Pi-B's venv lacked `gpiod`; the capture recorded no
per-sample host time), and a class of silent mis-reduction now **refuses** rather than returning
numbers biased −3 to −20 %.

⚠️ **Recorded so it is not re-litigated:** Pi-B CPU energy is *not* a model input — `experiments/e5`
takes a single `p_cpu_w` from the DUT — so measuring it would be a **new deliverable**, not the
closing of a gap. It would need a second sketch pin, a CSV schema change, capture and reducer
changes, plus the wire and its 10 kΩ pulldown. Not worth it unless a cross-platform energy
comparison becomes a goal.

### The pattern this whole audit sequence exposed

Three headline numbers — LoRa `N_max`, the delay crossing, and a validation-band endpoint — were
each distorted by **small-sample means against thresholds**. None was a modelling error; every one
was sampling. The models were right the whole time. The fix in each case was more seeds and
reporting spread, and the drivers now default to 30 seeds and emit min/max/σ so the next such error
is visible in the artifact itself rather than discoverable only by re-running.

---

## F32 — Direction C step 1: the standard LoRaWAN ns-3 traffic model distorts results (2026-07-30)

**Question.** The ns-3 LoRaWAN literature generates traffic with *equal period, random initial
phase*. Because the period is exact and ALOHA has no backoff, relative phases are then frozen for
the whole run (F26/A1). Does that measurably distort published-style results, or is it only a
small-N curiosity we happened to trip over?

**Pre-registered** in `scratchpad/C1_EXPECTATIONS.md` with three explicit falsifiers, before running.

**Design.** N ∈ {5, 20, 100} × jitter ∈ {0, 1.0 s} × **30 seeds** = 180 runs. Statistics chosen for
the *shape* of the data, not by habit: the frozen distribution is **bimodal**, so variance is tested
with **Levene** (robust to non-normality — an F-test would be invalid) and location with
**Mann-Whitney U** (non-parametric).

| N | CV frozen | CV jittered | ratio | Levene *p* | MWU *p* | mean shift |
|---|---|---|---|---|---|---|
| 5 | 23.7 % | 8.2 % | 2.91× | **0.19 — not significant** | 2.8e−3 | +2.9 % |
| 20 | 19.9 % | 7.0 % | **2.82×** | **2.6e−6** | 1.8e−2 | **+10.6 %** |
| 100 | 26.7 % | 3.4 % | **7.88×** | **2.7e−8** | 4.5e−4 | **+18.9 %** |

### Result

**Confirmed for N ≥ 20.** The frozen-phase model inflates seed-to-seed variance by **2.8–7.9×** and
biases mean delivery **low by 10.6–18.9 %**. All three pre-registered falsifiers failed to fire.

⚠️ **Not established at N = 5** (Levene *p* = 0.19). Reported as such. The reason is mechanical: at
N=5 the frozen distribution piles at the ceiling (22/30 runs deliver exactly 1.000), so Levene's
deviations-from-median lose power. The *means* still differ (MWU *p* = 0.003).

### ⚠️ My prior hypothesis was wrong, in the informative direction

Before the pilot I predicted the artifact would **wash out** at the large N the scalability
literature studies. It does the opposite: variance inflation grows from 2.8× at N=20 to **7.9×** at
N=100, and the mean bias grows from 10.6 % to **18.9 %**.

**Mechanism.** With frozen phases the *set* of colliding pairs is fixed at t=0, so a run cannot
self-average — only seeds can. With randomised timing, collisions redistribute continuously *within*
each run, so every run self-averages and seed-to-seed spread collapses. More nodes means more pairs
locked into their initial relationship, not fewer.

### Why this is not just our problem

The configuration is used, verbatim, by the field's most-cited ns-3 LoRaWAN work:

* *Scalability Analysis of Large-Scale LoRaWAN Networks in ns-3* (349 citations): "the transmission
  time of the first upstream packet is picked from a random variable uniformly distributed between
  zero and the upstream period. Subsequent upstream packets are **periodically generated**."
* *A Thorough Study of LoRaWAN Performance Under Different Parameter Settings* (122 citations):
  devices "generate packets periodically, **with equal period but random phases**."

372 works cite the module paper; 56 have capacity/scalability/collision titles.

⚠️ **This mean-bias claim was NARROWED by F33** — it holds only for a receiver-bottlenecked
configuration (1 channel, 1 demodulator). Under an RP002-provisioned gateway the mean is
unaffected. **The variance inflation is the part that generalises.**

### What is still NOT established

1. **Seed counts across the corpus.** I verified the *traffic model* in three papers by direct
   quotation; I have **not** surveyed how many of the 56 report ≤5 seeds. Without that, "papers
   inherit both effects" is an inference, not a measurement.
2. **One configuration.** DR5, 218 B, 1 % duty, single channel/demodulator, ideal channel. The
   `EU` preset (3 channels, 8 demodulation paths) is untested and could change the picture.
3. **1 s of jitter is a choice**, not a derived value. What is defensible is that LoRaWAN Class A
   *requires* transmission randomisation and the module's sender omits it — an argument, not a
   measurement of the correct amount.

**Artifacts:** `results/raw/lora_phase_artifact_30seed.csv` (180 runs, provenance header),
`analysis/analyse_phase_artifact.py`.

---

## F33 — Direction C steps 2 and 3: half the finding generalises, half does not (2026-07-30)

### Step 3 — EU preset replication ⚠️ splits the F32 claim

F32 reported two effects from the frozen-phase traffic model: **inflated variance** and a **mean
biased low**. Replicating under the RP002-style `EU` preset (3 channels, 8 demodulation paths),
30 seeds:

| preset | N | CV ratio | Levene *p* | mean shift | MWU *p* |
|---|---|---|---|---|---|
| ALOHA (1 ch, 1 demod) | 20 | 2.82× | 2.6e−6 | +10.6 % | 1.8e−2 |
| ALOHA | 100 | 7.88× | 2.7e−8 | +18.9 % | 4.5e−4 |
| **EU (3 ch, 8 demod)** | 20 | **2.33×** | **2.8e−4** | +0.27 % | **0.52 — NS** |
| **EU** | 100 | **2.08×** | **8.0e−4** | +0.87 % | **0.36 — NS** |

**✅ The variance inflation generalises.** 2.1–2.3× under EU, significant at *p* < 1e−3. The
pre-registered killer ("CV ratio ≈ 1 under EU, or Levene *p* > 0.05") did **not** fire.

**❌ The mean bias does NOT generalise.** Under a realistically-provisioned gateway it is +0.3 to
+0.9 % and statistically indistinguishable from zero. **F32's claim that "the standard model
underestimates delivery by 10–19 %" is therefore only true for a receiver-bottlenecked
configuration, and must not be stated generally.**

**Mechanism for the split.** Phase locking fixes *which* pairs overlap. Whether an overlap is
*fatal* depends on the receiver: with one demodulator on one channel every overlap is lost, so
locked-in collisions shift the mean; with 8 demodulators across 3 channels most overlaps survive, so
the locking still concentrates outcomes run-to-run (variance) without moving the average.

### Step 2 — what the corpus reports

Five distinct ns-3 LoRaWAN papers were obtained in full text and searched for replication and
dispersion reporting:

| searched for | result |
|---|---|
| "seed" | **not present in any** |
| independent runs / Monte Carlo / repetitions | **not present** (one hit was *packet* repetition, unrelated) |
| confidence interval / error bar / SD **of results** | **not present** in the simulation papers |
| "averaged over N runs" | **not present** |

⚠️ **This is a statement about *reporting*, not about what the authors did.** They may have run many
replications and not said so. Absence of the word "seed" is not evidence of a single seed. The
defensible claim is that **replication counts and dispersion are not reported**, which is a
reproducibility gap independent of whether the underlying runs were adequate.

⚠️ **Sample is small and non-random**: 5 papers, selected by open-access availability from 56
capacity-titled citers. MDPI's bot protection blocked most downloads. This is indicative, not a
survey. A real survey needs the full 56 and should count reported replications explicitly.

### Net position on Direction C

**What survives, with evidence:** the standard traffic model (equal period, exact interval) locks
relative phases for the whole run and **inflates seed-to-seed variance by ~2–8×** across both gateway
provisionings, in a literature that does not report replication counts or dispersion.

**What does not survive:** any general claim about biased means.

**Still required before this is publishable:** the full 56-paper survey with explicit replication
counts; and a defensible derivation of how much randomisation is right, rather than our chosen 1 s.

**Artifacts:** `results/raw/lora_phase_artifact_30seed.csv` (ALOHA, 180 runs),
`results/raw/lora_phase_artifact_eu_30seed.csv` (EU, 120 runs).

---

## F34 — certificate bytes charged, and the CLAS baseline run (2026-07-30)

### 1. The fairness fix, made before looking at the comparison

`bytes_per_record` charged **certificate bytes to nobody**. That silently assumed out-of-band
credential distribution — free on the wire — for *every* scheme, which flatters PKI and penalises
**certificateless** ones whose entire advertised advantage is carrying no certificate.

Added `cert_bytes` / `cert_period` (defaults 0/1, so every frozen artifact is bit-identical). The
period reflects practice: broadcast systems send a credential periodically and let receivers cache,
so the on-air cost is `cert_bytes / cert_period` per frame.

**This was implemented before the CLAS numbers were obtained**, deliberately — doing it afterwards
would have invited fitting the correction to the answer.

### 2. ⚠️ The finding: CLAS "aggregate signatures" do not reduce on-air bytes

From the PLOS One scheme's own Table 2 (DOI 10.1371/journal.pone.0317047), communication overhead
for *n* messages, using their stated parameters (G₁ = 128 B, G₂ = 40 B, |Z*q| = hash = 20 B,
traffic message = 67 B):

| scheme | total | security overhead per message |
|---|---|---|
| Wang et al. | 859*n* B | 792 B |
| Liang et al. | 735*n* B | 668 B |
| Xu et al. | 596*n* B | 529 B |
| Cahyadi et al. | 583*n* B | 516 B |
| PLOS 2025 (theirs) | 583*n* B | **516 B** |

**Every entry is linear in *n*.** The aggregate compresses **verification cost**, not bytes: each
message still carries its own tuple `(M, PID, vpk, t, σ)` on the wire.

### 3. The comparison

| configuration | B/record | overhead |
|---|---|---|
| AUTHBC B, b=4, no cert charged | 72.0 | 27.0 |
| AUTHBC B, b=4, **117 B cert every 10 frames** | 74.9 | 29.9 |
| AUTHBC B, b=4, **117 B cert every frame** (worst case) | 101.2 | 56.2 |
| best CLAS above | 583 | 516 |

**Even charging ourselves a certificate on every single frame — the most pessimistic assumption
available — we are 5.8× cheaper on the wire.**

### 4. What this does and does NOT establish

**It does not establish that we beat CLAS.** Three reasons, all of which must be stated:

1. **They buy something we do not.** The per-message `PID` and `vpk` provide *conditional privacy*
   — pseudonymous identity with authority traceability. AUTHBC provides no anonymity. A large part
   of their 516 B is paying for a property we do not offer, and a ledger arguably wants the
   opposite (attributable records).
2. **Different primitives.** Their G₁ element is 128 B; our Ed25519 signature is 64 B. Some of the
   gap is curve and encoding choice, not design.
3. **Different axis, which is the point.** Their aggregation reduces the verifier's work; our
   batching reduces airtime. **This measurement confirms the positioning the paper already claimed**
   for Zhang et al. — receiver-side versus sender-side — and now with a number rather than an
   argument.

**The honest headline:** *aggregate-signature schemes for vehicular broadcast do not reduce on-air
bytes; they reduce verification cost. On a byte-constrained link the axis that matters is placement
and batching, which is what this work optimises.* That is a stronger and more defensible statement
than "we are 5.8× better."

### 5. ⚠️ Certificate parameters now SOURCED (gap closed)

The earlier 117 B placeholder is replaced with a figure from a top-tier primary source:

> **"The size of the ECDSA certificate C_S is 162 bytes."** — Twardokus, Bindel, Rahbari & McCarthy,
> *Practical Post-Quantum Authentication for V2V Communications*, NDSS 2024.

The **transmission policy** is sourced from the same paper: "in an arbitrary five-second window, a
vehicle complying with these standards would transmit 10 full-certificate SPDUs" — against 10 Hz
BSMs that is a full certificate **every 5th message**, so `cert_period = 5` is standards-grounded
rather than chosen. They also report those transmissions are **"up to 93 % redundant"**, which is
independent confirmation that amortising the certificate is what real systems do.

| policy | B/record | vs best CLAS (583) |
|---|---|---|
| no certificate charged (previous model) | 72.0 | 8.1× |
| **162 B every 5th frame (standards policy)** | **80.1** | **7.3×** |
| 162 B every frame (worst case) | 112.5 | 5.2× |

**The conclusion is invariant across the whole range**, which is the point: it does not depend on
the certificate policy we assume.

---

## F35 — hardware 802.11 broadcast measured; the airtime model confirmed, one run discarded (2026-08-05)

**The gap this closes.** Every 802.11 number in the paper was simulation (D2's LoRa counterpart was
closed the same way and flagged as such). The two-Pi rig now supplies a hardware anchor for two
quantities: broadcast **link loss** and broadcast **airtime**.

### The result

Two nodes, ad-hoc IBSS on 5 GHz ch 36 (802.11a), one transmitter, 1400 B frames, 8 repeats of 22 s
at 100 fps. Full record in `results/hw/channel/RESULTS.md`; artifact `adhoc_sweep_5ghz.csv`.

| quantity | predicted **before** the run | measured |
|---|---|---|
| airtime per 1400 B broadcast frame | 1.99 ms | **1.995 ms** (0.36 %) |
| broadcast capacity | ≈503 fps | **501.19 fps** (0.36 %) |
| delivery at 100 fps (≈21 % utilisation) | ≥99 % | **99.9773 %** pooled (17 596/17 600) |
| duplicates | 0 | **0** |
| per-window dispersion | — | σ = **0.024 pp**, min 99.954 %, max 100.000 % |

Measured link loss **p = 2.273 × 10⁻⁴**.

**The airtime agreement is the load-bearing part.** DIFS 34 µs + preamble 20 µs + mean backoff
67.5 µs + 1400 B at 6 Mb/s predicts 1.99 ms; hardware says 1.995 ms. That is an independent check on
the 802.11a timing constants underneath every Bianchi and Ma & Chen figure in the paper.

**Loss is on air, not in the stack — measured, not assumed.** In each window that lost a frame the
receiver's NIC counter equals the application count (window 01: 2200 transmitted, `rx_frames_nic`
2199, `received_unique` 2199). The interface counters were added specifically to make that
separable, after the 2.4 GHz run showed why.

### ⚠️ What it does NOT show

* **It cannot validate Ma & Chen.** One transmitter means zero contention; that model describes N
  contending stations. The contention result stays simulation-only.
* **It does not license lowering `p`.** Two nodes at 1–2 m, line of sight, stationary, on a clear
  channel is the best case by construction. It bounds the optimistic end of the B4 grid: B4 argued
  `p = 0.05` is 20–100× more pessimistic than TS 22.125's 99.9 %; measured, it is conservative by
  **≈220×** here. B4's *reasoning* is corroborated; its *value* is untouched.

### ⚠️ The discarded run, and why it is kept

The first sweep ran on 2.4 GHz and produced **97.45 % delivery, σ = 0.196 pp over 8 windows** — tidy,
plausible, and **wrong**. Every offered rate from 100 to 1600 fps produced the same ~85 fps /
0.96 Mb/s on air, which is 1400 B at the 802.11b **1 Mb/s basic rate**. Broadcast uses the lowest
basic rate, so the "100 fps operating point" was ≈118 % of capacity: the number measured
**over-subscription**, not channel loss. It is retained as `adhoc_sweep_2g4.csv`, labelled.

Two things caught it, both in place *before* the run rather than constructed afterwards: the
pre-stated prediction, which named the 1 Mb/s basic rate explicitly as the risk if `mcast_rate`
could not be pinned (it could not — brcmfmac returns -95), and the offered-load sweep. **A single
100 fps run would have produced a publishable wrong number** — the exact pattern the status board
warns about, arriving this time through a PHY-rate assumption rather than a small sample.

Moving to 5 GHz is not a workaround: 802.11a has no sub-6 Mb/s rate, so its basic rate is 6 Mb/s,
which is what the NS-3 model already assumes.

### Two earlier statements corrected

* **`key-mgmt none` was blamed as the fix; it was the cause.** In NetworkManager it means *static
  WEP*, not "open" — attempt 2 died on *"Secrets were required"*. `hw/channel/README.md` said it was
  REQUIRED. Corrected.
* **`peers: 0` was read as "the link never formed".** The 2.4 GHz run reported `peers: 0` with an
  empty station dump while delivering 4988/5000 frames. FullMAC drivers do not expose IBSS peers via
  nl80211; the inference was unsound.

---

## F36 — mobility is a NO-OP under our default collision matrix, by construction (2026-08-05)

**The mobile LoRa scenario is built and validated, and the first thing it found is a trap in the
experiment design rather than a result about UAVs.**

`ns3/authbc-lora-capacity-mobile.cc` is a **separate new file** per Mohamed's direction; the static
scenario is untouched. Its control arm is exact: at `--speed=0` it reproduces
`authbc-lora-capacity.cc` **bit-identically** (seed 7, N=20: sent 323, received 249,
delivered_frac 0.770898 in both). Any difference is therefore mobility, not a porting error.

### The finding

| collision matrix | speed 5 m/s | speed 20 m/s | mean displacement (5 / 20) |
|---|---|---|---|
| `aloha` (no capture — **our default**) | 0.720859 | **0.720859** (identical) | 878 m / 1090 m |
| `goursaud` (6 dB capture) | 0.785276 | **0.791411** (differs) | 878 m / 1090 m |

The nodes demonstrably fly — mean displacement differs with speed, and the scenario now measures and
reports it precisely so this could be checked. Yet under `aloha`, delivery does not move **at all**.

**The mechanism is structural, not statistical.** The ALOHA matrix puts **+inf on the same-SF
diagonal**: any co-SF overlap is fatal *regardless of received power*. Power is the only channel
through which position can influence the outcome, so with capture disabled, delivered fraction is a
function of the transmission **schedule alone**. Mobility cannot change it at any speed, in any
model, over any distance that keeps nodes in range. Enabling capture restores the power dependence,
and the speeds immediately separate.

### ⚠️ Two consequences, both of which would have produced a wrong result

1. **`MOBILITY_PLAN.md` (now in `docs/DEFERRED_PLANS.md`) §M2's stated prediction is unreachable under the default config.** It
   predicted mobility would "reduce the bimodality" and "widen the delivery distribution". Under
   `aloha` that is *structurally impossible*, not merely unobserved. A 30-seed sweep run at the
   default would have concluded "mobility has no effect on the LoRa arm" — true, but for a reason
   that has nothing to do with UAVs, and it would have been reported as a physical finding.
2. ⚠️ **The static→mobile difference under `aloha` is RNG stream displacement, not mobility.**
   0.770898 static vs 0.720859 mobile looks like a 5-point mobility penalty. It is not: the
   mobility model consumes random variates and shifts the sender-jitter stream. The proof is that
   speeds 5 and 20 give *identical* delivery — if the gap were positional it would vary with speed.
   **Never compare a static arm against a mobile arm under `aloha` and attribute the difference to
   motion.**

### What this fixes going forward

Any LoRa mobility experiment must run with `--interferenceMatrix=goursaud`, and must say so, because
that is a **different collision model** from the one behind the frozen `N_max = 3` result — so
mobility numbers are not directly comparable to it and must be reported as their own arm. The
alternative reading is equally publishable and more honest: *in a no-capture ALOHA channel, node
mobility is irrelevant to capacity by construction* — which is a statement about the model, and one
the LoRa-FANET literature does not appear to make explicitly.

Displacement (`mean_displacement_m`, `max_displacement_m`) is now emitted in every run's CSV, so
"did the nodes actually move?" is never again a question answered by inference.

---

## F37 — mobility measured at 30 seeds: no significant effect, and the static assumption is now VALIDATED (2026-08-05)

**E20/M2 is answered.** The static assumption in the LoRa arm was previously an *accepted
limitation* (C3, "no mobility"). It is now a **tested and confirmed** one, which is a materially
stronger position: we ran the experiment rather than excusing it.

Artifact `results/raw/lora_mobility.csv`, driver `ns3/run_lora_mobility.py`, 140 runs.

### Both scenario properties verified before any number was trusted

| property | check | result |
|---|---|---|
| **porting correctness** | `--pinStreams=false --speed=0` vs frozen `authbc-lora-capacity.cc` | sent/received **323/249 in both** — bit-identical |
| **clean attribution** | pinned, `aloha`, four mobility configs | all four return **exactly** 0.637771 |

⚠️ These two are **mutually exclusive by construction**, which is why stream pinning is a flag. See
the confound below.

### The result — `goursaud` (capture; the module's own default, and the physical model), 30 seeds

| arm | mean | min | max | σ | Δ vs static | t | significant? |
|---|---|---|---|---|---|---|---|
| static, 0 m/s | 0.745366 | 0.640244 | 0.873065 | 0.063283 | — | — | — |
| Gauss–Markov, 5 m/s | 0.742923 | 0.609756 | 0.863777 | 0.066017 | **−0.244 pp** | −0.146 | **NO** |
| Gauss–Markov, 20 m/s | 0.745083 | 0.603659 | 0.863777 | 0.066280 | **−0.028 pp** | −0.017 | **NO** |
| Random Waypoint, 20 m/s | 0.748988 | 0.641745 | 0.873065 | 0.064528 | **+0.362 pp** | +0.220 | **NO** |

Static 95 % CI **[0.7227, 0.7680]**. Every mobile arm's mean sits inside it, within **0.06 σ** and
|t| ≤ 0.22, against mean displacements of **816–967 m**. Nodes fly nearly a kilometre and delivery
does not move.

### And `aloha`, 5 seeds × 4 arms — the structural prediction, confirmed at scale

All four arms returned **byte-identical statistics**: mean 0.671036, min 0.576324, max 0.793210,
σ 0.104392. Not "close" — identical, as F36 predicts, because with capture disabled position cannot
enter the calculation at all.

### Three conclusions

1. **Mobility does not change the LoRa capacity result**, under either collision model, at speeds
   spanning published FANET practice. Under `aloha` that is provable a priori; under `goursaud` it
   is measured and null. **The conclusion is the same either way, which is what makes it robust** —
   it does not depend on the capture assumption that A2 flagged as consequential elsewhere.
2. ⚠️ **Gauss–Markov and Random Waypoint are statistically indistinguishable here** (0.7451 vs
   0.7490, 0.06 σ apart). `MOBILITY_PLAN.md` §M1 argued RWP is "wrong for a swarm" and should not be
   used; `MOBILITY_SURVEY.md` §2a countered that it is standard practice and should be run as a
   baseline. **The empirical answer retires the argument: the model choice carries no weight in this
   result.** We ran both and say so, instead of defending a preference.
3. **The mechanism is the link margin, not luck.** F25 measured 17–29 dB of headroom; the
   Gauss-Markov bounding box keeps nodes within ~1414 m of the gateway, which costs about 5.6 dB at
   path-loss exponent 3.76. Motion never approaches the sensitivity threshold, so the only route
   left is capture SIR, and averaged over 30 seeds that washes out.

### ⚠️ The confound this run had to remove first, and how close it came to a false finding

Before stream pinning, `aloha` static read 0.770898 and mobile read 0.720859 — a clean-looking
**5-point mobility penalty**. It was **entirely RNG stream displacement**: ns-3 assigns each new
`RandomVariableStream` the next index from a global counter, and the mobility models are constructed
*before* the senders, so installing Gauss-Markov instead of ConstantPosition shifted every sender's
jitter and start-offset stream. The tell was that speeds 5 and 20 gave *identical* delivery — a real
positional effect would scale with displacement.

Pinning the senders' streams by node id removes it. ⚠️ A first attempt at the fix set the
start-offset stream **unconditionally**, so when pinning was off every node shared stream 0+1, drew
the same start offset, and transmitted in lockstep — delivery collapsed to **0.0298**. That was
caught by the porting-correctness property, which is precisely why both properties are asserted in
the driver and re-checked before every sweep.

### What still is not modelled, and must be stated wherever this is quoted

Per-frame Doppler fading. At 20 m/s the LoRa coherence time is ~7.3 ms against a 364 ms frame, so
the channel decorrelates ~50× **within** a single transmission. This scenario moves nodes between
frames; it does not fade within them. The null result above is therefore "mobility does not change
collision-limited capacity", **not** "mobility is harmless to a LoRa link".

---

## F38 — the last six 3-seed artifacts re-run at 30 seeds; A2's capture table is CORRECTED (2026-08-06)

**Why this was necessary.** F30 established the pattern that cost this project four headline
numbers: a small-sample mean compared against a threshold. Drivers were fixed to default to 30
seeds — but **six committed artifacts were never re-run**, and three of them backed published
claims. They were also frozen-phase (`txJitter = 0`), predating E13, so they were stale on *two*
counts. Every one has now been re-derived at 30 seeds with jitter and full dispersion.

### ⚠️ CORRECTION — audit A2's capture-cost table

A2 quantified what the ALOHA collision matrix gives away versus Goursaud capture. Both of its
columns came from 3-seed, frozen-phase runs. Re-measured at 30 seeds with jitter:

| N | A2 published: ALOHA / Goursaud → gain | **corrected 30-seed** | |
|---|---|---|---|
| 8 | 0.8656 / 0.8984 → **+3.3 pts** | 0.87103 / 0.89757 → **+2.7 pts** | |
| 50 | 0.2532 / 0.3453 → **1.36×** | 0.37547 / 0.48561 → **1.29×** | |

⚠️ **The ALOHA baseline at N=50 moved the most: 0.2532 → 0.3755, a 48 % relative change.** That is
the frozen-phase artifact (F32), which inflates dispersion most at high N — exactly where A2 read
its headline ratio. **A2's conclusion survives** — capture is worth a few points and we are
conservatively giving it away — but both quoted figures were wrong and are corrected here.

### Confirmed, not moved

| claim | 3-seed | 30-seed | verdict |
|---|---|---|---|
| **E9: EU preset `N_max = 8`** | 8 | **8** | ⚠️ **holds, but 95 % CI [5, 8]** — 27.6 % of bootstrap replicates give 5. Quote the interval, never the bare 8 |
| **F25: "shadowing changes nothing"** | null | **null** | holds — and now *explained*: see below |
| Goursaud `N_max` | — | **3** | capture does **not** raise `N_max` above the ALOHA value of 3; it helps well below the threshold, not at it |

### The shadowing null is structural, not empirical — and that is a stronger statement

`lora_capacity_shadow500.csv` and `lora_capacity_repro.csv` returned **byte-identical bootstrap
distributions** ({1: 0.013, 2: 0.188, 3: 0.796, 5: 0.003}) despite different radii *and* different
channel models. That is F36's mechanism again: under the ALOHA matrix any co-SF overlap is fatal
**regardless of received power**, so delivery is a function of the transmission schedule alone.
Radius and shadowing act only through power, so **neither can change the result** — the null was
guaranteed before it was measured. F25's finding is upgraded from "measured no effect" to "cannot
have an effect under this collision model".

### Three further defects found while doing it

1. ⚠️ **`config_hash` could not distinguish its own runs.** `run_lora_capacity.py` hashed only
   {dr, nodes, seeds, t, payload}, so `lora_capacity_shadow500.csv`, `_shadow1000.csv` and
   `_repro.csv` all carried the **same hash** despite different radii and channel models. Now covers
   gw_region, channel_model, radius, interference, tx_jitter and epsilon.
2. ⚠️ **`ns3/sensitivity.py` recorded a false provenance**: it hardcoded `ns3_version = "3.41"`
   while calling `ns3_root()`, which resolves to the pinned **3.48** tree. The metadata contradicted
   the binary that produced the numbers. Now read from the tree in use. Its `--seeds` default was
   also still 3.
3. ⚠️ **`lora_phase_artifact_30seed.csv` cites `expectations_preregistered=scratchpad/C1_EXPECTATIONS.md`,
   which is not in the repo.** The artifact claims pre-registered expectations and the evidence for
   that claim is missing — it lived in an agent scratchpad that is gone. The claim cannot be
   verified and should not be relied on until the expectations are re-stated in a committed file.

### The 802.11 geometry sensitivity was robust

`ns3_sensitivity.csv` re-run at 30 seeds moved by at most **2.93 pp** (nakagami1: +10.34 % →
+13.27 %) and under 1 pp for four of six scenarios. Every qualitative conclusion holds. Reported
because a null re-derivation is evidence too — it is what tells us the sampling problem was specific
to the LoRa threshold crossings rather than general to the project.

### ⚠️ The paper carried five stale numbers from this correction

I initially reported that A2's figures lived only in the audit register. That was wrong — the paper
quotes them, and the F38 re-derivation invalidated five passages, now corrected:

| passage | was | now |
|---|---|---|
| capture gain | +3.3 pts at N=8, 1.36× at N=50 | **+2.7 pts, 1.29×** |
| periodic-escape cross-check | 0.868 predicted vs **0.866** measured | vs **0.871** measured (agreement holds) |
| gateway vs peer at N=50 | 2.68× (0.2532 → 0.6781) | **1.90×** (0.3755 → 0.7134) |
| gateway at N=100 | 0.5308 | **0.5071** |
| "N_max moves only from **5** to 8" | 5 | **3** — the ALOHA baseline moved at F30 and this sentence was never updated |
| EU crossing | passes N=8 at 0.9958, fails N=10 at 0.9370 | **0.9526 / 0.9398**, now with the 95 % CI [5,8] stated |

**The narrative survives every one of them** — capture helps but does not move `N_max`, the gateway
improves delivery without moving the threshold, and the escape-probability cross-check still lands.
But six numbers were wrong, and the "from 5 to 8" sentence had been stale since F30.

### S8 closed

`ns3/run_lora_phase_artifact.py` (`make sim-lora-phase-artifact`) now generates both Direction C
artifacts, reconstructed from their own `design=` headers. ⚠️ Re-running will **not** reproduce the
committed files bit-for-bit — those predate the generator and used a different RNG realisation.
Compare distributions, not rows.

---

## F39 — the factorial ablation: the co-design claim was overstated, and is now precise (2026-08-06)

**The gap.** The paper's thesis was that all four knobs "are coupled and must be co-optimized" and
"are not separable". The evidence offered was a **decomposition** (79.2 % placement×batching,
20.8 % encoding). A decomposition attributes a total and is possible even when the axes are
perfectly independent, so it cannot establish coupling. Only interaction terms can.

`analysis/factorial_ablation.py` (`make exp-ablation`), full 2³ factorial on bytes/record:

| term | effect (B/rec) | |
|---|---|---|
| encoding | **−146.09** | largest main effect |
| batching | −57.00 | |
| placement | −24.00 | |
| encoding × placement | **−0.0000** | |
| encoding × batching | **−0.0000** | |
| **placement × batching** | **−24.00** | equal to placement's own main effect |
| encoding × placement × batching | **−0.0000** | |

### What it shows

1. **Placement and batching genuinely couple, exactly.** The placement benefit is the closed form
   **`g_a(1 − 1/b)`**, so it is **identically zero at b = 1**: placements A and B are byte-identical
   on a single-record frame. Measured, A→B saves **0.000 B at b=1** and **48.000 B at b=4**
   (= 64 × 0.75). The interaction term equalling the main effect is the signature of a *pure*
   interaction — placement has essentially no standalone effect to speak of.
   ⚠️ Note the shape: `1 − 1/b` is the same expression the status board warns about for the bare
   75 %. **The term that makes the headline look impressive and the term that couples placement to
   batching are the same algebra.**
2. ⚠️ **Encoding is perfectly separable.** Every interaction involving it is *exactly* zero, and
   structurally so: `s` enters `s + (H_f + g_a)/b` additively, so it cannot interact with anything.
3. **Scheme is byte-degenerate at the operating point** (Ed25519 and ECDSA-P256 are both 64 B). BLS
   at 96 B would cost +8 B/record at b=4 — and batching mutes even that.

### ⚠️ A claim in Related Work was a scale artifact

The paper said *"encoding is coupled to authentication: a smaller payload raises the auth fraction,
which increases the value of batching."* The absolute saving from batching is **81.000 B for JSON,
CBOR and delta alike** (spread 4 × 10⁻¹⁴ B); only the *percentage* differs (27.1 % vs 52.9 %,
a 1.95× ratio) because the denominator shrinks. **Two effects that are additive on an absolute scale
always appear to interact once expressed as ratios.** That is arithmetic, not evidence of coupling.

### ⚠️ The paper contradicted itself — again — and the results section was the correct half

§Results already derived the invariance: *"the record size does not appear, so the auth-byte
reduction … is invariant to header size, signature size, encoding and scheme."* The abstract and
introduction nonetheless claimed all four knobs were coupled and "not separable". This is the third
internal contradiction the audit has found (after `tab:envelope` and the "5 to 8" sentence), and the
same mechanism each time: **prose that no test compares against the model.**

**Corrected** in the abstract, the introduction's thesis statement and Related Work, and a new
Results paragraph states the ablation. The revised claim is *stronger* because it is falsifiable:
one genuine two-axis interaction, one additive contributor, one byte-neutral axis.

**Nothing else moves.** The 75 % auth-byte cut, the −58.68 % total, the decomposition and the
feasibility envelope are all unchanged — the ablation reinterprets them, it does not revise them.
Pinned by `tests/test_factorial_ablation.py` (19 tests), which asserts the closed forms rather than
the numbers, so the zeros cannot drift into small non-zeros unnoticed.

---

## F40 — S9: a pre-registration claim withdrawn rather than reconstructed (2026-08-06)

`results/raw/lora_phase_artifact_30seed.csv` carried the header field
`expectations_preregistered=scratchpad/C1_EXPECTATIONS.md`. **That file is not in the repository.**
It lived in an agent session scratchpad that no longer exists, so the claim that F32/F33's
expectations were stated in advance cannot be verified by anyone — including its author.

**Two ways to resolve it, and only one is honest.** The tempting fix is to write the expectations
file now, from the reasoning recorded in F32. ⚠️ **That would manufacture a pre-registration.** A
pre-registration's entire value is that it was fixed *before* the outcome was known; reconstructing
one afterwards from a document that already describes the outcome produces something that looks like
evidence and is not. It is worse than having no pre-registration at all, because it is unfalsifiable
from the outside.

**The claim is therefore withdrawn.** The header now records what it used to say, that the file is
missing, and why it was not reconstructed. **F32 and F33 stand as ordinary analyses** — their
statistics (Levene, Mann-Whitney U) and their conclusions are unaffected; what is removed is an
unearned methodological claim on top of them. F33 already narrowed the mean-bias half of F32 on
evidence, which is the substance that matters.

Any future Direction C run must commit its expectations **before** executing. Law 6 already requires
stating the expected value in advance; what was missing was a committed place to put it.

---

## F41 — reading the one unread source produced a finding, not a citation (2026-08-07)

`sensors2025_mesh_lora_performance_TOREAD.pdf` had sat in `docs/literature/` unread. Reading it
(Durand & Booysen, *Sensors* 25(5):1602 — an ns-3 LoRaMesh model) yielded three things:

1. **A citation that was earned.** Its statement that *"there is currently no standardised and
   commercialised multi-hop LoRa-based network"* directly supports our single-hop scope, and sits
   beside the mesh reviews already cited.
2. ⚠️ **A sixth Direction C data point.** A keyword sweep of the entire paper for
   seed / repetition / run count / confidence interval / standard deviation / variance returns
   **zero hits**. A 2025 ns-3 LoRa simulation study reports *no replication information at all* —
   the pattern F32/F33 describe, now observed in a paper we did not choose for that purpose.
3. The file is renamed `durand2025_loramesh_ns3.pdf`; "TOREAD" in a filename is a to-do, not a
   status, and it survived for weeks.

### ⚠️ The register was missing a fifth of its own corpus

`docs/literature/README.md` opens with *"Every source consulted for AUTHBC, with why it matters
stated explicitly"* and its header claimed **20 PDFs**. There were **25 on disk, and five had no
entry at all**. All five are now recorded with roles, along with two filename defects that were
found while doing it: `branch2019_multihop_lora_linear.pdf` is actually **Abrardo & Pozzebon**, and
the TOREAD file above. Both are recorded rather than silently renamed, because a link that already
points at the old name should still resolve.

### ⚠️ S10 — a gap the unreadable source exposed

arXiv:2309.15340 (held) is *"…Exploring ECQV Implicit Certificate Cracking"* by Abel C. H. Chen. The
filename is accurate — verified against the arXiv record, correcting an earlier characterisation of
it as mislabeled. **The full text is in Chinese**, so it is not cited: an English abstract is not
the paper, and this register's standard is that cited sources have been read.

But its abstract names exactly what we skipped: it *"analyzes the length of … explicit certificates,
and implicit certificates"*. **F34 charges an explicit 162 B ECDSA certificate and never considers
the implicit (ECQV) alternative**, which is the smaller one and is standard in IEEE 1609.2.

⚠️ The direction of the error is worth stating: charging the **larger** certificate is conservative
for us and **harsher on the CLAS comparison**, whose entire advertised advantage is carrying no
certificate. So the omission cuts against our own favour — it weakens our CLAS position rather than
flattering it, and is safe to leave stated as an upper bound while S10 is open.

---

## F42 — Direction C: the phenomenon has PRIOR ART, and the pilot's "9 of 9" was inflated (2026-08-07)

Two corrections to Direction C, both produced by writing the survey protocol *before* running the
survey (`predictions/DIRECTION_C_SURVEY_PROTOCOL.md`, committed `eb3eda5`, data-free). Neither would have
surfaced from a looser process, and both narrow our own claim.

### ⚠️ 1. The frozen-phase artifact is not unobserved in the literature

Direction C's framing has been that the standard ns-3 LoRaWAN traffic model distorts results *in a
literature that does not notice*. Reading `durand2025_loramesh_ns3.pdf` closely — a paper we
downloaded for a different reason — refutes the second half:

> "In the LoRaMesh PDR analysis … the nodes typically **either have a successful up-link or not**.
> This can be attributed to the **static nature of the network configuration**. Nodes are set to
> always transmit on a **specific SF, time, and channel**; therefore, this results in **certain
> packet collisions being repeated for every transmission cycle**."
> — Durand & Booysen, *Sensors* 25(5):1602, 2025

That is the artifact: bimodal delivery ("either … or not"), correctly attributed to fixed
transmission timing. **The observation is prior art.**

**What remains ours, stated narrowly:** they note it in passing to explain the shape of one figure.
They do not *quantify* it (we measure **2–8× CV inflation** over 30 seeds), do not connect it to
replication reporting, do not observe that LoRaWAN Class A *mandates* the randomisation the module
omits, and propose reinforcement learning — adaptive parameters — rather than transmission jitter as
the remedy. Direction C's contribution is therefore the **quantification and the reporting link**,
not the discovery. ⚠️ Any draft claiming the phenomenon is unreported must be corrected.

### ⚠️ 2. The pilot's "9 of 9" did not meet the protocol's own inclusion criteria

Applying §2 strictly (simulation results **for LoRa**, simulator **is ns-3**, machine-readable,
non-duplicate) to every held PDF, only **4** qualify. The pilot's nine had counted:

* **Haxhibeqiri et al. 2017** — used **their own simulator**, not ns-3. Its single ns-3 mention is future work:
  *"Implementation of modules in system level simulator, like ns-3, … will further be studied."*
* **Mehta et al. 2020** — a **survey**; its ns-3 mentions describe other people's work in a table.
* **Bhatt et al. 2025** — ns-3, but **802.11ah, not LoRa**.
* two further entries that are reviews rather than simulation studies.

So the honest baseline is **4/4 report no replication**, not 9/9. The pattern is unchanged; the
sample is smaller and the criteria are now fixed in advance rather than chosen per paper.

### ⚠️ 3. A narrower keyword set had under-reported hits

The pre-registered keyword set is broader than the ad-hoc regex used during the pilot. Under it,
`durand2025` yields **2 hits** where the earlier sweep reported **zero**. Both are false positives on
adjudication — but the earlier "zero" was an artifact of the narrower pattern, which is precisely why
§3 fixes the keyword set in advance and requires every hit to be read in context.

**Harness:** `analysis/direction_c_survey.py`, artifact `results/raw/direction_c_survey.csv`, with
every adjudication recorded in the CSV rather than held in memory. `UNREADABLE` (< 2000 extracted
characters) is excluded from the denominator, because scoring a scanned PDF as "reports nothing"
would manufacture support for our own hypothesis.

## F43 — the math audit: five constants that were conventions, and one that was a range (2026-08-28)

*Requested by Mohamed: "audit all the math deeply and compare it against the simulation."
Method: re-derive each quantity from its equations, then check it against a discrete-event
simulation written for the purpose. **Nothing here is a wrong number.** Every finding is a
convention or a limit that decides a headline and was never written down — and in three of the
five the unstated choice happens to favour our own claim.*

### The defect class, and why 30 seeds cannot touch it

All of these are **C2 — an unverified constant on the measurement path**. The 30-seed discipline
installed after F30 protects against C1 (small-sample means), which is the failure that already
happened. It offers no protection at all against a constant that is precisely reproducible and
means something other than its label.

### F43a — `D(b)` names the oldest record's age and computes the batch window

With periodic arrivals at rate Λ, a batch window opening at t=0 and closing on the b-th record:

| quantity | value |
|---|---|
| batch-window duration (open → transmit) | **b/Λ** |
| age of the OLDEST record at transmit | **(b−1)/Λ** |

Both confirmed exactly by discrete-event simulation over 200 000 frames, deterministic and Poisson
(under Poisson: Erlang(b, Λ) and Erlang(b−1, Λ), means b/Λ and (b−1)/Λ). docs/02 §7 wrote
"freshness of the oldest record in a batch: D(b) = b/Λ_i + T_air + queueing" — naming the second
and computing the first.

**`b/Λ` survives as the worst case, and it is exactly that:** a record timestamped at its sample
instant may describe state up to 1/Λ older, and (b−1)/Λ + 1/Λ = b/Λ. So it bounds end-to-end
latency including sampling quantisation. **Retained unchanged** — a latency bound should be an
upper bound, and every frozen artifact rests on it. ⚠️ **Cost, now stated:** the tight reading
admits b=5 at both operating points (66.6 B/record, −61.78 %) where the worst case admits b=4
(72.0 B, −58.68 %). **We under-report our own saving by ~3 points.**

⚠️ **One consequence was NOT conservative and is corrected.** docs/02 §7a argued the fully-compliant
corner is a "knife-edge" because "the b=2 frame takes 100.37 ms, 0.37 ms over, so b collapses to 1
and the cut goes to zero", and presented that as a fact about "how tightly this regime is squeezed".
It is a fact about the convention: the oldest record in that frame is aged **50.37 ms**, half the
bound. Corrected in place.

### F43b — H_f is a range, 38–44 B, and 44 is the end that favours the exclusion

Canonical CBOR encodes an integer 0–23 in one byte and one ≥ 65536 in five, so H_f varies with
`src` and `base_seq`: **38 B** for a fresh low-id node, **44 B** an hour into flight at 50 Hz. The
documented 44 B and its 46 B step at b≥24 both reproduce exactly at realistic magnitudes, so the
measurement was sound — docs/01 §2a simply called it constant when it is constant only in b.

⚠️ **The bias direction is opposite for T6.** docs/01 §2a analyses H_f's bias for the *byte
comparison*, where 44 B is conservative. T6's bound is `s_max = M − H_f − g_a`, so a **larger H_f
makes exclusion more likely**. DR3 is excluded for H_f ≥ 39 and **feasible at H_f ≤ 38** — where the
headline becomes *three* of seven EU868 rates, not four. Three independent levers each flip DR3:
H_f (38 vs 44), the payload column (115 vs Klimiashvili's 123 B — the paper already discloses this
one), and s_min (13 B is our own smallest record). **DR0–DR2 are untouched and remain
unconditional at any header size**, which is the half of the claim that genuinely cannot move.
`framer.measure_frame_header_bytes` makes the range measurable rather than assumed.

### F43c — the pre-registered success criterion could not have failed

The ordering is genuine and independently checkable: the ≥40 % criterion is in `docs/04` at
`3354ec1` (2026-07-03 04:42), the E5 result at `a51486a` (2026-07-05 00:34). **That part stands.**

But the quantity it tests reduces exactly to **1 − 1/b** — placement A carries `g_a + H_f` per
record, B carries `(g_a + H_f)/b`, and the ratio is the same identity F13 already forbade quoting.
So the threshold is `1 − 1/b ≥ 0.40 ⟺ b ≥ 2`, independent of encoding, scheme, placement, H_f and
g_a. The other half, V ≥ 0.95, E17 already showed is satisfied by construction with zero margin.
**Both halves are vacuous: no configuration that batches at all could have failed.** Proved for
every (g_a, H_f, b) in `tests/test_math_audit.py::TestSuccessCriterionIsAnIdentity`.

The pre-registration is real and worth keeping. What must go is the implication that it was a live
test — the abstract's "meeting a criterion committed to version control two days before the result
existed" is true about *timing* and false about *risk*.

### F43d — `s` depends on how long you run the generator; its CI is ~150× too narrow

`seq` and `ts` grow with the record index and variable-length encodings charge for the digits, so
mean record size is a property of (encoding, window), not of the encoding:

| | n=1000 | n=10 000 | e1_dominance (30×1000) | p1_sizes (seed 1, n=10 000) |
|---|---|---|---|---|
| json | 191.36 | 193.52 | 191.085 | 193.518 |
| cbor | 66.73 | 68.94 | 66.252 | 68.936 |
| msgpack | 66.29 | 68.84 | 65.160 | 68.836 |
| **delta** | 45.04 | 45.01 | 44.998 | 45.005 |

Delta is flat because it encodes differences. **Two committed artifacts disagree by up to 3.7 B on
the same named quantity and both are correct for their own protocol.** E1's bootstrap CI for cbor
is ±0.02 B — *seed* variation — while the systematic window term is ~2.7 B, **≈150× wider**.

Direction is conservative: a longer flight inflates the CBOR *baseline* and leaves the delta
*optimum* alone, so the reported saving is the pessimistic end (58.68 % at n=1000 vs 59.3 % at
n=10 000). E1 samples the **first ~50 s of each flight**; that is now stated in docs/04 §1.

### F43e — Haxhibeqiri et al.'s N_max = 4 sits inside their own fit's unreliable region

`lora.py` already documents that Eq. (8) does not pass through the origin and predicts 1.783 %
loss at N=0, and that "below N ~ 5 the intercept dominates". Their N_max = 4 is decided at N=4
(4.418 %) and N=5 (5.065 %) — **both inside that band**, with the non-physical intercept
contributing **40 % of the predicted loss at N=4**. Using it as corroboration while the same file
calls the region unreliable is inconsistent.

Direction is again conservative: forcing the fit through the origin gives their N_max = **5**,
which *widens* the gap against our 3. So quoting 4 is the safe choice — it simply needs saying.

⚠️ **And the "≈2× more pessimistic" summary hides a sign change.** The ratio runs 0.91× at N=2
(**we are the more optimistic model there**), 1.07× at N=3, 2.09–2.17× from N=10 up — and the
crossover sits in exactly the N ≤ 3 region where N_max is decided. F18 was retracted for a sign
error on this same comparison; a single-number summary is how that happens.
`haxhibeqiri2017_pessimism_ratio` now refuses to be quoted as one number.

### M4 CLOSED by measurement (2026-08-28)

The U→V crossing was measured at a second frame size: **174 B**, the A+CBOR Pillar-1 frame that
produces the baselines the capacity ratios divide by. Crossing **2.367** against 288 B's **2.435**
— a **0.45 σ** difference, statistically indistinguishable across a **1.66×** change in frame size.
The universal ceiling in `experiments/capacity/config.yaml` is justified, `tab:envelope`'s absolute
213/100/88/31 keep support they previously only assumed, and **no published number moves**.
Prediction committed data-free first (`predictions/M4_EXPECTATIONS.md`, `84adb92`).

⚠️ **The pre-registration also made a DIRECTIONAL prediction the run had no power to test.** I
predicted the crossing would drift slightly *higher* at the smaller frame; it drifted lower, at
0.45 σ against a combined standard error of ±0.151. **Had the noise fallen the other way I would
have recorded a confirmation I had not earned.** Kept visible as a flaw in my own pre-registration:
a directional prediction needs a power estimate, or must be stated as a band. The load-bearing
prediction did carry one (±15 %) and is the reason the run answers its question at all. This is the
same family as S3/S3b — a number that looks like evidence and is not.

⚠️ **N-invariance remains untested.** Both arms are at N = 50 while the envelope applies the ceiling
from N = 2 to N = 213. Frame-size invariance was the cheaper half and the half that varies across
the envelope's rows; the other half is stated, not measured.

### What the audit CHECKED AND FOUND CLEAN

| check | method | result |
|---|---|---|
| OFDM PPDU airtime | hand-derived from 802.11a symbol timing | 1940 µs / 44 µs **exact** |
| Ma & Chen broadcast closed form | vs `sim.dcf_ladder`, an independent slot-exact Monte Carlo | **≤0.08 %** at N=5–50 |
| … and vs NS-3 3.48 | 30 seeds | ≤0.51 % |
| The CFP mechanism | `head_start=False` removes only that asymmetry | collapses to the naive reduction; **16.9× gap at N=50**, reproducing F9 exactly |
| Bianchi unicast | vs NS-3 | band **−0.40 … +1.29 %**, matching the status board |
| Bianchi fixed point | residual of both DCF equations, N=1…1000 | ≤ 7×10⁻¹³ |
| `N_max` first-failure search | exhaustive vs full scan, 7 configs × 4 ceilings | **identical everywhere — search is sound** |
| −58.68 % and 213/100/88/31 | recomputed from artifacts | reproduce exactly |
| Pre-registration ordering | git | genuine, ~1.8 days |

⚠️ **One clean result is clean by accident.** Ma & Chen's saturation throughput is **non-monotone
in N** — it dips near N≈35 and recovers, because each CFP freeze stage contributes an
n·τ(1−τ)^(n−1) hump peaking at n ≈ W₀^(i+1)/2. All three implementations reproduce it, so it is
real physics of the model, not a bug. The `N_max` search breaks on the first violating N, which is
only valid if U(n) is monotone — and U(n) *is* strictly increasing, because its explicit factor n
outruns the recovery. **Safe by arithmetic, not by construction**, and nothing tested it until now.

### Minor

* `bianchi.tau_of_pc(0.5)` raised `ZeroDivisionError` on a **removable** singularity whose limit is
  `4/(2W+2+WM)`. p_c crosses 0.5 for N ≳ 21 (0.5518 at N=35, 0.5953 at N=50), so the solver walks
  through the neighbourhood on every large-N solve. Never triggered; fixed to return the limit.
* `LLC_SNAP_BYTES` / `MAC_HDR_FCS_BYTES` were dead constants — editing them changed no result while
  appearing to. Removed.
* The damped iteration's delivered residual is `_TOL/0.3 ≈ 3.33e-12`, not the documented 1e-12.
  Immaterial; documented.
* **Structural, not fixed:** every record carries `src` and `seq` while the frame already carries
  `src` and `base_seq`; in placement B all records share a sender and have consecutive seq, so both
  are derivable. **10 B/record, ~14 % of the 72.0 B headline.** D6 freezes the wire format and the
  saving does not justify re-freezing every artifact — recorded as known headroom, which makes the
  reported cost an upper bound on an untuned design.

## F44 — the exclusion bound rests on a header we declined to optimise (2026-08-28)

*Mohamed authorised this investigation knowing it might cost the headline: "yes — investigate it".
It did. The result is a better paper, and the reasoning is worth keeping visible.*

### Two things this project always knew separately, and never put together

1. **docs/01 §2a**, since it was written: the frame skeleton is 43 B of which most is CBOR *text*
   key names, "which an integer-keyed profile would shrink substantially — **that is a wire-format
   optimisation this thesis does not claim**."
2. **docs/02 T6**, the paper's most durable claim: a link admits authenticated telemetry iff
   `s_max = M − H_f − g_a ≥ s_min`. **It depends on H_f.**

Nobody joined them. The header this thesis declines to optimise is the reason one of the four
excluded EU868 data rates is excluded.

### Measured (`placement/wire_profile.py`, `tests/test_wire_profile.py`)

| profile | H_f | B/record | DR3 s_max | DR3 |
|---|---|---|---|---|
| current, text keys, `src`+`seq` per record | **44 B** | 94.0 | 7 B | **excluded** |
| integer keys only | **22 B** | 76.5 | **29 B** | ⚠️ **FEASIBLE** |
| integer keys + `src`/`seq` elided | 22 B | 66.5 | 29 B | ⚠️ **FEASIBLE** |

Seven text keys cost **29 B**; the same seven as small integers cost **7 B**. That single change —
no new mechanism, no cleverness, the convention COSE and SenML already use — **halves the header**
and takes DR3 from missing by six bytes to clearing by sixteen.

⚠️ **The eliding of `src`/`seq` is not even needed.** Integer keys alone do it. The record elision
is reported separately (10 B/record) so the two mechanisms can be argued with independently.

### What this costs, and why the paper is better for it

**The headline goes from "four of seven EU868 rates excluded" to "three".** Stated plainly because
it is the paper's most durable claim and it just moved.

**What survives is the part that was always the strong half.** DR0–DR2 stay excluded at a
**zero-byte header and a one-byte record**, because `M = 51 B < g_a = 64 B`: the *signature alone*
overflows the payload. No framing, encoding, batching or chain design reaches them, and the
smallest standardised alternative — a 48 B compressed BLS12-381 G1 point at 126-bit security —
leaves three bytes for the header and the record together. That is arithmetic and cannot move.

**And the boundary becomes constructive.** It no longer only says where authentication cannot fit;
it says exactly what would have to change, and shows that for DR3 the answer is a header redesign
rather than new cryptography. T6's own tier taxonomy always named "encoding" as the tier
compression can attack — this is that tier being attacked, and moving, exactly as predicted.

⚠️ **The wire format is NOT changed.** D6 freezes it, `placement/wire.py` is untouched, every
frozen artifact is bit-identical, and `TestTheFrozenFormatIsUntouched` fails if the lean profile
ever leaks into the shipped format. What changed is that the headroom is now a measured number
instead of an admission, and T6's dependence on our own framing is visible instead of implicit.

### The methodological point, which is the transferable one

This is the third time in this project that a claim survived because nobody composed two facts
that were each individually recorded. F18 (quoting a PDF instead of a figure) and the docs/02 §9c
table (asserting `N_max = 3` one line above a table of 3-seed data saying otherwise) had the same
shape. **A register that stores facts separately does not compose them; only re-derivation does.**

The audit that found this was authorised in full knowledge that it might cost a headline. It did,
and the honest version is stronger — which is the argument for running such audits before a
reviewer does, not after.

---

# 2026-10 — findings from an external review of the paper (F45–)

*`paper/main.tex` was reviewed externally. The comments were audited one statement at a time
against the code and the artifacts. Most were right. The five findings below are the ones that
were **errors in the work**, not in its presentation; each was reproduced before anything was
changed, and each retraction is kept visible where the claim used to live.*

*What they have in common is in F45, and it is the same shape as F44's own closing paragraph —
which is uncomfortable, because F44 is one of the casualties.*

## F45 — the headline design was a sum of sizes; no such frame had ever been built (2026-10-06)

**What was claimed.** The paper's design — delta records, one signature per four records — at
71.99 B per record, −58.68 % against the baseline.

**What it was.** Three numbers measured in three places and added: a delta record size from
`encodings/delta_enc.py`, a header measured on canonical-CBOR frames by `placement/wire.py`, and a
signature length. **No frame carrying delta records was ever encoded, sent or decoded.** The
receiver that would have to decode one did not exist.

That is why three composition errors survived two audits and 1296 green tests: each number was
individually correct, so re-deriving any one of them reproduced it. They are F46, F47 and F48.

**What was done.** The design was built as one object. `placement/wire_v2.py` is a frame format
(integer keys, one chain link per frame, a varint record stream, the same signed bytes as v1);
`placement/session_v2.py` is a sender and a receiver that chain, verify, store and refuse replays.
Every size the lean design now reports is the length of a byte string that was emitted, decoded
and verified. The first format (`wire.py`) is untouched and its artifacts are bit-identical (D6).

Measured (`results/raw/frame_components.csv`, 30 seeds × 1000 records):

| | first format | lean format |
|---|---|---|
| header `H_f` | 44 B (38–44 over a flight) | **23 B** (17–23) |
| chain link | 32 B in **every record** | 35 B **once per frame** |
| self-contained record | 59.85 B (56–61), link included | **24.0 B** (21–25) |
| delta record, 50 ms apart | 44.0 B, link included | **9.0 B** |
| one-record signed frame | 174.25 B (byte model) | **145.77 B** (emitted) |
| design frame, 4 records, decodes alone | 299.85 B = 74.96 B/rec (byte model) | **173.0 B = 43.25 B/rec** (emitted) |

**What the headline becomes** (`results/raw/design_ladder.csv`, adopted point):

| | bytes per record | saving against its own one-record baseline |
|---|---|---|
| first format, as published (one keyframe per four frames) | 71.99 | 58.68 % — ⚠️ **does not meet V ≥ 0.95, see F46** |
| first format, every frame decodes alone | 74.96 | **56.98 %** |
| lean format, every frame decodes alone | 43.25 | **70.33 %** |

The decomposition claim (placement × batching carries most of it, the scheme is byte-neutral among
64 B signatures) is unchanged in kind and is re-measured in the same artifact.

**Guards.** `tests/unit/placement/test_wire_v2.py` (57), `test_session_v2.py` (19),
`tests/unit/models/test_frame.py`, `tests/unit/bench/test_leanframes.py`; every one of 1328
single-bit flips of a frame fails verification; the lean frame arithmetic is held equal to emitted
frames over sender, sequence number and batch.

**The transferable point.** F44 ended: *"A register that stores facts separately does not compose
them; only re-derivation does."* Re-derivation was not enough either. What composes facts is
**building the object they describe** and making it run.

## F46 — delta coding across frames makes frames depend on each other; the published design missed its own target (2026-10-06)

**What was claimed.** Verifiability V = 1 − p for one-frame placements (T3), so the design meets
V ≥ 0.95 at the p = 0.05 it is specified for.

**What is true.** The published design keyframes every K = 16 records and batches b = 4, so only
one frame in r = 4 decodes without its predecessor. A lost frame takes every later frame with it
until the next self-contained one. With r the number of frames per self-contained frame:

    V = (1/r) · Σ_{j=1..r} (1 − p)^j

At r = 4, p = 0.05: **V = 0.8811**, not 0.95. The byte model had amortised a keyframe over frames
that the verifiability model treated as independent. The two models had never met in one object.

**Measured with the decoder in the loop** (`results/raw/e3_codec_loss.csv`: 30 seeds × 240 frames
per cell through `LeanSender` → loss → `LeanReceiver`):

| frames per self-contained frame | V at p = 0.05, independent loss | closed form | bytes per record |
|---|---|---|---|
| **1** | **0.9518** [0.9469, 0.9565] | 0.9500 | 43.25 |
| 2 | 0.9213 [0.9163, 0.9268] | 0.9263 | 41.38 |
| 4 (as published) | 0.8764 [0.8635, 0.8894] | 0.8811 | 40.44 |
| 16 | 0.6546 [0.6185, 0.6904] | 0.6649 | 39.73 |

Only r = 1 meets the target at p = 0.05. A cleaner link admits a longer interval — by the
closed form r = 4 at p = 0.02 (V = 0.951, barely) and r = 8 at p = 0.01 — but **the whole prize is
3.5 B per record** (43.25 → 39.73), so the design simply uses r = 1: every frame carries a
keyframe and decodes alone.

Burst loss (Gilbert, mean burst four frames, same mean loss) costs a dependent design *less* —
0.929 at r = 4 against 0.876 — because losses that arrive together waste fewer good frames. It
never rescues it. The closed form for the burst case was cross-checked against an independent
three-million-frame simulation.

**Consequence.** The −58.68 % headline belonged to a design that did not meet its constraint. The
corrected first-format figure is 56.98 % (F45). T3 is restated as T3′ in `docs/02`.

**Guards.** `models/frame.py::verifiability`, `verifiability_gilbert`, `max_ref_interval`;
`tests/test_frame_artifacts.py::TestVerifiabilityWithTheCodecInTheLoop`.

⚠️ **A defect of the same kind in a frozen artifact, found on the way and not changed.**
`run_e3` reports the *mean* V with a bootstrap interval of the *median* (`bootstrap_ci` defaults
to the median), so `e3_loss.csv` has intervals that need not contain their own point. The new
runner passes `statistic=np.mean`. The frozen file is left as it is (D6) and listed in
`docs/OPEN_ITEMS.md`.

## F47 — the exclusion test charged neither the chain link nor a record that decodes alone. ⚠️ F44 is WITHDRAWN (2026-10-06)

**What was claimed.** T6: a link admits authenticated telemetry iff `s_max = M − H_f − g_a ≥ s_min`,
with s_min = 13 B. Hence DR3 (115 B) "misses by six bytes" under the 44 B header — and, in **F44**,
that an integer-keyed header "rescues" it, taking the count from four excluded rates to three. The
abstract of the paper said so.

**What is true.** Two things a frame must carry were never charged:

* the **chain link**. Per-frame chaining (adopted on the LoRa arm, F5) moves the 32 B link out of
  the records and into the frame — where it still has to travel. The test subtracted it from the
  record and added it nowhere.
* a **record that decodes alone**. 13 B was the *mean delta* record less its link. A frame that
  verifies without its predecessor needs a keyframe: 19–25 B in the lean format.

Charged, the smallest lean frame the format can emit at all — node 0, sequence 0, one record of
zeros — is

    16 (header) + 35 (link) + 64 (signature) + 9 (record) = 124 B

and **header + link + signature alone are 115 B: the whole DR3 payload, before any record.**
DR3 is excluded under either header, whatever the telemetry. F44's "29 B of room" was 29 − 35 < 0.

**The count was also wrong for a second reason.** RP002-1.0.3 defines **twelve** EU863-870 data
rates, not seven: DR7 (FSK) and DR8–DR11 (LR-FHSS) were never considered.

`results/raw/exclusion_matrix.csv`, 64 B signature, both formats:

| payload limit | data rates | verdict | why |
|---|---|---|---|
| 50 / 51 B | DR0, DR1, DR2, DR8, DR10 | **excluded** | the signature alone overflows |
| 115 B | DR3, DR9, DR11 | **excluded** | header + link + signature fill the payload |
| 222 / 242 B | DR4, DR5, DR6, DR7 | feasible | |

**Eight of twelve excluded; four feasible** — in both formats, under both payload tables.

What each relaxation buys, from the same file:

* **Take the chain link off the air** (arithmetic, not an implemented format): the three 115 B
  rates become feasible (99–112 B frames). The five 50/51 B rates do not.
* **A 48 B signature** (BLS12-381, minimal signature size): the signature now fits 51 B and leaves
  3 B. On the 115 B rates a frame of zeros would fit (108 B) but this telemetry's smallest frame
  is 118 B. ⚠️ **A three-byte miss is not an exclusion** and the artifact grades it separately
  (`excluded for this telemetry`).
* **A 13 B symmetric tag** (the MAVLink 2 signing trailer — which authenticates a link, not an
  originator): fits the 115 B rates. At 50/51 B header + link are already 51–58 B, so **a
  hash-chained frame does not fit there under any authenticator.**

**Scope, stated because the review asked and it is right.** The result holds for (i) LoRaWAN's
regional payload limits — the raw LoRa PHY carries 255 B and is not excluded; (ii) one public-key
signature in every frame; (iii) no loss recovery; (iv) ε ≤ p, which is what stops a signature
being fragmented across frames (`optimizer.max_fragments`). At p = 0.01 and ε = 0.05 a unit may
span five frames and the exclusion no longer holds as stated.

**What was removed.** `placement/wire_profile.py` and `tests/test_wire_profile.py`, which measured
the "alternative profile" F44 rested on: the lean format now exists for real and says the
opposite. `optimizer.exclusion_tier` and `max_record_bytes`: the size half of T6 is now
`models/frame.py::FlatLayout.exclusion`, one definition shared with the byte and verifiability
results. `tests/unit/models/test_exclusion_t6.py::TestTheWithdrawnArithmetic` pins the old numbers
(7, 29, 13) beside the emitted frames that contradict them.

**Still true from F44:** key names are 29 of the first header's 44 B and 7 of the lean header's
23 B, and DR0–DR2 are excluded at a zero-byte header.

## F48 — the LoRa record size was measured at 50 ms spacing and used at 5.5 s (2026-10-06)

**What was claimed.** On DR5 a 231 B frame carries b = 7 records of 13 B each (plus header, link
and signature), sustaining 0.182 records/s under the 1 % duty cycle.

**What is true.** 13 B is the delta record measured with records 50 ms apart. At 0.182 records/s
they are **5.5 s apart**, and a difference grows with the time it spans
(`frame_components.csv`, lean format):

| spacing | 50 ms | 0.1 s | 1 s | 5.5 s | 16.5 s |
|---|---|---|---|---|---|
| delta record | 9.0 B | 10.1 B | 12.5 B | 13.6 B | 16.2 B |

and the frame also needs one keyframe to decode alone (F46). Sized at the spacing the batch itself
implies (`results/raw/lora_budget.csv`, DR5, 242 B payload):

| | records per frame | frame | sustained rate |
|---|---|---|---|
| as published | 7 | 231 B | 0.182 rec/s |
| first format, corrected | **5** | 239.6 B | **0.127 rec/s** |
| lean format | **8** | 241.2 B | **0.200 rec/s** |

The frozen LoRa artifacts (`lora_codesign.csv`, the `lora_capacity*` files) were produced with the
published frames and are left as they are (D6). The capacity simulation sent a 218 B frame on the
222 B payload table; the corrected frames on that table are 214.0 B (lean, six records) and
221.7 B (first format, four records), within 2 % of it in size and airtime. So the capacity result
— `N_max = 3`, within ≈ 500 m — is not re-run; what changes is how many *records* each of those
frames carries, which is the table above.

## F49 — four bibliography entries had wrong metadata; one paper was cited under another paper's authors for two months (2026-10-06)

**What was wrong** (`paper/refs.bib`):

| entry | was | is |
|---|---|---|
| the LoRa scalability model (F20, F43e) | "Bor et al." | **Haxhibeqiri, Van den Abeele, Moerman, Hoebeke**, *Sensors* 17(6):1193, 2017 |
| the CLAS comparison source (F34) | attributed to authors of two of the schemes it compares | **Li et al.**, *PLOS ONE*, 2025 |
| Tito-Lara et al. | given names wrong | corrected from the registry record |
| the NDSS 2024 certificate-policy source | shortened title | full title and DOI |

The first is the serious one. The name was in the paper, the thesis, the code
(`lora.bor2017_loss_pct`), eight documents and a test file name. Each of these sources had been
read, each was recorded as verified in `A3_CITATION_VERIFICATION.md` (now in `docs/literature/README.md`), **and the paper carried a
paragraph saying so.** The verification had checked that the DOI resolved and the claim was in the
PDF. It had not compared the author list.

**What was done.** Everything renamed (`haxhibeqiri2017_*`), with a dated correction note at the
definition. `analysis/verify_citations.py` (`make verify-citations`) compares **every** entry with
its Crossref / DataCite / arXiv record — family names in order, given-name initials, title, year —
and writes `results/raw/citation_check.csv`; entries with no registry record must name the held
file they were checked against. 58 entries: 45 verified against a registry, 13 against held
documents, 0 failing. `tests/test_citations.py` holds that the recorded check covers every entry
and is not stale. The paper's "citation integrity" paragraph is deleted: a claim like that belongs
in a check that runs, not in prose.

⚠️ F18's lesson was *"quoting the PDF is not enough: quote the figure."* This one is narrower and
more embarrassing: **check the title page.**

## F50 — the load ceiling U = 2.435 is not N-invariant; a pre-registered prediction failed (2026-10-06)

**What was claimed.** Every "N_max at V ≥ 0.95" on the 802.11 arm — 31, 100, 55/88, 213, and the
1.9–3.3× range built on them — was `n_max(…, u_ceiling = 2.435)`: one utilisation ceiling,
measured in ns-3 at **N = 50 with a 288 B frame** (D3), applied to every configuration. The
status board called the ratios "protected by construction". Nothing had ever simulated a
configuration at its own claimed capacity.

**What was done.** `predictions/NMAX_DIRECT_EXPECTATIONS.md` was committed data-free (`6f82599`) with the
prediction that a direct search would land within ±10 % of the ceiling's figure in each of six
cells. 1080 runs later it **failed**: the lean design crosses at 109 on the grid (118.3
interpolated) against 142 — −23.2 % / −16.7 %, the whole interval below the band — while the
long-frame cell E crosses *above* its figure (+8.2 % / +11.7 %). The utilisation at the simulated
crossing ranges over U\* = 1.98–2.61. The signs differ, so this is not a constant to re-tune.

**Consequences.** (1) A V ≥ 0.95 capacity is now a simulated quantity, per configuration, with a
bootstrap interval (docs/02 §6e); the ceiling's figure survives only in the column
`n_max_load_ceiling`, beside its error. (2) Every capacity and ratio on the status board that
came from the ceiling is superseded by `design_ladder.csv`; the paper's and thesis's are
generated from it. (3) A configuration that was not simulated has no V ≥ 0.95 capacity anywhere.

**Three defects in the measurement itself**, each found before a number was quoted, are in the
outcome section of that document: the driver printed the bootstrap median as the estimate; the
interpolated crossing was added after the data; the power estimate was optimistic.

⚠️ **Defect class C5** (a claim wider than its experiment): a ceiling measured at one (N, frame)
applied at all. It is the same error as E8's "U is a feasibility boundary", one level up — and
T7's withdrawal, F12 and the D3 note on E8 had each walked past it.

## F51 — strictly periodic senders freeze their phases on 802.11 too: the spread is an artifact; the mean moves by under 0.005 (2026-10-06)

**Observed.** In stage 1 of F50 the per-run criterion failed at *every* node count: even well
below the crossing, two to five of 30 runs delivered under 0.95. Per-node data
(`ns3/run_phase_lock_diagnostic.py`, `ns3_phase_lock_diagnostic.csv`, 580 rows) show why: in the
worst seed at N = 29, **four nodes deliver nothing and 22 lose nothing**.

**Mechanism.** `authbc-delay.cc`'s default OnOff sources are strictly periodic with a random
start, so relative phases are fixed for a run. ns-3.48 raises CCA-busy only at the **end of a
4 µs preamble-detection period**; two nodes whose phases fall within it never hear each other
start, and collide in every period. A run is one phase configuration, not a sample of the
channel. This is the 802.11 counterpart of the LoRaWAN frozen-phase artifact (F42), softened by
carrier sense and not removed by it.

**Tested, with predictions registered before each run** (follow-ups F1 and F1b in
`predictions/NMAX_DIRECT_EXPECTATIONS.md`; new scenario options `--txJitterMs`, `--txSkewPpm`,
`--perNode`; the published path is bit-identical with all three at zero):

| prediction | outcome |
|---|---|
| the source does not change the **mean** delivery | **holds** — every \|z\| < 2.5, mean difference +0.0027 |
| a 1 ms send jitter at least halves the per-run spread | **fails** — ratios 0.33 / 0.60 / 0.67 / 0.45 |
| a ±5000 ppm rate offset brings the spread under 0.004 | **fails** — 0.0052 / 0.0040 / 0.0029 / 0.0057 |
| the offset source and the redraw-every-period source agree in the mean | **holds** — within 0.0011 |
| per-node: no node silent, none loss-free, once phases move | **holds** (both) |

Redrawing the send time within every period brings the per-run sd to 0.05–0.11 of the frozen
value. By the rule registered in F1b, **every reported capacity uses that source**
(`nmax_source: period`). The two failures are recorded as failures; the residual spread of the
rate-offset source is unexplained and is an open item.

⚠️ **"Holds" in the first row means "within the tolerance registered", not "zero".** With all six
cells run under both sources: mean delivery is **+0.0031** higher with redrawn phases over 14
common points (10 positive, none beyond 1.81 standard errors), and all six interpolated crossings
are higher, by 1–9 %. The points are close to independent — per-seed delivery is uncorrelated
between node counts (mean correlation +0.01 over 30 pairs), because ns-3 assigns random streams
in creation order — so the average has a standard error of 0.0014: **about two standard errors.
Weak evidence of a real difference, not established.** Stated in the paper as a measured
difference, not as "the same mean"; more strictly periodic runs would decide it (`OPEN_ITEMS`
G6).

⚠️ **A wrong explanation was written first, and committed** (`fad28e0`): that the 30 seeds are
the same 30 phase draws in every cell, so the common sign was one sample agreeing with itself.
That was inferred from reading the scenario and is false — the draws are shared only between
cells at the *same* node count (A and C at N = 31 correlate at 0.98). Corrected in the
pre-registration document with the wrong paragraph left visible. It is defect class C2 in
miniature: a mechanism asserted from the code and not checked against the data that was already
on disk.

⚠️ **Defect class C8** (a simulated source more regular than any real one; classes as numbered in
`paper/methods.tex`). Seeds do not remove
it — each seed is one more frozen configuration — and averaged over 30 seeds it reads as noise
about a mean. **Scope of the damage:** the saturation validation (F30: unicast and broadcast
goodput) is unaffected, because a saturated sender has no period. The D3 delay sweep and its
U = 2.435 crossing did use the strictly periodic source: by the first row above its mean is not
biased, but its seed-to-seed spread includes this artifact.

## F52 — record sizes checked against twelve public PX4 flight logs (2026-10-06)

Every record size in the project comes from a synthetic generator (`bench/telemetry.py`). A
reviewer asked whether real telemetry compresses the same way. `predictions/PX4_LOGS_EXPECTATIONS.md`
fixes the selection rule and the prediction, committed data-free (`e4e3cdf`); the logs are pinned
by SHA-256 in `experiments/px4-logs/manifest.yaml`.

| | real (12 logs, 29 092 records) | generator, same spacing |
|---|---|---|
| delta record at 0.2 s | **11.06 B** (10.00–13.21 across logs) | 10.83 B |
| keyframe | 21.98 B | 24.0 B |
| saving of the design over per-record signing | **69.08 %** | 69.38 % |

**The load-bearing prediction holds** (delta ≤ 13 B, saving ≥ 68 %). One range prediction
**missed**: keyframe 21.98 B against a predicted 22–25.

⚠️ **Three limits, all stated in the paper.** (i) The public logs carry position at **5 Hz**, so
the prediction was amended — before any size was computed (`c2080fd`) — to 0.2 s; the delta
record at the 20 ms of the adopted point is **untested** against real data and lies between the
9 B floor of the format and the 0.2 s value. (ii) The mean flatters a fast swarm: five of six
multicopter logs are mostly hover; fixed wings need up to 13.2 B (saving 68.2 %). (iii) One
autopilot's public archive, default logging profile.

## F53 — eight small defects found while building the above (2026-10-06)

1. **`e3_loss.csv` reports a mean with the bootstrap interval of the median.** `run_e3` takes
   `mean(V by seed)` and calls `bootstrap_ci`, whose default statistic is the median. Checked
   against the frozen artifact: the interval contains the reported mean in **all 120 rows** (the
   mean sits up to 0.78 half-widths from its centre), and no paper or thesis number reads those
   interval columns. **Left unchanged** — the artifact is frozen (D6) and no conclusion moves —
   and recorded here so the columns are not quoted as the interval of the mean. The new loss
   experiment (E10, `e3_codec_loss.csv`) passes `statistic=np.mean` and adds `V_se`.
2. **Two rows of the header-size table were wrong** in docs/01 and in a `framer.py` comment: H_f
   for 24/24-bit and 256/256-value fields is **40 B and 42 B**, not 39 and 40. The endpoints
   (38, 44) were right, so F43b's range stands. Now derived by `frame.first_header_fields` and
   held by a test.
3. **The ns-3 scenario was rebuilt** (system headers had changed; all 1007 translation units
   recompiled). Eight stored runs reproduce exactly with the old and the new binary. The
   LoRaWAN library was rebuilt in the same pass; `run_lora_capacity.py` re-run at N = 2, 3 and 5
   (90 runs) reproduces the stored rows of `lora_capacity.csv` in every cell.
4. **A symbol was used twice:** R for the PHY rate and for the keyframe interval. The interval is
   now r everywhere (paper, thesis, docs/02, F46).
5. **The Semtech datasheet cited is not the revision the constants name.** `models/lora.py` says
   its constants were transcribed from Rev. 7 (May 2020); the copy held, and the one the
   bibliography cites, is Rev. 4 (March 2015). Checked value by value against the held copy: the
   symbol-rate and time-on-air formulas and all seven sensitivity figures the model uses are
   identical. No number moves. Recorded at the definition and in the literature register.
6. **The methods paper quoted a survey that was never held** (Kurkowski et al. 2005): its years
   given as 2000–2004 (the publisher's abstract says 2000–2005), a "fewer than 15 %" figure
   attributed to "follow-up work" (the held follow-up, Cavalcanti et al. 2018, attributes it to
   Kurkowski et al. themselves), and "none of 84 papers referenced public code", which nothing
   held supports. Rewritten to what Cavalcanti et al. report, with that attribution. The PDF is
   still not held — open item G8. This is F49's class in the document written to describe it.
7. **"LoRaWAN Class A devices are required to randomise transmission timing" had no source** —
   in the thesis, in F28's text, and in three scenario comments. It is true, and now cited:
   TS001-1.0.4 (held) lists as a transmission rule that an end-device "pseudo-randomly changes its
   transmit periodicity to prevent systematic synchronization of populations of end-device
   transmissions". The standard names the artifact F28, F42 and F51 measured.
8. **`models/broadcast_dcf.py` still quoted "all agree to ≤ 0.36 %"**, the figure docs/02 had
   corrected on 2026-07-29 (idle slots reach 0.75 % on ns-3.41; the current bound is ±0.51 % on
   goodput at 30 seeds). A correction that never reached a docstring: class C6.

## F54 — a line in airtime predicts the V ≥ 0.95 capacity of configurations it was not fitted to (2026-10-07)

**The question F50 left.** One utilisation ceiling does not give the capacity of every
configuration. Is there any closed form that does, or only a table of simulated values?

**The hypothesis**, found by looking at the six stage-1 crossings and therefore treated as a
hypothesis: at the 5 % level, loss is a line in airtime,

    0.05 = N·f·(a·T + c)        f = Λ/b frames per second per node,  T = airtime + DIFS,
                                 c = 8 µs fixed (twice ns-3's preamble-detection period)

with one fitted constant a. N·f·T is the fraction of time the neighbourhood's frames occupy the
medium; c·N·f is the chance that another frame starts inside the window in which a station cannot
yet hear it.

**The test** (follow-up F2 in `predictions/NMAX_DIRECT_EXPECTATIONS.md`). Seven configurations that had
not been simulated were named; the line's value for each was written down with a tolerance of
±6 %, and a second condition — closer to the line than to the single ceiling in the five cells
where the two differ by more than a tenth; both were committed before any of the seven was run
(`47ebbbb`, amended in `2b58082`, recalibrated predictions in `fad28e0`). a = 0.0710 is the mean of
the six calibration cells' slopes.

**Outcome: it holds** (`ebd316c`). Simulated against predicted: G −2.7 %, H −1.3 %, I −2.3 %,
RA +0.3 %, RB −3.4 %, RC +0.7 %, RD −1.4 %; the single ceiling misses the same seven by −3.5 to
−15.3 % and +5.7 to +14.5 %. It holds equally with the slope as first registered (0.0749; all
within 4.7 %), so it does not rest on the recalibration.

**What it licenses.** The paper may state the line as the closed form for this threshold, with
its domain, in place of the ceiling. It may not quote the line *as* a capacity: every N_max in
the tables is a simulated value (`design_ladder.csv`).

⚠️ **What it does not.** (i) The residuals are ordered by frame rate — +3.6 % at 50 /s, +0.5 %
at 20 /s, −2.0 % at 12.5 /s, −2.4 % at 5 /s — so the slope is not quite constant and the line
must not be extrapolated beyond 5–50 frames/s. That pattern was written down before the test.
(ii) One loss level: loss is convex in load. (iii) One PHY rate, one collision domain. (iv) A fit
to a simulator; c is ns-3's detection latency, not a radio's. (v) A slope of 0.071 is close to
1/W₀ = 0.0625, the chance that two deferring stations draw the same backoff slot. That is an
observation and **not** a derivation; it is recorded here so that nobody presents it as one
without doing the work.

This is the third pre-registered prediction of the capacity study to be scored, and the first to
hold. The two that failed (the ±10 % of F50, and two spread predictions of F51) are what made
this one worth testing properly.


---

## F55 — re-auditing the revision against the review: eleven places where "done" was not yet true (2026-10-07)

**How it was found.** Mohamed asked for the revised paper and thesis to be audited again against
the review. The review was re-read in full and each of its requests was looked up in the built
PDF, not in the response that had been written about it. Every one of the items below had been
recorded as done.

| # | what the review asked | what the text actually did | now |
|---|---|---|---|
| 1 | one LoRa batch and rate (its list of inconsistencies) | the paragraph gave the 242 B frame's batch and rate (eight records, 0.20 rec/s), then the capacity and the neighbourhood total of a simulation run at 222 B (six records, 0.165 rec/s) — **the same kind of mismatch, re-created** | the simulated configuration is named and generated (`\loraSim*`); the generator refuses to run unless the lean frame at 222 B holds the simulated batch and is within 2 % of its airtime |
| 2 | (its root concern: sizes that are sums) | the ladder caption, the thesis caption, the checklist and the first contribution said every lean size is an emitted frame. **Row 7 is not** — the codec always delta-codes, so "no delta coding" is sized from measured parts — and neither is any first-format row | † on every such row in both tables; the contribution claims emitted frames for the design and its baseline only; a test compares the marks with `sized_from` |
| 3 | a curve of bytes against batch size with the chain link per record and per frame | no curve; the response said the lean format *was* the answer | `fig_bytes_vs_batch.png` (`analysis/figures_frames.py`), three curves from `frame_components.csv`. **Of the 31.71 B between the two designs at b = 4, 24 B is where the link sits.** With a link in every record, twelve records per frame (54.32 B) still cost more than one link per frame at four (50.96 B) |
| 4 | captions of one or two lines | six ran to three or four lines | cut; a test bounds every caption |
| 5 | the hash chain cited to Haber–Stornetta *instead of* the Bitcoin paper | both were cited | the paper cites the first only; the thesis credits the construction to it and Bitcoin with the blockchain |
| 6 | an abstract of about 180 words | about 200 as printed (the test allowed 200 by its own, looser count) | **about 180 as printed** — 186 tokens, 179 when a unit is counted with its number; the test bound is tightened to match |
| 7 | a note that DR7 is FSK | all twelve rates were counted, none named | "seven LoRa (DR0–DR6), one FSK (DR7) and four LR-FHSS (DR8–DR11)"; a test checks it against the matrix |
| 8 | a loss budget equal to the target leaves the design no margin, by construction | the length-dependent loss was added, the margin at the *measured* loss was not | one sentence: at the 2.3 × 10⁻⁴ measured between two radios every interval meets the target (V = 0.998 at r = 16). The keyframe per frame is bought by the specified budget, not by the measured link |
| 9 | intervals on the 802.11 capacities | in the ladder, not in the two-point capacity table | both tables |
| 10 | 802.11p | a "10 MHz channel" was modelled and not named | named (`phy.ofdm_10mhz` uses its timing: 13 µs slot, 32 µs SIFS); still a model, and said so |
| 11 | the hash is 71 % of the delta record | fixed in the design, **never stated in the thesis**: chapters 1, 4 and 7 still called 45 B "the record" and computed φ = 58.7 % on it | a remark in ch. 7: 13 B of telemetry and 32 B of link; signature and link are 96 of 109 B, **88 %**. φ as defined understated its own point |

Also aligned: the body now uses the two nouns of the title (*exclusion bound*, *capacity
envelope*), which until now appeared in the title only.

**Lesson.** A response to a review is a second document that can drift from the text, exactly as
a paper drifts from its artifacts. Items 1, 2 and 4–6 were written as done from memory of the
edit, not from the built PDF. **Audit the deliverable, not the description of it** — the same rule
as "check the figure, not the quotation", one level up.

## F56 — the stream-signing baselines simulated as frames: a second prediction that held, and a defect its scoring caught (2026-10-07)

**Why.** The comparison with Wong–Lam, Gennaro–Rohatgi, EMSS, TESLA and MAVLink 2 signing gave
each scheme a saturation bound only, beside a design whose capacity is simulated. A baseline
measured with a weaker instrument than the design is still a weak baseline.

**What was done** (follow-up F3 of `predictions/NMAX_DIRECT_EXPECTATIONS.md`, registered in `f72db7f`
before any run). Five cells — each scheme's frame at its rate — through the same direct search as
the ladder: 30 seeds, seven node counts at unit steps, 1,050 runs. The airtime line's crossing
for each was committed first, with the slope calibrated before F2 and nothing re-fitted.

**Outcome.** All five inside the ±6 % band, points and intervals:

| scheme | frame | line | simulated | N_max [95 %] | vs line |
|---|---|---|---|---|---|
| MAVLink 2 tag | 94 B | 40.6 | 42.15 | 42 [41, 42] | +3.8 % |
| TESLA | 106 B | 38.8 | 40.44 | 40 [40, 40] | +4.2 % |
| Gennaro–Rohatgi | 114 B | 38.0 | 39.44 | 39 [39, 39] | +3.8 % |
| EMSS | 146 B, 50.5 /s | 33.6 | 34.81 | 34 [34, 34] | +3.5 % |
| Wong–Lam tree | 211 B | 28.0 | 29.00 | 28 [28, 29] | +3.5 % |

So the finding the saturation bound gave survives simulation, and with the same instrument on
both sides: **replacing a 64 B signature by a 13 B tag moves N_max from 35 to 42; putting four
records in a frame moves it to 124.** These schemes amortise the cost of signing; what binds is
the frame.

All five sit 3.5–4.2 % *above* the line. That was written down beforehand as an expectation
(the two calibration cells at 50 frames/s sat 3.4 and 3.8 % above it): the residual ordered by
frame rate of F54 is repeatable, a bias and not noise.

⚠️ **What it does not license.** A simulated delivery is an **upper bound** on what TESLA, EMSS
and Gennaro–Rohatgi verify — their packets wait for a later key, a later signature packet, or
every earlier packet. The table marks those three. No scheme is implemented.

**The defect.** The first scored table had **four** rows, not five. `ns3_nmax_direct.csv`
stores the send jitter with six significant figures (`f"{jitter:g}"`), and three readers looked a
cell up by the *exact* period: the scorer, the builder of `stream_baselines.csv`, and the plan
writer. Every period until now was 20, 50, 80 or 200 ms. EMSS sends 50.5 frames/s; its period,
19.80198… ms, is stored as 19.802. The cell was silently absent from all three — in the artifact
it would have been an empty capacity, and a resumed campaign would have re-run it whole.

* **Why it was caught:** the scorer returns only bracketed cells and its caller compared the set
  of cells with the registered five. A scorer that printed "what it found" would have shown four
  plausible rows.
* **Root cause, not symptom:** one function, `provenance.as_written`, now says what a number is
  once a result file holds it, and the driver, the artifact builder, the analysis, the figure and
  the tests all compare through it. No tolerance was introduced.
* **Regression tests:** a 19.802 ms run is recovered by the plan as `period`; every cell summarised
  at about one period is matched as one; the scored set is exactly the five.

**Lesson.** The same shape as the waiter that matched its own command line (`docs/06` §10): *a lookup that can miss must be
checked against the list of what it was supposed to find.* Silence from a filter is not a result.

## F57 — a FANET batch-authentication source obtained, read and cited; it supports the axis finding (2026-10-07)

The submission checklist had listed Rajasekaran et al. (Drones 6(1):14, 2022) since August as a
missing comparator that "needs a browser". The publisher's article page answers a script with 403;
its static file server does not. The PDF (CC BY 4.0) is in `docs/literature/`, was read in full,
and its bibliography entry was checked against Crossref — which shows **five** authors where the
checklist had four.

What it supports is what F34 found for CLAS: in its Table 5 the communication cost of n
authentications is **n times the cost of one** (1184·n bits). Batch authentication shares the
verifier's work; the bytes stay linear. One sentence in the paper's related work and one in the
thesis say that and no more: the scheme authenticates drones to a user, it is not broadcast
telemetry, and no size of ours is compared with it.

---

## F58 — the crossing derived: two loss mechanisms and no fitted constant reproduce every simulated capacity (2026-10-08)

**The question** (`OPEN_ITEMS` G18). F54's airtime line has one fitted constant and a residual
ordered by frame rate; its slope was "close to 1/W₀" and nobody had said why. Mohamed chose to
derive it.

**The derivation** (docs/02 §6g). In this scenario a frame is lost in two ways and no others:
two deferring stations' backoff counters reach zero in the same slot (probability 1/W for any
two that wait together), or a station decides to send inside the 4 µs in which it cannot yet
sense another's transmission. Counting the first with an M/D/1 queue and the second directly:

    loss ≈ ρ·[1 − (1 − 1/W)^(ρ/(1−ρ))] + (N−1)·f·8 µs,      ρ = (N−1)·f·T

Nothing is fitted. It puts the eighteen simulated crossings within 5.5 % (mean 2.3 %).

**What the fitted slope was.** a = ρ/(W(1−ρ)). The crossings sit at occupancies of 0.48–0.60,
mean 0.53, where that is 0.058–0.092 and **0.071 at the mean** — the fitted value. The line is
the tangent of a curve at one loss level. It sat near 1/W because ρ/(1−ρ) ≈ 1 there.

**The exact version, and the comparison.** `src/authbc/sim/dcf_unsaturated.py` simulates the
access rule and nothing else. Against every point ns-3 has run at the designated source
(`results/raw/dcf_model_vs_ns3.csv`):

| | worst crossing error | mean | worst delivered-fraction difference |
|---|---|---|---|
| **event model, nothing fitted** | **1.2 %** | 0.5 % | 0.0023 over 153 points |
| closed form, nothing fitted | 5.5 % | 2.3 % | — |
| airtime line, one fitted constant | 4.0 % | 2.6 % | — |
| single load ceiling | 15.3 % (13 cells) | — | — |

Ties are 51–85 % of the loss; the detection window is the rest. So the capacities of §6e are
not a property of ns-3's internals: a second implementation that shares no code with it and
knows only the standard's constants and one detection time lands on them.

⚠️ **How this must be read.**
1. **It is a comparison.** The model was completed beside one of those cells: the first version
   was 0.005 high in delivered fraction everywhere, and the cause — a frame arriving within 4 µs
   *before* a counter runs out collides too, not only one arriving after — was found from that
   cell. A model adjusted while looking at data has not predicted that data.
2. **The predictions are F5**: six crossings where no run had been made (window doubled;
   2 % and 10 % loss), committed in `9e9c096` before their runs. There the three readings part
   widely (for cell C with the window doubled: 53, 43 and 39 neighbours).
3. **An earlier sentence of mine claimed too much** and was corrected before any F5 run: that
   the fit had found the slope "to three figures". The match is at the *mean* occupancy; cell by
   cell the tie term's slope varies by ±25 %. The registration carries a dated clarification.
4. ⚠️ **Two implementations of one standard agreeing says nothing about radios** (G4).

**Why the residual of F54 was ordered by frame rate.** It was not the frame rate. The closed
form's error is ordered by frame *length*: the time counters take to run down is a larger share
of a short frame, and the short frames were the ones sent 50 times a second.

## F59 — the receiver-CPU ceiling charges cryptography only; the prototype's decoder costs several times more (2026-10-08)

**How it was found.** Preparing the bench session, `micro --lean` timed the lean receiver as it
runs. On the development machine, under load (so indicative only): about 0.9 ms to receive one
four-record frame, of which the Ed25519 verification is about 0.1 ms.

**What it changes.** `N_cpu = 1 + ⌊1/((Λ/b)·k·t_v + Λ·t_h)⌋` (docs/02 §6c) counts verification
and hashing. It never counted decoding the frame and rebuilding its records, which in the
prototype is interpreted Python and is the larger part. The paper said the design "uses 42 % of
a core at N_max, so the channel binds first". For a compiled receiver that may be true; for the
prototype on one Pi core it is not: at the desktop's ratio, a receiver would fall behind at a
few tens of neighbours, not 124.

**What was done.** The paper's CPU column is now labelled as verification and hashing; the
receiver-CPU paragraph and the limitations say that decoding is not charged and that these are
ceilings for a compiled receiver; thesis ch. 8 has a remark with the indicative ratio. The Pi
figure is step 1 of `hw/BENCH_SESSION.md` (G9), with its expected range written beforehand.

**Why three audits missed it.** Each checked that the formula was evaluated correctly with the
measured timings. None asked what the formula left out, because the quantity it computes —
signatures per second — was the one the review had asked about. Same class as C7: every part
was right, and the composite (a receiver that runs) had never been timed.

## F60 — records at the operating rate, and the regularity of a real autopilot's stream, from PX4 in simulation (2026-10-08)

**Why.** Two limitations the paper stated: nothing was measured at 50 Hz (the public logs stop
at 5 Hz, F52), and how regular a real autopilot's stream is was unknown (the capacities assume
a send time redrawn each period, F51). Mohamed chose PX4 software-in-the-loop for both.

**What was done.** PX4 v1.17.0, built for `px4_sitl`, flown in its built-in simulator
(`sihsim_quadx`) on a mission fixed beforehand; the logger writing position every 20 ms; the log
through the same code as the public logs; the companion-computer MAVLink stream received with a
timestamp per message. Ranges for seven quantities were committed before the flight
(`dbe4ee9`). Verified at source while building: `MAVLINK_MODE_ONBOARD` streams
`GLOBAL_POSITION_INT` at 50 Hz in that release (`mavlink_main.cpp`).

**Sizes — held.** 14,317 in-flight records at 20 ms. **Every delta record is 9 B**, the floor,
at up to 10 m/s. Keyframe 20.9 B (generator 24.0). The design costs **42.47 B per record
against the generator's 43.25**: the generator is 1.8 % pessimistic at the operating rate. No
reported number moves.

**Two predictions did not hold as written.**
1. Resampled at 0.2 s the flight gives 10.64 B per delta against a predicted 10.0–10.6 (the
   range of the six real multicopter logs). By phase: 10.0 hovering, 11.0–11.2 on the squares.
   The real logs are mostly hover; this flight is two-thirds translation. Read after the fact;
   recorded as a miss of 0.04 B.
2. The registered timing statistic — the standard deviation of receive intervals — came out at
   54 ms **because the measuring host's wall clock was stepped back eight times by about 2.3 s
   during the flight** and ran about 6 % fast in between. It is recorded as *not scored*.

**Timing — what can be said.** Period 20.00 ms on the autopilot's clock. Central 68 % of
intervals within **±0.37 ms**, the same in the flight and in a second capture on a monotonic
clock; standard deviation 1.2–1.3 ms, dominated by the 1 % of messages more than 4 ms late on a
loaded desktop. (The timestamps *inside* consecutive messages alternate 16 and 24 ms: the
estimator publishes every 8 ms and a 20 ms stream takes the latest sample. That is sample age,
not send time.)

**What it means for the capacity results.** A PX4 stream is nearer to strictly periodic senders
than to the redrawn source. The mean delivery — what every capacity is read from — is the same
under both (F51, F61). The spread between runs is not: the reported intervals are the redrawn
source's and are the tightest case. A jitter of 0.4 ms is a hundred times the 4 µs within which
frozen senders collide every period, so the pathological runs of F51 do not arise.

⚠️ One autopilot, one airframe, in simulation, on a loaded desktop; no radio, no serial link.
The commanded 12 m/s was not reached (9.1 m/s mean on the fast square).

**Lesson.** A timing measurement was given one clock, and it was the clock an operating system
is allowed to step. The recorder now reads a monotonic clock as well; the analysis reports an
interquantile spread beside the standard deviation.

## F61 — the difference between the two traffic sources did not replicate; and an explanation I registered with it was wrong (2026-10-08)

**The open item** (G6b). Over seeds 1–30 the redrawn source delivered 0.0031 more on average
than the strictly periodic one (z = 2.2), and all six crossings read 1–9 % lower under the
periodic source. Noticed in the data, not predicted; no mechanism known.

**The test** (follow-up F4, registered in `a65ad6c`). The same fourteen points on seeds never
used — sixty for the periodic source, which carries the noise, thirty for the redrawn — with
the statistic and the reading of each outcome fixed first. 1,260 runs.

**Outcome.** D = **+0.00043 ± 0.00086, z = 0.50**. Five of fourteen differences positive,
against ten before. By the registered reading, the first result was sampling and the item is
closed. Two sources with uniform phases have the same mean delivery.

**The second claim was refuted.** I had registered an explanation for the lower crossings: that
the first-failure rule reads low on a noisier curve. Checked by resampling the periodic source's
scatter around a common mean (`analysis/crossing_rule_check.py`,
`results/raw/crossing_rule_check.csv`): the rule's **median sits on the true crossing** in all
six cells. Noise widens a crossing read from thirty periodic runs to 4–13 %; it does not shift
it. The six low crossings were one fluctuation counted six times — the same thirty seeds.

**What changed.**
* The paper no longer says capacities read from strictly periodic senders "are 1–9 % lower". It
  says what the data support: the same mean delivery, and a spread between runs 6–23 times
  wider.
* Thesis ch. 8 keeps the first observation, adds the test, and withdraws the statement.
* `OPEN_ITEMS` G6b closed. G6a (the rate-offset source's spread) is unchanged.

**Why this is worth a finding.** It is the fourth registered prediction of the capacity study to
be scored and the third to hold — but the lesson is in the one that did not. An explanation
that sounds right, written into a registration, was false; it was caught because the
registration said how it would be checked. In October the same kind of sentence went into a
commit *without* a check and stood for a day.

## F62 — the derivation's six predictions held: capacities, and how they move, follow from the access rule (2026-10-08)

**The test** (follow-up F5, registered in `9e9c096`). F58's event model had been completed
beside one of the configurations it was compared with, so its agreement with the eighteen was
not evidence. It was asked for six crossings where no run had ever been made — the contention
window doubled, and the 2 % and 10 % loss levels, each for a per-record and a batched
configuration — and those were committed with a ±3 % band. Then 1,080 ns-3 runs.

**Outcome.** All six inside; the worst 1.73 %.

| case | model | ns-3 | |
|---|---|---|---|
| per-record frame, window doubled | 39.09 | 39.18 | +0.23 % |
| design frame, window doubled | 139.03 | 139.61 | +0.42 % |
| per-record frame, 10 % loss | 46.77 | 47.36 | +1.26 % |
| design frame, 10 % loss | 165.30 | 166.79 | +0.90 % |
| per-record frame, 2 % loss | 22.49 | 22.40 | −0.39 % |
| design frame, 2 % loss | 79.65 | 78.27 | −1.73 % |

**Why these conditions.** They are where the three readings of the same data disagree. With the
window doubled the fitted line (read as slope = 1/W) says 53 neighbours, the closed form 43,
the event model 39; ns-3 says 39.2. At 10 % loss the line says 68, at 2 % it says 14; ns-3 says
47 and 22.

**What follows.**
* The reported capacities are not an artefact of one simulator's internals, and not a fit: a
  second implementation that knows only the standard's constants and one detection time lands
  on them *and on how they move*.
* **Doubling the contention window buys 11–12 %, not a doubling.** A longer countdown keeps
  more stations waiting together. That is a design statement the fitted line could not make.
* The airtime line stays in the paper as what it is — the tangent at the 5 % level — and the
  paper now says why it has the slope it has.

⚠️ **The scenario was rebuilt for this** (`--cwMin`, absent by default). Before any new run,
nine stored runs of every kind were repeated with the new binary and reproduced bit for bit,
and `--cwMin=15` returned what no option returns. A rebuilt simulator is a different
instrument until that has been shown.

⚠️ **Scope.** One collision domain, one PHY rate, static nodes, no capture, and two
implementations of the same standard. The remaining gap is to radios (G4), not to theory.

---

## F63 — the built paper, read whole as an examiner would: twelve defects of presentation (2026-10-08)

*Mohamed: "audit the paper and the thesis and make sure they are strong and complete". Both were
read from the built PDFs, start to finish, against the kinds of comment the supervisor's review
had made. This entry is the paper; F64–F67 are the thesis.*

No result of the paper moved. What was found:

| # | defect | fix |
|---|---|---|
| 1 | **Four references printed with no identifier** — arXiv preprints rendered as "title, year" (IEEEtran ignores `eprint`) | `howpublished = {arXiv:…}` on every arXiv entry; seven entries in the shared bibliography |
| 2 | **Table V did not add up:** worst row, total 83.8 ms and margin 16.3 ms of a 100 ms budget. The artifact stores 83.750 and 16.250; each was rounded up | the margin is printed as the budget less the *printed* total (16.2) |
| 3 | **The generator's records are 50 ms apart and the operating point is 20 ms**, said in two places and explained in none | one sentence in Method; a `step_ms` parameter on the generator (default stream bit-identical, digest pinned) and a test that every lean delta is 9 B at 20 ms as at 50 ms |
| 4 | **"N neighbours" for N nodes.** The simulation's N is the number of nodes in the collision domain, each hearing N−1; the abstract said "from 124 neighbours" and the CPU ceiling "296 neighbours" (it is 295) | a neighbourhood of N nodes is defined once; counts say "nodes" |
| 5 | "a 218 B payload every 36 s (0.165 records/s)" — six records in 36 s is 0.167 | the period is printed as 36.4 s |
| 6 | Table I caption: "(earlier in a flight in parentheses)", but the sender identifier shrinks in the parentheses too | "(sender 0, first frame of a flight, in parentheses)" |
| 7 | The conclusion said "eight of twelve LoRaWAN data rates" without the band | "of the twelve EU863-870" |
| 8 | "0.943 … (measured: 0.947 [0.941, 0.952]) — below the target": the interval contains 0.95 | the *expectation* is below the target; the measurement agrees with the expectation |
| 9 | "occupancy ρ = N f T" where the derivation uses the other N−1 stations | "≈" |
| 10 | **No prior work was cited for the loss mechanism** of "Why the crossing is there" | F65 |
| 11 | **The nearest standard was absent** from related work | RFC 9575 (DRIP), one sentence: it pages a 64-octet signature over 25-octet frames with a parity page — the spreading and recovery the scope excludes |
| 12 | PX4 source cited without a release | "release v1.17.0" |

⚠️ **Left to Mohamed:** the affiliation and the supervisor's name are placeholders; a journal of
the Elsevier kind will want the AI tool *named* in the declaration; the data-availability
statement should give a tag (and, at submission, a DOI).

## F64 — the built thesis: statements that were wrong, and statements that had gone stale (2026-10-08)

**Wrong.**

* **T2a's boundary was computed with a 40 B header and printed beside "H_f = 44".** 232.7 B is
  (1500 − 40 − 64)/6; with the measured header it is 232.0. The low-rate figure, "29.7 B at
  M = 242", corresponds to no parameters of the thesis: it is 22.3 B. Neither changes a
  conclusion — every encoding is on the same side of both — but both were typed, and no test
  held them. They are held now (`TestTheBindingConstraintFigures`).
* **"Λ_i D_max = 5, hence b = 4"** was never explained. The fill-time ceiling is 5; five records
  fill in exactly D_max and leave nothing for the channel, so the search admits 4. One paragraph
  in ch. 4, and ch. 3 now says so where it first uses the number.
* **"Any batching at all needs Λ_i ≥ 1/D_max"** — it needs more than 2/D_max. At 100 ms that is
  more than 20 Hz, not 10 (`operating_region.csv`: b = 1 at 10 and 20 Hz, b = 2 at 21).
* **Theorem "robustness to correlated loss": "with equality only at n = 1".** False for a
  process that loses the n frames together or not at all. Restated; and "independence is the
  worst case for D" is now said of bursty processes, of which it is true.
* **"At M = 576 and M = 1500 freshness binds"** — at 576 B JSON is limited by the frame
  (`e2_batching.csv`).
* **"Every reported size is the length of an emitted frame"** (contribution 4, and §3.6): false
  for the first-format rows and for lean row 7, which the tables themselves mark.

**Stale** — true when written, contradicted by a later chapter of the same thesis.

* ch. 12 limitations: "the keyframe interval is fixed and unoptimised" (ch. 7 varies it);
  "checked against nothing at the 50 Hz of the operating point" (ch. 7 reports the simulated
  flight). Future work: "the delta record at 20 ms rests on the generator alone"; "the freshness
  constraint omits the dominant delay term at high load" (Table 8.6 measures it at under a
  millisecond on average).
* ch. 11: the difference between the two traffic sources "is not yet explained" (ch. 8 and the
  same chapter, two pages on: it did not replicate).
* ch. 3: "K is fixed and not optimised", of a format that makes it a parameter.
* ch. 9: the broadcast model as "the load-bearing input to the capacity envelope".

**Cited and nowhere reported.** The conclusions said mobility "was tested and found null". No
chapter contained the test. It is now §10.4.6, from `lora_mobility.csv` (F37), with every figure
of its table held by a test.

**Why the paper's gates did not catch these.** The thesis's corrected results are macros; what
it types was held only where someone had thought to write a guard. A chapter that is corrected
does not correct the chapters that summarise it — the same class as C6, inside one document.

## F65 — the derivation of F58 had prior work, and nobody had looked (2026-10-08)

The paper and the thesis presented the two loss mechanisms of `docs/02` §6g with no citation.
A search made for the audit found Cao, Yin, Hu and Zhang (arXiv:2102.07023, 2021): a
fixed-point model of *periodic* IEEE 802.11p broadcast in a fully connected network with a
perfect physical layer, in which a packet that finds the medium idle is sent at once, one that
finds it busy backs off in a fixed window, and collisions arise only among packets that backed
off. **That is the first mechanism, in this setting.** Read in full; held locally.

What it does not have: the detection window, which is 15–49 % of the loss at our crossings; a
comparison with a packet-level simulator (theirs is a Monte Carlo simulation of the same
assumptions); predictions registered in advance. What we do not have: an evaluation of their
fixed point at our configurations — it uses the mean number of packets in a collision, for which
the paper gives no expression, so it could not be implemented without a guess.

Both documents now say whose analysis the first mechanism is and what is added.

⚠️ **This is F9 again.** F9 cost the project a novelty claim in July because the broadcast
model had been rediscovered without a search, and the rule written then was to search before
deriving. On 2026-10-08 the derivation was written, registered, tested and put into the paper
in one day, and the search was not made. **A rule that depends on remembering it is not a
rule.** ⚠️ Not obtained: the earlier analyses that paper cites, and Ma, Chen and Refai (2009) by
the authors of the broadcast model, who name non-saturated traffic as future work in the 2008
paper we hold. The publisher's site refuses scripted access. Open item G23.

## F66 — the energy figures: ratios are sound, absolute values were never calibrated (2026-10-08)

Writing the uncertainty budget the thesis had listed as "to add" meant looking for the
calibration that `hw/RIG.md` and `hw/SETUP.md` prescribe before any measurement. **No
calibration against a reference load is on file** — not in a result header, not in the logbook.

| source | effect |
|---|---|
| sensor gain (shunt, converter) | unquantified; **cancels in every ratio**, including meter-against-model, because the model's power constant was measured with the same sensor |
| sensor offset | cancels in P_load − P_idle |
| idle drift between the paired windows | 5–9 mW across a session, about 1 % of the difference |
| repeatability, five repetitions | half-range 0.6 % and 1.1 % |

So the 51 % saving and the 7.5–12.3 % gap between meter and model stand, the gap being several
times its uncertainty. The values in microjoules are accurate to the sensor's factory tolerance
and no better, and the thesis now says that. Open item G22; step 0 of the bench session.

## F67 — the thesis as a document: what was missing, what was added, what still is (2026-10-08)

The thesis built to 100 pages with 21 red markers. Eleven were "STATUS: DRAFTED" boxes at the
head of chapters; seven were things to add; three are the candidate's.

**Added** (117 pages, 52 references, no layout warning — there had been 17 tables or lines
running past the margin, two of them clipped):

* ch. 5: a figure of the packages, drawn from the imports; **one lean frame, byte by byte**,
  cut from an emitted frame by `analysis/worked_frame.py`; what the receiver does to a frame and
  its eight outcomes; the layers of tests.
* ch. 6: the telemetry generator; how a capacity is read; primitive timings; the energy rig,
  the model it is compared with, and the uncertainty of F66.
* ch. 8: the scheme crossover with its numbers — the answer to RQ3, which had none.
* ch. 10: mobility (F64).
* ch. 11: how citations are checked (moved out of the background chapter, where it led);
  where the chapter sits in the literature on simulation credibility.
* ch. 12: the five research questions, answered one by one.
* Appendix A, reproducing the results; **Appendix B, every prediction registered before its
  data**: thirteen, with commit, prediction and outcome — three failed, one refuted, one not
  scored, one met by a criterion that could not fail.
* Front matter: a nomenclature that no longer points at a repository file; abbreviations.
* The name AUTHBC is defined (it was not — the review's point 6.1, again, in the thesis).

**Still missing, and not something an agent can supply.**

* Degree, department, declaration, the statement on generative AI, acknowledgements.
* ⚠️ **Two gaps of reading remain in ch. 2**, now stated in ordinary prose and not in red: the
  four aggregate-signature schemes are known through one paper's table, and no general FANET
  survey is held beyond the swarm-communication review. Fifty-two references is still few for a
  thesis; every one was read.
* Kurkowski et al. 2005 is cited in the methods paper through another paper and is not cited in
  the thesis.
* Superseded figures (the first-reported configuration, the old envelope, the first per-frame
  chaining figure) are in the results chapters with captions that say so. Whether they belong
  in an appendix is a choice of style for Mohamed and his supervisor.

---

## F68 — "the cost of n messages is n times the cost of one" was true of one link only (2026-10-09)

*Mohamed: "solve all the issues and contradictions". One of the open items was that four
aggregate-signature schemes were known only through another paper's table. One of the four was
obtainable (Wang et al., IEEE Access 2022) and was read; reading it corrected a claim.*

Both documents said of the certificateless aggregate schemes that the cost of n messages is n
times the cost of one, and that aggregation "compresses the verifier's work, not the wire".
In Wang et al. a vehicle signs, a roadside unit aggregates and a traffic management centre
verifies; a single signature is three 128 B group elements and a 4 B timestamp, **388 B**, and
the aggregate of n is 3 × 128 + 4n, **784 B for a hundred**. So:

| link | what it carries for n messages |
|---|---|
| each signer to the aggregator | n full messages, each with its own identity, key and signature components — the 583–859 B per message of Li et al.'s table |
| the aggregator onward | one compact aggregate |

The claim holds on the first link and not on the second. It was written from a table that
counts the first, and stated as if it covered both. The paper and the thesis now say which
link each mechanism acts on — which is the thesis's own distinction between placements B
(a sender batches its own records) and C (an intermediary aggregates across senders). A FANET
in which each node broadcasts its own state has the first link and no aggregator on it, so the
comparison the paper draws is unchanged; the sentence that stated it was too wide.

⚠️ Li et al.'s 859 B for this scheme is *their* accounting of a whole message with a 67 B
payload. Wang et al. do not state that number. The paper's table footnote now says "total per
message as reported in" and no longer says the schemes were not read at source without saying
which.

## F69 — one period of jitter, as the driver passed it, could exceed one period (2026-10-09)

The ns-3 scenario refuses a send jitter above one period, comparing `txJitterMs * 1e-3` with
`1.0 / framesPerSec`. The driver passed 1000/fps. At 116 frames per second the two sides round
differently and the jitter exceeds the period by one unit in the last place: ns-3 aborted with
SIGABRT on the first run of a cross-check. No stored result is affected — the guard stops a
run, it does not alter one, and every rate used before passes it unchanged (a test holds that
for each registered cell). `run_nmax_direct.one_period_ms` now steps the value down until the
guard accepts it.

*Why it had never happened:* 5, 12.5, 20, 50 and 50.5 frames per second all pass by chance of
representation. The first rate chosen for another reason found it.

## F70 — contention on radios: registered, cross-checked, and not runnable from here (2026-10-09)

Every capacity is simulated (G4). No board and no meter was reachable on 2026-10-09, so the
measurement could not be made. What could be done was to leave nothing but the measurement:

* **The experiment is registered** in its own commit, `456a4e7`, with no data:
  `predictions/CONTENTION_HW_EXPECTATIONS.md`. N boards in one ad-hoc cell, every one sending and
  receiving, one 1400 B frame per period at a redrawn instant, three loads. Twelve predictions
  from the access-rule model for two to five boards.
* **The two-board case is the sharp one.** The only receiver is the other transmitter, so no
  third radio can capture one of two colliding frames: it tests the access rule and nothing
  else. Band 0.6–1.4 times the model's loss; 0.3–1.4 with more boards.
* **The model was cross-checked where it had never been run.** It had been compared with ns-3
  at 28 nodes and above. At three to five nodes the two agree within 5 %. ⚠️ **At two nodes the
  model is 9–18 % above ns-3** — a small bias of the event model at the smallest network. It is
  inside the registered band and is stated in the registration.
* **The kit:** `bcast_tx.py --redraw`, `bcast_rx.py` counting per sender,
  `run_adhoc_contention.sh` (the proven sweep script with every node doing both jobs; ⚠️ not
  run on hardware, it has a probe mode), `analysis/contention_hw.py` to predict, print the
  commands, reduce and score.

Why redrawn send instants on hardware too: two boards' clocks differ by parts per million, so
strictly periodic senders would hold nearly one relative phase for a whole 25 s window — F51,
on a bench.

## F71 — what "solve all the issues" closed, and what it could not (2026-10-09)

| item from the audit of 2026-10-08 | state |
|---|---|
| superseded figures among the current results | **closed** — thesis Appendix C holds the three figures and the old envelope table, with what was wrong with each; the chapters point to it |
| no general FANET survey held (G24) | **closed** — Gupta, Jain & Vaszkun (IEEE COMST 2016) read in the parts that bear on this work and cited in ch. 2; the register says which parts |
| four aggregate-signature schemes known through one table (G24) | **one of four read at source** (F68). Two more are open access and their publishers refuse scripted download; one is closed access |
| older analyses of non-saturated broadcast (G23) | **not obtained.** Ma, Chen & Refai 2009 is CC BY but served only behind a script challenge by its publisher and by the public aggregator; two others are closed access. Not worked around |
| Kurkowski et al. 2005 (G8) | **not obtained** — closed access, no open copy indexed |
| worked examples for the theory chapter | **closed** — T2 and T4, each a row of an artifact, held by tests |
| contention on radios (G4) | **prepared, not measured** (F70) |
| sensor calibration (G22); lean codec and receiver timing on the board (G9) | **not done** — need the boards and the meter |
| 52 references | 54, every one read at source |

⚠️ What is left needs either a browser (four papers) or the boards switched on and reachable.

## F72 — five papers that needed a browser: what each said when read (2026-10-09)

F71 ended with four papers that no script could fetch. Mohamed downloaded five; each was read
before anything was written from it. They are on his machine and are not redistributed
(`docs/literature/HELD_LOCALLY.csv`, 19 rows).

| paper | what was claimed of it before | what it says | what changed |
|---|---|---|---|
| Ma, Chen & Refai, EURASIP JWCN 2009 | not cited — not obtained (F65, G23) | Non-saturated safety broadcast: random arrivals, a queue per vehicle, hidden terminals, fading, mobility; checked against the authors' own event simulation. **It has the loss by simultaneous transmission. It has no term for a transmission that cannot yet be sensed** | credited beside Cao et al. 2021 for the first mechanism, in the paper and in thesis ch. 2 and ch. 8. The second mechanism is still, as far as was found, ours |
| Kurkowski, Camp & Colagrosso, MC2R 2005 | quoted through Cavalcanti et al. 2018 (G8) | 151 papers, 114 with simulation; 0 of 114 with code available; 98 of 112 with plots show no confidence intervals (87.5 %); "less than 15 %" repeatable | cited directly in the methods paper and in thesis ch. 2 and ch. 11. **The two figures quoted through Cavalcanti et al. were the survey's own** |
| Cahyadi, Su, Yang & Hwang, IJDSN 2022 | 583 B per message, from Li et al.'s table | states 583 B for one message and **583n for n** itself | the linearity in n is now the authors' statement, not our reading of a table |
| Xu, He, Kumar & Choo, SCN 2020 | 596 B per message, from Li et al.'s table | evaluates computation; **states no size in bytes** | the thesis says the figure is Li et al.'s count |
| Liang & Liu, IEEE Systems Journal 2023 | 735 B per message, from Li et al.'s table | 128 B group elements, as Wang et al.; its table of sizes did not survive text extraction | the figure stays Li et al.'s and the thesis says so |

Nothing read here overturned a claim. Two things became firmer: the credit for the tie
mechanism has two independent sources, and the linear cost of aggregate schemes on the sender's
link is stated by one of the schemes' own authors.

⚠️ **Read in part, and the register says which part** for the three aggregate-signature papers:
their comparison of communication cost and the roles of the parties; not their algebra or their
security proofs. That is what this work quotes them for.

G8 and G24 are closed. G23 is mostly closed: Hassan, Vu & Sakurai (IEEE TVT 2011) and Chen,
Refai & Ma (GLOBECOM 2007) are closed access and still not held; the thesis says so.

## F73 — contention on two radios: the registered prediction held at two loads and failed at the third (2026-10-09)

The experiment of F70 was run the day it was registered (`456a4e7`): two Raspberry Pi 4, one
ad-hoc cell on channel 36, each board sending one 1400 B broadcast per period at a redrawn
instant and counting the other's. A one-window probe first; then twelve windows, all usable
(nothing dropped before the air, every sender at its rate, none late, no receiver-buffer loss).

| frames/s per board | occupancy | measured | predicted | registered band | |
|---|---|---|---|---|---|
| 124 | 0.50 | 0.293 % | 0.293 % | 0.185–0.401 % | inside, 1.00× |
| 174 | 0.70 | 0.513 % | 0.641 % | 0.394–0.888 % | inside, 0.80× |
| 211 | 0.85 | 0.641 % | 1.397 % | 0.848–1.947 % | **outside, 0.46×** |

**The load-bearing prediction failed at the highest load, on the side of fewer losses.** Loss
rises with load, as predicted. The two directions lose nearly the same number of frames in
every window — 30 and 34, 79 and 78, 112 and 126 over the three loads — which is what a
collision between two half-duplex radios does, and what a lossy link does not.

The same session was run twice more that night (F75), once with a vendor mode switched off and
once as a plain repeat. ⚠️ **The three sessions agree with one another better than I had
assumed they would, and worse than independent losses would:** the standard deviation between
windows at the highest load is 0.20 percentage points where frames lost in independent pairs
would give 0.13. Pooled, twelve windows per load (`results/hw/channel/contention_2nodes*.csv`):

| occupancy | measured, 36 windows in all | over the model | over ns-3 |
|---|---|---|---|
| 0.50 | 0.330 % (±0.046) | 1.13 | 1.34 |
| 0.70 | 0.504 % (±0.066) | 0.79 | 0.93 |
| 0.85 | 0.778 % (±0.130) | **0.56** | **0.61** |

(± is 2.2 standard errors of the mean of twelve windows.) **The radios' loss rises more slowly
with load than either simulation's:** above them where the medium is half full, 40 % below them
where it is 85 % full. One board (pi-A) had been re-installed with a newer operating system
since August; the radio firmware is the same on both (BCM4345/6, 7.45.265).

What the control showed: with one sender at 100 frames/s, 17 600 of 17 600 frames were
delivered (17 596 in August). Link loss is not the cause.

⚠️ **A weakness of the design, seen only afterwards.** Two boards can fill the medium only if
each sends often: at occupancy 0.85 each board sends a frame every 4.7 ms and its frame lasts
2 ms, so a board frequently holds two frames of its own. How a radio sends *its own* queued
frames then matters as much as how two radios contend. At the paper's operating point —
124 stations, 12.5 frames/s each — a station almost never holds two. The two-board experiment
below saturation therefore mixes two things, of which the capacities depend on one. F76
separates them. *(Corrected 2026-11-03, F115: it constrains them and does not separate them.
In saturation every station holds a queue, so the radio's own-queue rule acts there too.)*

## F74 — August's "airtime within 0.36 %" was two errors that cancelled (2026-10-09)

**Retracted:** "the airtime of a 1400 B broadcast frame measures 1.995 ms against a predicted
1.988 ms (0.36 %)", in the paper, in thesis ch. 9 and ch. 12, and in
`results/hw/channel/RESULTS.md` since August.

* **The measured figure was the sender's, not the air's.** 1.995 ms is the reciprocal of the
  rate at which `sendto` accepted frames. That rate counts the frames still queued in the
  kernel and the firmware when the sender stops. The receiver's own clock — the sequence
  numbers it spans, over the time from the first frame heard to the last — gives **2.019 ms**
  per frame in August's own files (2018.6 and 2019.1 µs) and in today's control (2018.9 µs).
* **The predicted figure left out the headers and assumed the standard's backoff.** It was
  20 µs of preamble, 34 µs of DIFS, 67.5 µs of mean backoff and 1400 B at 6 Mb/s. The frame on
  air is 1464 B with its IP, UDP, LLC and MAC headers and its check sequence: **1976 µs**, as
  the channel model itself computes. With DIFS and the mean backoff the standard's cycle is
  **2077.5 µs**.

Two errors of 1.2 % and 4.3 % in opposite senses left 0.36 %. `analysis/frame_spacing_hw.py`
now computes the spacing from the receiver's side; `tests/test_frame_spacing_hw.py` holds
both the corrected figure and the size of the old error.

**What is true instead.** One saturated sender on this chip spaces its frames by 2.019 ms with
the driver's settings and by 2.050 ms with the vendor's frame-burst mode off. The standard
gives 2.078 ms. The frame's own duration is not measured separately by any of this; what the
measurement bounds is the gap between frames — about 43 µs and 74 µs, where the standard's
rule gives 101.5 µs on average. **This radio does not keep the standard's rule between its own
consecutive frames, in either state.**

How it went unseen for two months: the comparison was made once, against a prediction written
the same day, and a 0.36 % agreement does not invite a second look. It is the third way a
plausible wrong number has entered this project — after small samples (F-pattern of the audit)
and an unverified constant: **two errors of opposite sign.** The check that would have caught
it is the one Law 6 asks for and I did not do: derive the predicted value a second way. The
channel model's own function, already in the repository, gives 2.010 ms without backoff.

Prior work, found by searching *after* the anomaly and before writing this: Bianchi, Di
Stefano, Giaconia, Scalia, Terrazzino & Tinnirello, *Experimental assessment of the backoff
behavior of commercial IEEE 802.11b network cards*, INFOCOM 2007. They measured this quantity
on six cards, with an instrument built for it, and found that none of the six kept to the
standard. It is cited where the thesis reports the spacing.

## F75 — frame burst: a follow-up in which all four predictions failed, and a repeat that prevented a false claim (2026-10-09)

Looking for why F73's highest load fell short: the Linux driver sets the chip's frame-burst
mode on whenever it configures it (`brcmf_config_dongle`, kernel commit `a3bdc6d` of
2018-12-13, "enable frameburst mode in default firmware setting"). Read from the firmware of
both boards: 1. A radio that sends its queued frames one behind another without contending
again would explain a model that is right at low load and too high at high load.

Registered before any run with it off (`06f1bfa`,
`predictions/CONTENTION_HW_FRAMEBURST_EXPECTATIONS.md`), with a switch for it
(`hw/channel/frameburst.sh`) whose reported value is logged before and after every session:

| | prediction | measured | |
|---|---|---|---|
| P1 | one saturated sender, frame burst off: 2.070–2.095 ms per frame | 2.050 ms | **failed** |
| P2 | two boards, off: the original bands | 0.321 %, 0.516 %, **0.837 %** (band from 0.848 %) | held, held, **failed** by 0.011 |
| P3 | the repeat with it on agrees with the first run | 0.376 %, 0.483 %, **0.856 %** (band to 0.81 %) | held, held, **failed** |
| P4 | at the highest load, off loses at least 1.5 times what on loses | 1.31 times against the first run; 0.98 against the repeat | **failed** |

**Frame burst is real and changes one sender's spacing (2.019 → 2.050 ms). It has no
demonstrated effect on the loss between two boards.** After the run with it off I was ready to
write that it explained a third of the gap: 0.64 % had become 0.84 %. The repeat with it on,
registered for exactly this purpose, gave 0.86 %. The difference I would have reported was the
scatter between sessions.

⚠️ The lesson is F-pattern again, at one remove: I had sized the repeat's band on losses being
independent pairs, and they scatter more than that. P3's failure is a failure of my estimate of
the noise, and it is the reason the pooled table of F73 quotes the scatter it found.

## F76 — two saturated senders: the standard's rule, within 6 % (2026-10-09)

F73 mixes two things: how two radios contend, and how one radio sends its own queued frames.
The second is not the standard's on this chip (F74). The case that isolates the first is the
one every textbook starts from: both stations always have a frame. Registered before its runs
(`9a85afa`, `predictions/CONTENTION_HW_SATURATED_EXPECTATIONS.md`): each board offered 400 frames/s,
800 where the medium carries about 490; four windows with frame burst off, four with it on.
Frames on air are read at the receiver, from the sequence numbers it spans.

| | the standard's rule | frame burst off | frame burst on |
|---|---|---|---|
| frames on air that are lost | **11.8 %** (two stations, window 16: each attempts in a slot with probability 2/17); 11.9 % in the event model | **12.40 %** (8 values, sd 0.70) | **12.14 %** (8 values, sd 0.42) |
| frames/s on air, per sender | 260 | 262.7 | 264.8 |
| largest difference between the two senders | none | 2.4 % | 5.4 % |

**S-P1 held: 12.4 % in a band of 7.1–16.5 %, 5.4 % above the figure itself** (3.2 % above with
frame burst on). S-P3 held.
S-P2 (on loses less than off) holds in sign and is inside the scatter: no effect of frame burst
here either.

⚠️ **I had written, in the registration, that I thought about 7 % the likelier outcome** —
that the shortfall of F73 belonged to the contention. It does not. The registered reading of
this outcome stands: *in contention this radio follows the standard; the shortfall at occupancy
0.85 comes from how a radio sends its own queued frames.*

> **Corrected 2026-11-03 (F115).** This reading assumed that an own-queue rule "never changes what
> happens when two radios contend frame by frame". In saturation every station always holds a
> queue, so the rule acts at every frame there too. The saturated runs therefore constrain the
> own-queue rule; they do not isolate the contention from it. G27 tested five rules from
> measurements of commercial cards against both measurements. With frame burst on, **none**
> reproduces the single sender's spacing and the saturated result together. With it off, one
> does, and it misses the loss below saturation. The reading above has lost the support it
> claimed. The cause of F73's shortfall is not established.

**This is the first measurement in the project of the contention mechanism on hardware, and it
agrees with the rule the simulated capacities use.** What it does not do:

* It is two stations, saturated — the opposite corner from 124 stations at 12.5 frames/s.
  It locates the difference of F73; it does not measure a capacity.
* The 0.5 percentage points above the standard are of the size a single saturated sender
  already loses with nobody to collide with (0.5–0.9 % of the frames its receiver spans, in the one-sender sessions). That is an
  observation and nothing was registered about it.
* Why the unsaturated loss is *above* the simulations at occupancy 0.50 is not explained.
* One chip family, one room.

What the paper may now say: with two radios the standard's contention rule was observed within
6 % where it can be isolated; below saturation the same radios depart from the simulations by
+13 % to −44 %, because they do not space their own frames as the standard does; every
capacity remains simulated. *(Corrected 2026-11-03, F115: "because" is withdrawn. The radios do
space their own frames differently, but no rule tested for that accounts for the departure.)*

## F77 — the lean codec timed on the Pi 4, batch verification, and what the boards were found to be (2026-10-09)

**The boards as found.** Two Raspberry Pi 4 were switched on for the night's work.

* **pi-A, the board every July timing came from, had been re-installed**: Debian 13 with a
  desktop, Python 3.13, no project environment, a new host key, `sudo` with a password. Its
  radio firmware is the same. It was used for the radio sessions only (the session is started
  as root through `systemd-run`; nothing was installed on it and its `sudoers` was not
  touched).
* **pi-B still holds July's reference software** (Debian 12, Python 3.12.13, `performance`
  governor) and was used for the timings. Its supply sags when it boots: the kernel logs one
  under-voltage event between 10 s and 17 s after power-up, and the firmware's flag then reads
  `0x50000` until the next boot, both of its bits being of the kind that stay set. The bench
  script's test for throttling *during* a run compares those bits before and after, so on this
  board it is blind. **Validity therefore rests on two other things, both in the repository:**
  the kernel's log, which dates the only event to the boot, 250 s before the benchmark began;
  and the same session's signature timings, which are within 0.4 % of July's on both boards.
* **The meter** was wired and reads plausibly on one channel. On pi-B's channel the voltage
  read 5.03–5.08 V early in the night and 4.6–4.96 V three hours later at a similar current,
  with the board itself reporting no under-voltage. **The sync wire from a board's GPIO17 to
  the Arduino is not connected to either board**: both pins were pulsed and the meter's window
  flag did not move. No energy was measured.

**Step 1 of the bench session — the lean sender and receiver as they run** (`authbc-pi4b`,
`results/hw/p1_lean.authbc-pi4b.csv`, 10 000 operations each):

| | written down on 8 October | measured | |
|---|---|---|---|
| sender, one four-record frame | 1.0–2.5 ms | **0.868 ms** | under the range |
| receiver, one four-record frame | 2–5 ms | **1.411 ms** | under the range |
| nodes one core decodes and verifies for, design | 15–40 neighbours | **57 nodes** | above the range |
| batch of 64 against one at a time, per signature | 0.45–0.60 | **0.46** (253 → 116 µs) | inside |

**Two ranges were missed, on the fast side, and the reason is a baseline that was wrong.** The
ranges were scaled from 0.42 ms and 0.90 ms "on a loaded x86 desktop". Run again on the same
desktop with nothing else running, the same code takes 0.121 ms and 0.229 ms
(`results/raw/p1_lean.x86-desktop.20261009.csv`; the checksums of the four operations are those
of the board's run). The baseline was three to four times too high. The other half of the
expectation — that interpreted code loses more on the board than a signature does — was right,
and by more than assumed: the board is six to seven times slower than the desktop on this code
and three times slower on an Ed25519 verification. ⚠️ Two errors again, of opposite sign; this
time they did not cancel and the miss showed.

**What it changes.** The receiver takes 5.4 times its one verification. One core of the
interpreted prototype serves **57 nodes, not the 296** that Eq. (cpu) gives for cryptography
alone, and the design's 124 nodes need 2.2 of the board's four cores. The paper said the
prototype's decoding "costs several times the verification"; it now gives the number. *The
channel binds first* is true of a compiled receiver. For the prototype on one core the
processor binds first, and the paper and thesis ch. 8 say so.

**Not done, and why:** step 0 (a reference resistor on the meter) and steps 2–3 (metering the
lean sender; re-metering one row) need the sync wire, a decision on which board is now the
device under test, and hands at the bench. Step 4 needs the smaller boards, which were not
switched on.

## F78 — the hardware side audited: July's energy figures reproduce from their raw captures; today's rig was faulty twice; six things corrected (2026-10-09)

Asked: *make sure the hardware implementation and validation is correct, uses the correct
implementation and tools, and is honest.* The sync wire had just been attached to pi-B and the
sensor confirmed as an INA219 with a 0.1 Ω shunt. What was checked, and what each check found.

**1. The published energy figures are reproducible from their raw captures — verified, and now
a test.** The paper's energy table is built from `results/hw/energy/e2e/energy_*.csv`. Those
are reductions of a capture of the meter and a manifest the board wrote. Re-running
`hw/ina219_capture.py --reduce` on the five stored pairs of July gives the five stored files
**row for row**; one repetition recomputed without the reducer agrees to nine digits. ⚠️ Until
today **no test ran any of the three energy scripts**: a change to the reducer, or a stored
file edited by hand, would have gone unseen. `tests/test_energy_reduction.py` now does.

**2. July's rig was sound, by the quantities that show a bad one.** From the raw captures:
voltage steady to 1 mV within a run; no dependence on the sync line (−1 to −4 mV); a real sag
of 67–75 mV for +150 mA, 0.45–0.49 Ω of source resistance; the chip's power register equal to
voltage × current to 0.2 mW; sixty-second windows the same by the meter's clock and the
board's to 0.02 %; firmware flag `0x0` and governor `performance` in every window of the two
reported rows.

**3. The sensor is configured for the shunt it has.** The sketch calls the library's
`setCalibration_32V_2A`, whose calibration word 4096 is `0.04096 / (100 µA × 0.1 Ω)`: it is
correct for a 0.1 Ω shunt and for no other. Each reading is one 12-bit conversion of 532 µs —
a sample, not an average — which is unbiased for a loop that runs back to back, and the thesis
now says so. ⚠️ None of this is a calibration: the gain has never been checked against a known
load (G22).

**4. Today's rig was not sound, twice, and neither fault shows in an energy run.**

* *A loose ground.* With the sync wire on pi-B, the voltage reading of pi-B's channel fell by
  0.29 V whenever the sync line was high, at unchanged current — five cycles of five, ±10 mV —
  and wandered by 50–110 mV when idle. The meter's ground and the board's were joined through
  about a kilohm. Power is voltage × current: every energy figure would have been wrong by an
  amount depending on the load. Re-seated by Mohamed; the shift is now +5 mV.
* *A weak feed.* With the ground sound, four busy cores draw 1.17 A, the supply falls to 4.73 V
  at the sensor, and 40 ms later the board has throttled itself to 0.56 A; the kernel logs the
  under-voltage at that second. With one core busy it holds 4.97 V. Three tries of three.
  **Not fixed as of this writing.**
* *Where the weakness is.* The other board, fed through the other sensor, was given the same
  four busy cores: 5.01 V at 1.07 A, no under-voltage. **The board sees 0.19 Ω through sensor 2
  and 0.47 Ω through sensor 1.** It is the sensor-1 branch — its leads, its connectors or its
  supply port — and not the board on it. ⚠️ July's captures were made on that branch and show
  the same 0.45–0.49 Ω. July's windows loaded one core and none was throttled, so the published
  figures stand; but the rig that produced them would, on this evidence, also have failed the
  four-core line of today's check, which nobody ran then.

**No energy was measured.** `hw/rig_check.py` — written today, before the second fault was
seen — requires no under-voltage in any phase, and the rig failed it. The rule was not relaxed
for a single-core measurement on the morning it first fired. ⚠️ **That is a choice with a cost,
and it is Mohamed's to revisit:** every energy window loads one core, each window is guarded on
its own by the board's log, and by every meter-side number today's rig equals July's. A rule
that asked only for a clean idle phase and a clean one-core phase would pass it. It would also
be a rule changed after seeing what it blocked. The clean way out is physical: feed the board
through the branch that holds.

**5. Six things corrected.**

| what | was | is |
|---|---|---|
| the manifest of the design row's run (`manifest_d1_reduced.json`) | the run wrote no host, interpreter or time; they were added by hand in July, and two were wrong: Python **3.11.2**, and a local time labelled UTC | Python 3.12.13 and the time in the original file's name, with a note in the file saying what was entered by hand and why it is now believed. **Evidence:** the same pipeline on pi-B under 3.12.13 runs at 98.9 % of that run's frame rate (and the control row at 99.6 %); pi-B's system Python 3.11.2 cannot import the crypto library. No measured value changed — a test compares every window with the file the run wrote |
| "the model composed from separately measured times **and powers**" (paper, thesis ch. 8) | read as an independent check of the model | the power in the model is the **median of the same metered runs**; the comparison tests the composition of the times and cannot test the power. Both documents say so |
| "the lean codec has not been timed on the board" (paper, thesis ch. 8) | stale since this morning (F77) — two sentences the pass of that morning missed | timed, 0.87 ms; not metered |
| `validate_energy_e2e.py` | described itself as running "at a fixed record rate"; had a `--no-verify` flag that could not be switched off | a tight loop, as it always was; the flag and an unused argument removed |
| the radio's power, 0.218 W (thesis ch. 6; the paper's modelled end-to-end figures) | "that of the radio while it receives", with nothing about how it was got | what `results/hw/energy/p_radio_w.md` records: the *receiving board's* added power under a saturated **unicast** stream on **2.4 GHz**, **two** repetitions (0.205 and 0.231 W) — so it includes the processor's share of receiving and the acknowledgements sent, and is applied to unacknowledged broadcast on 5 GHz. Stated in both documents; it enters only figures labelled as modelled |
| the lean sender's energy | absent: the energy table is of the first format and the text did not say what the reported design costs | printed as an estimate — time on one board × power metered on the other: **about 163 µJ per record against the table's 58**, 284 against 119 unbatched. A remark in thesis ch. 8 says no row of the thesis has both the lean format's bytes and a metered energy |

Finding F14 of July says the mismatch between manifest and reducer was "fixed at source rather
than by hand-editing the artifact". That is true of the script and of the three later runs.
The first run's manifest *was* completed by hand, and the original is kept beside it.

**6. Two tools added, so that the next session cannot repeat today.**

* `hw/rig_selftest.py` on the board and `hw/rig_check.py` on the host: a 25-second sequence —
  idle, one core, every core, each with the sync line high — and nine pass/fail limits taken
  from July's captures. `tests/test_rig_check.py` runs it on captures made up to have exactly
  one fault each. `hw/RIG.md` makes it a condition of every session.
* The window validity test now counts the kernel's under-voltage events as well as reading
  the firmware's flags. On a board whose supply dips at boot the flags are set for good and
  could not see a later dip; the count can.

**7. Checked and found sound, with nothing to change:** the timing harness (warm-up outside the
timed region, garbage collection off, a checksum that defeats elision, a monotonic clock); the
lean receiver's timing, which raises if any frame is not fully accepted, so a rejection path
cannot be what is timed; the radio kit's counting, which reads loss at the receiver and frames
on air from the sequence numbers spanned.

**Later the same morning: the rig passes.** Mohamed swapped the two boards' supplies and
sensors, which puts pi-B on the branch that holds. The check of 05:12 UTC passes every line:
1 mV of movement with the sync line, full power with every core busy (+3.49 W at 5.07 V), no
under-voltage since boot, 0.18 Ω, and one busy core adding 0.757 W where July's constant is
0.749 W. The same capture judged as the other channel fails the line that identifies the board,
as it should. (On the way: on a board just booted the script's fallback for driving the sync
pin gave up a fraction of a second before the system made the pin writable. It now waits.)
The energy runs follow, with what is expected of each written in `hw/BENCH_SESSION.md` and
committed before the first of them.

**What is still not established:** the sensor's gain (G22).

*Added the same day, after F79.* Two more things of the same kind, both in what a file says
about the machine that made it. **Every results file made on a board carried the header line
`governor=WSL, governor uncontrolled`, and `cpu=unknown`** — the development machine's note,
written by a constant, beside the true values the board's script prepends as `device_governor`
and `device_model`. The timings in those files were made under `performance`, as their
`device_` lines say; the false line is in `p1_crypto.authbc-pi4a.csv` and the files of
2026-10-09, which are left as they were made. The header now reads the governor and the board's
model where the system exposes them, and is unchanged where it does not. And the C program
behind the batch-verification figure was read: 64 distinct keys, messages and signatures,
every result checked in every repetition, a failure aborts — and a ratio of 0.46 can only come
from the batch path, since the library's fallback costs more than verifying singly.

## F79 — the lean sender metered, on a rig that had passed its check: four runs, four ranges held (2026-10-09)

The first energy measurement since July, and the first of the format the paper reports.
Expectations in `hw/BENCH_SESSION.md`, committed in `a38994f` with no run in existence. Board
`authbc-pi4b` (July's software), meter channel 2, the rig check passed 2½ minutes before the
first run (F78). Sixty-second windows, idle then loaded, the sync line high in both.
`results/hw/energy/e2e_2026-10-09/`, `results/raw/energy_runs.csv`.

| run | metered, µJ per record | registered | added power | |
|---|---|---|---|---|
| **control** — July's baseline row again (first format, CBOR, every record signed) | **116.2** [114.8, 120.7] | 113–125 | 0.737 W | held |
| lean sender, four records to a frame | **155.4** [155.1, 155.8] | 146–179 | 0.738 W | held |
| lean sender, one record to a frame | **273.1** [270.6, 276.9] | 256–313 | 0.723 W | held |
| first format, JSON, every record signed — ten repetitions | **120.9** [120.5, 122.5] | 115–127 | 0.740 W | held |

Every window clean by the firmware's flags (`0x0` throughout: this boot had no under-voltage
at all) and by the kernel's count; every idle window within 34 mW of the others in its run;
each window sixty seconds by the meter's clock as by the board's.

**What the four say.**

* **The two rigs agree.** The control is 2.2 % below July's 118.8 µJ, from the other board
  through the other sensor, and its added power 2.4 % below July's 0.755 W. Today's figures
  can stand beside July's. ⚠️ That bounds the *difference* between two sensors and two boards.
  It does not check the gain they share: same nominal shunt, same calibration word (G22).
* **The lean sender costs 2.7 times the energy per record of the first format's** —
  155.4 µJ against 58.4. The lean codec was written for the size of the frame and is slower in
  this interpreted prototype. Until today the energy table was of the first format only and
  the text did not say what the reported design costs (F78 printed an estimate that morning:
  163; the meter says 155).
* **Batching saves 43 % of the lean sender's energy**, where its timing said 43 % and the first
  format's saving is 51 %.
* **The meter is 4.4 % and 3.9 % below the script's prediction** (time of one frame × 0.749 W),
  inside the script's 10 % acceptance. Two causes, both measured: one busy core adds
  0.72–0.74 W on this board against the constant from the other; and with four records to a
  frame the metered loop runs a frame 3 % faster than the timed one (0.842 ms against
  0.868 ms), which it does not with one record (0.379 ms both).
* **The JSON row is reportable at last** (G11): ten repetitions of ten usable, where July had
  two of five. 120.9 µJ against July's 119.3 and 121.8.

**What I did wrong during it, and what it cost.** While the control was being metered I logged
in to the board several times to see how far it had got, and started a waiter that did so
every fifteen seconds. Each login costs the board processor time on another core. The
control's second repetition reads 120.7 µJ where the other four read 114.8–117.0; its load
window is the one those logins fell in. The repetition is kept — no rule written beforehand
removes it — and the median, which is what is reported, does not move with it. From the second
run on nothing was asked of the board until a run's expected end, and the five repetitions of
the next run agree within ±0.25 %. ⚠️ The same care is owed to July's captures in
retrospect: nothing in them shows such a step, and their idle windows are steady.

**Also recorded:** the manifests name the sync pin's driver as `gpiod`; on this board it was
the kernel's sysfs interface. The script wrote `gpiod` whenever any driver worked. Fixed in
the script after the runs; the files are as the runs wrote them.

**Closes:** G9 (the lean codec timed and metered), G11 (the JSON row). **Does not close:** G22
— the sensor's gain against a reference load.

## F80 — the paper read as a supervisor would read it: seven statements that contradicted the paper's own results, one security claim the code does not deliver (2026-10-09)

*Mohamed: "audit and review the paper as a supervisor and check it for any contradictions, any
non scientific tone, any unclear or hard to read or understand section to rewrite … review them
deeply on the concept and what it lacks and is it sound and publishable or not."* The whole of
`paper/main.tex` was read against `paper/numbers.tex`, the result files and the code.

### What contradicted what

| # | where | it said | what the paper's own results say | now |
|---|---|---|---|---|
| 1 | abstract | "contention is simulated" | Sec. VIII and the Limitations report contention measured between two radios | "Capacities are simulated; contention was measured on two radios only" |
| 2 | Method | sender energy metered "on the same board" | the lean rows are from a second board and sensor (the table's own caption) | says which format was metered where |
| 3 | contribution 4 | one core "keeps up with" 296 nodes | the receiver that was built serves 57; 124 nodes need 2.2 cores | both figures, and that the prototype serves fewer than the channel admits |
| 4 | Receiver CPU | "the channel binds first" | true of cryptography alone; for the prototype on one core the processor binds first (the thesis already said so) | the paragraph is split: the count by Eq. (cpu), then the receiver as built |
| 5 | contribution 3 | energy reported "for each" step of the ladder | energy is metered for two steps in each format | "sender energy with and without batching" |
| 6 | validation | the radio's closer spacing was set beside the failed prediction as if it explained it | the follow-up registered to test that explanation failed all four of its predictions (F76) | "The cause is not established", and the failed follow-up is reported |
| 7 | energy | "the lean codec is … the slower to run" | the lean sender costs 2.7 times the first format's energy per record (F79); the thesis said so, the paper did not | the ratio is in the text and in the Limitations |

Also: "the thirteen" followed a sentence that had just counted twelve (it is six fitted plus
seven predicted); the conclusion said the access rule "was observed between two radios" without
the load at which the prediction failed; the end-to-end energy model was not labelled as the
first format's; the title's "capacity envelope" was not among the listed contributions.

### The security claim (the one finding that is not wording)

Paper, thesis ch. 3 and `docs/01` said: two validly signed records for one sequence number are
kept as a pair, "which is transferable evidence because both carry the sender's signature".

`ledger/store.py` keeps `equivocations: list[tuple[Record, Record]]`. A `Record` has five
fields and none is a signature. In the lean format one signature covers a frame, and
`LeanReceiver` hands the store the records and discards the frame. **Nothing the receiver
holds can be checked by a third party — neither the pair, nor any stored record.** The frame on
air carries everything needed; the prototype does not keep it. The introduction motivates the
work by "evidence afterwards", so this matters more than its size suggests.

**Done now (wording, to match the code):** the three documents say that a record is evidence
only with its frame and that the store does not keep frames; the Limitations say what the store
holds "is not yet evidence to anyone else". `tests/test_evidence_claim.py` holds both the fact
and the wording. **Not done:** changing the receiver to keep frames. That is a change to the
timed receive path (the board's 1.41 ms was measured on today's code) and is G28, for Mohamed.

### What is narrower than it was stated

* **The exclusion count depends on the format for three of its eight rates.** Signature plus
  SHA-256 link are 96 B: the five 50/51 B rates are excluded whatever the format. At 115 B, 19 B
  remain, and the lean format's header (16 B at its floor) and the link's framing (3 B) are
  exactly 19. A hand-packed layout would leave some of those bytes for a record — fewer than the
  24.0 B this telemetry's keyframe averages, so the rates stay out of reach *for this telemetry*,
  but not "whatever the telemetry". The scope paragraph now has a fifth condition. The abstract
  and the conclusion still say "eight of twelve … cannot carry one" (G29).
* **Certificates "every fifth message" is a cadence in time in the source** (ten messages a
  second, so one certificate in 500 ms — read in the PDF, lines on "every fifth SPDU" and "every
  500 ms interval"). Charged per frame, the baseline at 50 frames/s sends one every 100 ms and
  the design one every 400 ms. At a fixed 500 ms the reviewer's arithmetic gives about 160 B
  per record for the baseline (table: 184.57) and 51.4 for the design (52.95): the column
  favours the design by about 13 % of the baseline. The paper now says which reading it uses
  and that it favours the design; the numbers are unchanged (G30).
* **Capacity was simulated for batches of one and four records only**, because both operating
  points have Λ·D_max = 5. Every simulated configuration in `ns3/run_nmax_direct.py` has b = 1
  or b = 4. The rule of Eq. (line) is therefore checked across frame size and frame rate, and
  not across batch size as such. Stated in the capacity paragraph and the Limitations (G31).
* **"Among 64 B signatures the scheme does not decide what can run" is true by construction**
  for bytes and capacity (equal sizes give equal frames) and is a statement about CPU only where
  it says anything. The ladder paragraph now says so. It remains a headline (G32).

### A check made for the review and NOT entered as a result

The paper gives the loss at the crossing as ρ²/(W(1−ρ)) + ρc/T. Solving that for ρ at 5 % with
nothing fitted and setting N = ρ/(fT) gives the eighteen simulated crossings within **8.1 %**
(median about 2 %; worst is the 565 B frame), where the fitted line gives 4.2 %. It was computed
after the data, from a scratch script, to judge whether "the slope is not a free constant" is
quantitative. It is. It is not in the paper, has no registration and no test; whether to
report it is G33.

### Tone and reading

Phrases removed: "The message is short", "in an unexpected order", "kinder", "the whole prize",
"takes the following ones with it", "a slow record of provenance", "easy to get wrong", "the
right unit", "whatever the authenticator weighs", "Asked for crossings". Paragraphs rewritten
for order: the channel simulation (scenario, then source timing and why, then the estimator),
the rule and its mechanism (each mechanism described before it is credited), the receiver's
CPU, the energy paragraph (one format at a time), the validation (simulator, then radios).
Statements made two or three times are made once: freshness-not-MTU, the generated-numbers
sentence, the stream table's sizing, the periodic source. A paragraph on relayed records sat
among the constraints and constrained nothing; it is one sentence of the Limitations. The
energy table was 11.7 pt wider than its column.

**Judgement, for the record.** Sound within the scope it states, after these corrections.
Novelty is in the accounting and in the capacity rule with its mechanism, not in batching.
The weakest points are the realism of the capacity scenario, the single batch size, a receiver
that does not keep what the paper is about, and a comparison of certificates that leans its
way. The full review was given to Mohamed in the session of 2026-10-09.

## F81 — the receiver keeps what it verified; an equivocation that hid behind a replay; three statements narrowed with their numbers (2026-10-09)

*Mohamed, on the review of F80: "go ahead for decisions 1–5". Decision 2 (other batch sizes) is
its own finding, F82. This one is the other four.*

### 1 · The receiver keeps frames (G28)

`LeanReceiver` now keeps the bytes of every accepted frame, keyed by each record it carried
(`frame_of`), and on an equivocation both frames as they arrived (`evidence`). Two functions in
`placement/session_v2.py` are what a third party runs, and neither takes a receiver:

* `verified_records(frame, pk)` — the records of a frame that decodes and verifies with the
  sender's public key and nothing else; `None` otherwise, including for a frame coded against
  a record it does not carry;
* `proves_equivocation(held, offered, pk)` — whether two such frames give one sequence number
  two different records.

The cost is storage: a frame's on-air length for every *b* records held (43.25 B per record in
the design), beside the record.

**Written test-first, and the tests found a second defect.** The receiver offered a frame's
records to the store in order and let the first refusal decide the frame. A frame that repeats
records 0 and 1 and signs a *different* record 2 was therefore refused as a **replay** at
record 0, and the equivocation at record 2 was never seen. The paper's claim (iii),
"two validly signed records for one sequence number are detected", was false for that frame.
`Store.contradicts` is now asked of every record of a verified frame before any is offered.
The test is `test_an_equivocation_behind_a_duplicate_first_record_is_still_found`; it failed
against the old receiver for the right reason before the fix.

**Re-timed on the board, against a control, with the expectation committed first**
(`hw/BENCH_SESSION.md`, commit `61a4b4f`; the receiver that keeps frames did not exist in the
repository at that commit).

| | control (old receiver, same session) | new receiver | ratio | registered |
|---|---|---|---|---|
| four records | 1.4159 ms | **1.4260 ms** | 1.0071 (+10.0 µs) | 1.00–1.02; "+3 to +12 µs" |
| one record | 0.6536 ms | **0.6582 ms** | 1.0070 (+4.6 µs) | 1.00–1.02 |

The control reproduced the morning's 1.4112 ms within 0.34 % (registered: 2 %). One core still
serves **57** nodes — by a margin of 0.18 %, which the thesis states; the figure is one
frame-time step from 56. The paper's receive times are now 1.43 and 0.66 ms (were 1.41 and
0.65) and the receiver costs 5.5 times its verification (was 5.4). The sender's times are the
morning's on purpose: its code is unchanged and the energy runs were registered against them.
`tests/test_bench_session_hw.py` holds the SHA-256 of the three source files of the receive
path as they were on the board, so that a later edit cannot leave the paper quoting a time of
code that no longer exists.

⚠️ I logged in to the board four times during the second run, a second each, to read its log.
One fell at the start of the lean timing. Medians of 10 000 frames; the sender's rows of the
same minute agree with the control within 0.15 %. Recorded, not excused.

### 2 · The certificate column, read in time as well (G30)

`design_ladder.csv` gains `bytes_per_rec_with_cert_timed`: one full certificate per 500 ms at
any frame rate, the digest in every other frame (`frame_experiments.cert_bytes_per_frame_timed`,
`cert_interval_s` in the experiment's config). Nothing else in the file changed; this was
checked cell by cell.

| lean format | bytes/record | cert. per 5 frames | cert. per 500 ms |
|---|---|---|---|
| baseline (row 5) | 145.77 | 184.57 | **159.93** |
| design (row 8) | 43.25 | 52.95 | **51.41** |
| ratio | 3.37 | 3.49 | **3.11** |

The figures are the ones the review estimated by hand before the code existed (159.9 and
51.4). Both columns are in both ladders; the text says the first favours the design and why
(at ten messages a second the two readings are one, which is why the first is a reading of the
source and not an error).

### 3 · The exclusion count, split by cause (G29) — and the scheme sentence (G32)

Abstract, contribution 2 and conclusion now read "eight … : five cannot hold the signature in
any format, three more cannot hold our frame". Generated, not typed: `exclSigCount`,
`exclFmtCount`, and `exRoomAfterCrypto` (19), with a guard that the lean header at its floor
plus the link's framing is exactly that number. The thesis has the fifth condition in ch. 10
and the split wherever the count is stated. The sentence "among 64 B elliptic-curve signatures
the scheme does not" is out of the paper's abstract; it stays once in the introduction (the
supervisor's own line) and once in the conclusion.

### 4 · A correction to F80 itself

F80 reported a "reviewer's check": the paper's loss expression, solved with nothing fitted,
within 8.1 % of the eighteen crossings, and proposed it as something the paper could add
(G33). **The repository already held the better version.** `docs/02` §6g and the registration
of F5 give the exact form, ρ·[1 − (1 − 1/W)^(ρ/(1−ρ))] + (N−1)·f·8 µs, within **5.5 %** (mean
2.3 %), and `tests/test_dcf_model_artifacts.py` holds it. The 8.1 % is the first-order
simplification the paper prints. I had read the paper and not the registration. G33 is
rewritten accordingly: if a figure is wanted in the paper, it is the 5.5 %, already tested.

## F82 — the batch as a dimension: two, three and eight records to a frame, six predictions registered, six held (2026-10-09)

*Decision 2 of Mohamed's five on the review of F80 (open item G31).*

**What was missing.** Every simulated capacity was of a frame of one record or of four, because
both operating points have Λ·D_max = 5. The capacity rule and the access-rule model had been
checked across frame size and frame rate and never across the batch — which is the variable the
paper is about.

**What was done.** Three cells registered in `64322fc` before any run, not one seed: the frame
the lean codec emits with two, three and eight records at 50 records/s. Two predictions each:
the airtime line with its slope unchanged (±6 %) and the access-rule model with nothing fitted
(±3 %). 630 runs, into a file of their own.

| records | line | model | simulated [95 %] | from the line | from the model |
|---|---|---|---|---|---|
| 2 | 66.0 | 66.6 | **66.7** [66.4, 67.0] | +1.1 % | +0.2 % |
| 3 | 96.3 | 96.0 | **96.5** [96.1, 96.8] | +0.2 % | +0.6 % |
| 8 | 225.9 | 220.6 | **222.3** [221.5, 223.2] | −1.6 % | +0.8 % |

**All six held.** Where the line and the model disagreed (2.4 % at eight records) the simulator
is three times nearer the model. A weaker expectation recorded beside the predictions had the
trend of the line's residual right and the sign of the middle cell wrong; it is reported as
that in `predictions/NMAX_DIRECT_EXPECTATIONS.md`.

**What the documents say now.** The paper: one sentence in the capacity-rule paragraph, and the
limitation reworded — the three batches were simulated for the rule alone and nothing else is
evaluated at them. The thesis: a table in ch. 8 and a row in Appendix B (twenty registrations;
seven failed in whole or in part, as before).

**What it does not show.** Another PHY rate, another loss level, or a less idealised channel.
And it does not make the deadlines of 60, 80 and 180 ms operating points of this work: only the
channel was evaluated at them.

**One thing about method.** The scoring function was tightened after two cells were complete
and before anything was written, so that an unfinished grid cannot be scored. It was the right
change and it was made after data had been looked at; both are said in the outcome section.

## F83 — the review's last two items: four sources read and cited, and the closed form quoted (2026-10-09)

*Mohamed: "yes for both" — open items G34 and G33 of the review of F80.*

### The four bodies of work a networking reviewer would look for (G34)

Each was looked up in an open registry, fetched from a legitimately open copy, read, and only
then cited. All four are held locally and not redistributed (`docs/literature/HELD_LOCALLY.csv`,
now 24 files); the register says which parts of each were read and quotes the page.

| topic | source obtained | what the paper now says, and on what |
|---|---|---|
| frame aggregation | Skordoulis et al., IEEE Wireless Commun. 2008 — read in full | Removing three frames in four "is the principle of frame aggregation in 802.11n, whose aggregates are addressed to one receiver and exclude broadcast; batching at the application gives a broadcast sender the same effect." The source: an A-MSDU's subframes must share the receiver's address, "Thus, broadcasting or multicasting is not allowed" (p. 44) |
| erasure-coded stream authentication | Pannetrat & Molva, NDSS 2003 — read in full | Added to the stream-signing schemes with a figure from its Table 1: 10 B per packet for blocks of sixteen at 5 % loss, at a latency of one block. It is the loss recovery that condition (iii) of the exclusion sets aside |
| ADS-B authentication | Strohmeier, Lenders & Martinovic, COMST 2015 — §II-B and the cryptography part of §IV read | "ADS-B is the extreme case: its 112-bit messages leave 56 bits for data, and proposals for public-key authentication distribute one signature over several messages that receivers buffer" |
| age of information | Yates et al., JSAC 2021 (survey) — §I, §II-A/B, opening of §III, §VII-A read | The freshness bound is named for what it is: a bound on **peak age** at a receiver that loses no frame |

**The one thing reading produced that was not expected.** The survey defines peak age as the
delay of the previous update plus the interval between deliveries (its Eq. 6). With one frame
every b/Λ and a frame's newest record delayed by T_ch + t_v, that is b/Λ + T_ch + t_v — the
paper's D(b), with the b/Λ that F43a kept as a "worst case" and could justify only by sampling
quantisation. The convention is what a peak-age bound requires. ⚠️ This is an observation from
the survey's definition, made after the convention was chosen; the age-of-information work on
batching was **not** surveyed, and nothing is claimed as new. The thesis says it "does not
change the convention; it says what the convention bounds".

**Where the review's own point lands.** The review said about three fifths of the capacity gain
is frame aggregation, a known effect. The paper now says so in the sentence that reports the
gain, cites the source, and says why the standard's mechanism is not available to a broadcast
sender. That is a narrower claim than before and a more defensible one.

**Not obtained, so not cited:** Kaul, Yates & Gruteser 2012 (the paper the survey calls the
start of the field) and Park, Chong & Siegel 2003 (SAIDA). Both are closed access. The register
lists them as wanted; `tests/test_citations.py` holds that neither is in the bibliography.

### The closed form with nothing fitted (G33)

The paper's "Why the crossing is there" paragraph now gives the exact count,
ρ[1 − (1 − 1/W)^(ρ/(1−ρ))], and the figure: with the detection term and nothing fitted, the
eighteen crossings within **5.5 %** (mean 2.3 %). The numbers are generated
(`closedWorst`, `closedMean`); the function has one definition, in `analysis/dcf_model_check.py`,
which the test that held it since F5 now calls. The three batch-size cells of F82 are not among
the eighteen: they were compared with the fitted line and the event model, as registered.

### What it cost

The paper is **11 pages** (44 references), where it had been held at 10. Nothing fixes a page
count: the venue decided on 2026-10-08 is a journal and the class changes then. Getting back to
10 would mean removing about 250 words of content, which was not done. The thesis is 128 pages
(65 references).

## F84 — the receiver on the board's four cores: "2.2 cores" was arithmetic, and the board needs three (2026-10-09)

*Mohamed: "fix the first 4 weak points as recommended". This is the fourth: the prototype does
not reach its own design point on one core, and what the paper said about more cores had never
been measured.*

**What the documents said.** One core of the interpreted receiver serves 57 nodes, so 124 nodes
"need 2.2 of the board's four cores". The 2.2 is 123 neighbours × 12.5 frames/s × 1.43 ms.

**What was done.** `hw/multicore_receive.py`: K receiver processes, one pinned to each of K
cores, each fed the stream the benchmark times one frame of, started together, 30 s each,
K = 1…4. The expected figures were committed with the script before the run (`eb2751b`).
Nobody logged in to the board while it ran.

| cores | frames/s | times one core | nodes served | registered | |
|---|---|---|---|---|---|
| 1 | 692 | 1.00 | **56** | 680–708 frames/s | held |
| 2 | 1318 | **1.90** | **106** | 1.90–2.00 | held |
| 3 | 1867 | **2.70** | **150** | 2.75–3.00 | ⚠️ failed, low |
| 4 | 2329 | **3.36** | **187** | 3.50–4.00 | ⚠️ failed, low |

No throttling; 71 °C at most. The line "two cores below 124 nodes, three at or above" held.

**What it changes.**

* **124 nodes need three cores, not 2.2.** Two serve 106. The paper and the thesis say three;
  the thesis keeps the 2.2 beside it as what the arithmetic gave, and says the two scaling
  ranges were missed.
* **The cores do not add up**: each added process slows every process by about a twentieth
  (692 → 659 → 622 → 582 frames a second each). The processes share the cache and the memory
  bus; which of the two costs this was not examined, and the documents say so.
* **One core in a loop serves 56 nodes, not 57.** The 57 came from the median frame time with
  0.18 % to spare (F81). A loop does not keep that margin. Both are quoted for what they are:
  57 by the frame time, 56 as measured over thirty seconds.

**What it is not.** There was no radio and no dispatcher: a frame reached its process for free.
A deployed receiver has to hand each sender's frames to one process, and that cost is not in
these figures. The Limitations of the paper say so.

**Why the expectation was wrong.** I assumed an interpreted workload would not be bound by
memory and so would scale almost linearly. It scales at 95, 90 and 84 % of linear. The
assumption was mine and untested; it is the kind of sentence that "2.2 cores" also was.

## F85 — nodes spread out, and capture: equal power was the unfavourable assumption; and two smaller changes of emphasis (2026-10-09)

*Mohamed: "fix the first 4 weak points as recommended". This finding is weak points 1, 2 and 3
of the review of F80; the fourth is F84.*

### 1 · The channel scenario (weak point 1)

**The doubt.** Every capacity was simulated with all nodes at one point and equal received
power. A reader's first question is what happens when they are not.

**What was done.** Two scenario options (absent by default; nine stored runs reproduce bit for
bit after the rebuild) place the nodes in a disc with free-space loss. `sim/dcf_capture.py`
adds one rule to the access-rule model: of the frames that start together a receiver keeps the
strongest if it is 4 dB above the rest — the simulator's own rule and threshold, read in its
source (`docs/02` §6h). Four crossings registered in `db0bca1`, then 840 runs.

| | predicted | simulated [95 %] | from the model | above equal power |
|---|---|---|---|---|
| baseline, 15 m | 39.5 ± 5 % | **39.6** [39.5, 39.7] | +0.2 % | +12.3 % |
| design, 15 m | 139.7 ± 5 % | **140.4** [139.8, 140.8] | +0.5 % | +12.7 % |
| baseline, 100 m | 35.3–41.5 | **39.4** [39.3, 39.5] | −0.3 % | +11.7 % |
| design, 100 m | 124.6–146.6 | **139.3** [139.0, 139.8] | −0.2 % | +11.9 % |

**All four held.** The published capacities are conservative for unequal power by about an
eighth; the design-to-baseline ratio stays 3.5; the swarm-scale radius costs under one percent
against the small one, where I had expected "a few percent".

**What it does not change.** Hidden stations are in neither disc. A swarm wider than its
carrier-sense range (about 370 m in the simulator's terms) is still unexamined, and that is
the case in which capacity falls. The paper's Limitations and the thesis say so in terms.

**Disclosed with the registration:** three single-seed runs made to check the new option, and
a scratch run of the model at three thresholds made to size the grids. And one of my own
numbers was wrong in a draft: I had written the energy-detection range as 30 m; it is 36.9 m,
and the small disc was reduced from 18 m to 15 m radius before anything was registered.

### 2 · Where the design gains nothing (weak point 2)

The abstract now says that batching gains nothing unless record rate times deadline exceeds
two, and a new figure (`fig_capacity_vs_deadline.png`) sets the five simulated batch sizes on
the airtime line against the deadline that admits each: at 40 ms the batch is one record and
the design is the baseline.

### 3 · What the introduction leads with (weak point 3)

The contribution list of the paper's introduction now opens with the capacity rule and its
mechanism, which the review judged the most original part; the ladder, the exclusion bound and
the built frame follow. ⚠️ **The abstract and the order of the sections still put the exclusion
first**: the supervisor's review asked for that and two tests hold it. Reordering only the
list leaves a small asymmetry between abstract and introduction; it is Mohamed's to resolve.
One sentence of the first draft of the new list was wrong and was corrected before it was
built: it credited the *fitted constant* to "a loss mechanism earlier analyses do not contain".
The constant is the tie term, which they do contain; the mechanism they lack is the detection
window.

### What it cost

The paper is 11 pages with one more figure. The thesis is 131 pages. Appendix B lists
twenty-two registrations, of which eight failed in whole or in part (the multi-core
measurement of F84 is the eighth).

## F86 — the bootstrap interval of a mean at thirty seeds covers 92–94 %, not 95 % (2026-10-20)

*Found while scoring revision A3 (`predictions/A3.md`).*

**What was seen.** The model's value lay inside the measured bootstrap interval in 179 of 200
cells of the verifiability sweep with one keyframe in r > 1 frames (89.5 %), against about 190
expected at 95 %. No bias: the fifteen group means of (measured − model) lie within ±0.004 with
scattered signs, and the model's ordering of the loss processes holds in all forty groups.

**Checked directly, with a known mean.** `authbc.bench.stats.bootstrap_ci` (percentile, statistic
= mean, 10 000 resamples) on thirty per-seed values: **93.7 %** coverage for binomial values
(240 frames, p = 0.05), **91.8 %** for overdispersed (beta-binomial) values of the same mean;
a Student-t interval on the same samples covers **95.3 %**. 600–2 000 trials each. Cells with
r > 1 are overdispersed — one lost frame takes its group's later frames with it — which is
why they fell lower.

**What it touches.** Every V interval the paper prints is this interval at thirty seeds
(`lossCi…`, `lossBerCi`). They are a little narrow — about a tenth in width. Crossing intervals
(`interpolated_crossing_ci`) resample the same way and were not checked here. Nothing published
is changed by this finding: whether to move the V intervals to a t-interval (or BCa) is a
decision (open item H2).

**The general lesson, again small-sample.** A tolerance for "measured within x of the model"
must come from the interval's width at the sample size used, and a claim over many cells must
expect its share of misses. Two of my A3 predictions failed for exactly these reasons.

## F87 — a traced ns-3 run was not its seed's untraced run: F37's mechanism, entered again (2026-10-20)

*Found while preparing revision A3 part 2; before any traced run was kept.*

**What was seen.** A smoke run of the spatial scenario with `--traceLinks 5` and the same run
without it (20 nodes, 2 s, seed 1) gave different summaries: 471 against 470 frames sent,
delivery 1.000 against 0.996. Two untraced runs were identical.

**Cause.** The trace option picks its links from a random variable meant to have a stream of its
own: `CreateObject<UniformRandomVariable>()` then `SetStream(12288)`. ns-3 constructs the variable
with its `Stream` attribute at the default −1 first, and −1 takes the next automatic stream index
(`RandomVariableStream::SetStream`, `ObjectBase::ConstructSelf` in ns-3.48's source) — so every
variable created after it (backoff, fading) drew from a stream one index further on. The code's
comment said the opposite ("so that choosing them moves no other random number"); it was not
checked. The same pattern was in `authbc-links.cc`, whose traced runs are revision A10.

**Fix.** Both scenarios build the variable with the stream as a construction attribute,
`CreateObjectWithAttributes<UniformRandomVariable>("Stream", IntegerValue(12288))`: no automatic
index is taken. The links identity record (`results/raw/links_identity.csv`) now runs each check
traced and untraced, and `tests/test_links_scenario.py` requires both to equal the published run.
The spatial scenario gets the same check before A3's trace runs (its binary is in use by A1
stage 2 until then).

**What it touched.** Nothing kept: A1's runs are untraced (the option absent changes nothing,
checked when the trace code was added); A10's first launch was stopped after 12 s with no run
written. **What it would have done:** traced runs that are honest samples of the scenario but
not the runs the registrations and identity checks name — the kind of difference F37 turned into
a 5-point "mobility penalty".

**The lesson.** F37's fix was "pin streams by node id"; the rule it implies is wider: in ns-3,
*creating* a random variable moves the stream of everything created after it, whatever is done
to it afterwards. Any option that is meant not to change a run is checked by running with and
without it and requiring identical output.

## F88 — the spatial scenario's group speed cannot change a run (2026-10-20)

*Found while scoring revision A1, stage 2 (`predictions/A1.md`).*

**What was seen.** S3 at 5 m/s and at 15 m/s gave the same crossings to the last digit — and the
same runs: 450 of 450 identical in every column. Speed 0 differed.

**Cause.** In `ns3/authbc-spatial.cc`, layout `group`, `--speedMps` drives only the group's
reference point; each member's offset is a random walk at ns-3's default speed (2–4 m/s) that
does not depend on it, with streams pinned by `AssignStreams`. The channel is log-distance with
Nakagami fading drawn per frame: positions matter, velocities do not. So every speed above zero
is a rigid translation of the same relative geometry. The scenario's header comment also said
the members walk at speed 0; the code holds them still. Neither was checked before the
registration, which described the sweep as testing "motion up to 15 m/s".

**What it touches.** The plan's motion criterion and my A1-4 are scored HELD for what was run —
members drifting at 2–4 m/s against members still, |ΔV| ≤ 0.0006 — and the group speeds are
reported as not tested. Nothing published used S3.

**The lesson.** The tell is F37's in reverse: there, two speeds that should have differed were
identical because of bookkeeping; here they were identical because the model has no way to tell
them apart. A sweep over a parameter needs, before it runs, a reason the output *can* depend on
it — and two settings that agree to the last digit are a reason to look at the model, not a
result.

---

*F89–F97: the revision's experiments, one entry each, as its acceptance criteria require
(`docs/revision/STATUS.md`). Each is scored in full in its `predictions/<ID>.md`; what
follows is what is true now and the cross-check made by a second method.*

## F89 — the design's ×3.5 does not depend on how the swarm is spread (revision A1, 2026-10-20)

4 230 ns-3 runs of a scenario with log-distance loss, Nakagami-3 fading and 4 dB capture, from
equal power to a 1 km disc: the design/base ratio lies in 3.46–3.58 in every layout (lowest
interval end 3.31, at R = 1 km, where 11 % of the nodes able to spoil a frame cannot hear it
coming). Capacity counted in neighbours (215 m) falls — 8.7 at R = 1 km — while counted in nodes
it rises (218, spatial reuse): a receiver contends with the nodes of its carrier-sensing range,
which it does not count. That mechanism is Hu & Dai's (IEEE Access 2020, Eq. 22) and is credited,
not claimed. **Cross-check:** the equal-power layout of the new program reproduces the published
crossings (124.55 exactly; 35.10 against 35.26, intervals overlapping). Group speed was not
tested (F88).

## F90 — one lost frame, not two, breaks the deadline (revision A2, age part, 2026-10-20)

Peak age under loss at b = 4, Λ = 50 /s: the mean meets D_max = 100 ms at every p ≤ 0.10, but a
single lost frame gives 169.75 ms, so the deadline holds for a share 1 − p of updates, as V does.
**Cross-check:** the measured time-average age equals the closed form within 0.6 ms at every p
(43.84 / 43.75 ms at p = 0). The ns-3 validation of the design map is running.

## F91 — the adaptive controller runs at the target's edge (revision A4, 2026-10-20)

120 ns-3 runs. The registered controller (smallest b with predicted delivery ≥ 0.96) saves 9–41 ms
of peak age against fixed b = 4, but realises V ≈ 0.955 on a growing swarm, so a quarter of
one-second windows fall below 0.95 and it fails at 76 nodes (fixed b = 4: 127; an oracle that
knows N: 125). The 0.005 is lag, not model error. **Cross-check:** at constant N (the merged
minute) its mean V equals the oracle's (0.962 / 0.965); below 30 nodes it is the fixed b = 1 run
bit for bit. A larger margin is a new registration (H9).

## F92 — a time window closes the delay-line attack while GNSS time is held (revision A5, 2026-10-20)

At zero bytes, a 150–250 ms window refuses every frame held back by 250 ms or more, which
sequence numbers alone never do; it costs clock quality (2 % of honest frames refused at
σ = 50 ms) and, in a GNSS outage, a fixed 250 ms window fails after 75 min, not the plan's two
hours. **Cross-check:** the drift of two clocks measured in the harness equals the computed
144 ms/h; every Gaussian tail lies in its binomial interval.

## F93 — the frame protocol's five properties are proven, in three models (revision A6, 2026-10-20)

The registered Tamarin model settled 3 of 9 lemmas. Keying each counter by a fresh session id
(Tamarin then treats the state as injective) and giving the receiver a start rule made a model
without the chain and the clock settle all fifteen of its lemmas in one run (129 s): origin and
integrity, no replay, injective agreement, equivocation implies a revealed key, gap detection.
Continuity is proven in the registered model; the delayed-replay attack and its fix in a timed
model. One model with everything did not settle. **Cross-check:** the delayed-replay trace is
found in two models (the timed one and the full one), and origin and integrity is verified in two
(the registered one and the counters one).

## F94 — few radios sending fast stand for many sending slowly (revision A12, 2026-10-20)

330 ns-3 runs at fixed N·f: delivery depends on the total frame rate to within the (N − 1)/N
correction (at most 0.5 % over a 25-fold change of split), so eight radios at 194 frames/s stand
for the design's 124 nodes at 12.5 — in ns-3; real drivers are B1/B2's question. **Cross-check:**
the access-rule model, nothing fitted, is within 0.0011 of every split up to 350 frames/s per
node; cells C and D re-run here reproduce the published means exactly. **Prior art (read 2026-10-21):** Kumar, Choi & Kim (EURASIP JWCN 2019, §6.2) made two V2X radios send every 1 ms to emulate 100 vehicles each, with the transmitters hidden from each other (no access collisions); what is added here is the equivalence under carrier-sensing contention.

## F95 — with Falcon-512 the gain is the same ×3.5, and the design fits (revision A15, 2026-10-20)

420 ns-3 runs: per-record Falcon crosses at 12.4 nodes, the design signed with Falcon at 43.5,
ratio 3.51 — the same as Ed25519's 3.53, not larger as the plan expected: the gain is the frame
count, which does not care how large the signature is. The paper's "post-quantum signatures do
not fit" holds for ML-DSA only. **Cross-check:** the access-rule model within 0.6 % of both
crossings, at frames longer than any it had met; Eq. (6) is 7 % off at the per-record frame,
outside its fitted range. Timing waits for pi-B (H4).

## F96 — the ledger can be audited from the uploads alone (revision A16, 2026-10-20)

One pass over three UAVs' uploads (391 495 frames, one flight hour) finds a planted equivocation
and a planted forgery with nothing but the public keys, and no false finding; 6.4 min of one core
per flight hour in Python; kept frames cost 42.94 B a record (0.96 GB per hour for 124
neighbours). **Cross-check:** the 0.7 % below the sizing convention's 43.25 B is the convention's
sender id and sequence numbers (an hour into a flight), not the audit's arithmetic.

## F97 — the deployed broadcast standards give no reason to batch (revision A17, 2026-10-20)

By the freshness rule and frame lengths: ADS-B and Bluetooth-4 Remote ID cannot carry a signature
at all; CAM at 10 Hz with a 100 ms deadline admits no frame, one record at 200 ms, two at 300 ms,
nine at 1 s. Consistent with these standards signing each message, not an explanation of it.
**Cross-check:** the three CAM cells by hand from b/Λ + T_ch + t_v ≤ D_max (b < 1, b = 2, b = 9).

## F98 — ns-3's collision loss is independent from frame to frame (revision A3, part 2, 2026-10-21)

3 000 traced neighbour links at the design's crossing (S1 at R = 1 km, S3): loss 0.052 with a
mean burst of 1.06 frames, against 1.055 for independent loss at that rate. Verifiability with a
reference every r frames therefore follows Eq. (3) for independent loss (V_trace − V_iid
between −0.0002 and +0.0009 at r = 2 and 4), not the Gilbert form the plan expected; it is the
pessimistic case for r > 1 and irrelevant for the design (r = 1). **Cross-check:** at r = 1 the
replayed V equals 1 − p̂ exactly and equals the runs' own pooled V (0.9481 / 0.9483), and every traced run equals its untraced stage-2 run.

## F99 — the stream-signing schemes against a deadline (revision A10, 2026-10-21)

1 860 ns-3 runs with each scheme implemented and run on traced links: delivery reproduces Table 5
(every N_max inside its interval; the access-rule model within 1 % of all nine cells), and the
deadline-aware V removes most of it — Gennaro–Rohatgi, EMSS at any k and TESLA with four records
a frame never reach 0.95 in time; TESLA reaches it only with d = 2 and I ≤ 20 ms (39.6–39.8
nodes); MAVLink 2 (42.1) and Wong–Lam (29.1) are unchanged. TESLA with d = 1 loses a share
(arrival delay)/I of packets to its own safe-packet test. **Cross-check:** that share, 1 ms / I,
predicts the measured in-time/delivery ratios at I = 10, 20, 50 ms to within 0.003.

## F100 — the design map holds in simulation over Λ × D_max (revision A2, 2026-10-21)

3 150 ns-3 runs at fifteen roles of the (Λ, D_max) map, 18–609 nodes, frames of 146–580 B at
2–100 frames/s: every crossing within 1.05 % of the access-rule model (nothing fitted); the ratio
rises with the best batch (at 100 records/s: 2.66, 6.63, 17.8 for b* = 3, 9, 49) and is 6.63 at
(100 /s, 100 ms). **Cross-check:** every run of cells C and D that the published campaign also
ran (240) is identical in every value; D's crossing differs by 0.13 nodes only because the two
grids bracket it with different points.

## F101 — the capacity intervals cover 93–94 % too; the expanded percentile bootstrap fixes them (H2, 2026-10-21)

*Decision H2 (Mohamed): V intervals become t intervals; test the crossing intervals the same way
before deciding for them.* `analysis/interval_coverage.py` → `results/raw/interval_coverage.csv`:
synthetic per-seed curves with a known crossing, shaped like cell D (30 seeds, per-seed sd
0.0019, slope −0.00106 per node), through the repository's own interval code, 2 000 trials, on a
step-3 grid (as A2) and a step-1 grid (as the published D).

| interval | step 3 | step 1 |
|---|---|---|
| V at one N: percentile bootstrap / **t** | 0.935 / **0.953** | 0.922 / **0.941** |
| interpolated crossing: percentile bootstrap (every capacity interval the paper prints) | 0.943 | 0.930 |
| interpolated crossing: **expanded percentile** bootstrap (Hesterberg 2015, §5.3) | **0.951** | **0.950** |
| interpolated crossing: delta-method t (a candidate) | 0.928 | 0.879 |
| grid crossing N_max: percentile bootstrap | 1.000 | 0.999 (conservative) |

(± about 0.01 at 2 000 trials.) **Done:** V intervals are t intervals (`stats.t_interval`;
`run_loss_codec`); the loss table and the three printed intervals that moved (`\lossBerCi`,
`\lossCiFour`, `\lossCiSixteen`, each by 0.001–0.003) are regenerated; no point estimate changed.
**Adopted 2026-10-21 (Mohamed, H2):** crossing intervals are expanded percentile intervals — the same bootstrap at the level 1 − 2Φ(−√(n/(n−1)) t_{0.975,n−1}) (96.25 % for 30 seeds), `interpolated_crossing_ci(expanded=True)`, nominal coverage on both grids. The paper's two tables of interpolated crossings (spread nodes, batch sizes) are regenerated; each limit moved by 0.01–0.06 nodes and two printed intervals changed (`\batCiEight`, `\sprCiFarDesign`); no crossing moved. The grid crossing N_max keeps its plain interval: it already covers ≈ 100 % (conservative, discrete). The delta method, my first candidate, does worse than the bootstrap on a fine grid because replicates change bracket. The revision's registered analyses keep the plain interval they were scored with (the library default); an interval from them enters the paper only through the expanded option.

## F102 — the adaptive controller's shortfall was mostly margin (revision A4b, 2026-10-21)

60 ns-3 runs of two registered second controllers, one change each. Twice the margin (0.02, from
A4's measured one-second scatter): V ≥ 0.95 in 93 % of a growing swarm's windows (A4: 75 %),
failure at 116 nodes (A4: 76; fixed b = 4: 127), 20–21 ms of peak age saved against fixed b = 4.
A growth term at A4's margin: 85 %, failure at 108, age as A4's. Neither is within 5 % of fixed
b = 4. **Cross-check:** below 30 nodes both are A4's runs (b = 1, age identical); in the mobile
scenario all controllers give identical series because every threshold is exceeded from the first
second — a scenario that cannot discriminate, reported as such.

## F103 — relative motion up to 15 m/s does not change delivery (revision A1-motion, 2026-10-21)

900 ns-3 runs, every node an independent Gauss–Markov process at 0, 5 or 15 m/s in a square of
the R = 1 km disc's area (decision H8; the new file `ns3/authbc-spatial-mobile.cc`, E20's rule):
ΔV ≤ 0.0005 at every node count of both configurations; design/base ratio 3.57–3.63 (still:
3.61). The runs do differ with speed (0 of 300 identical) and the neighbour count does not
(within 0.85 %): motion changes who contends, not how many. **Cross-check:** the new file with
the disc layout reproduces three stage-2 runs of `authbc-spatial.cc` bit for bit. Closes F88's
open question for relative motion; Doppler and time-correlated fading remain outside the channel.

## F104 — on six 802.11 PHYs and rates the gain is 3.4–3.8×; the model is optimistic at short frames (revision A11, 2026-10-22)

2 520 ns-3 runs, 802.11a at 6/12/24 Mb/s and 802.11p (10 MHz) at 3/6/12 Mb/s: the design/base
ratio is 3.39–3.80 and rises with rate at each width; the paper's "1.7–4.3×" (a closed form's
saturation ratios) is not what the delivery crossings show. The access-rule model (nothing
fitted) is within 1.5 % at every rate but the fastest of each channel width, where it is
2.9–4.6 % optimistic (118–242 µs frames); the cause is not established (the preamble-detection
constant is not it alone). **Cross-check:** the 802.11a 6 Mb/s cells reproduce the published
crossings exactly. *Corrected 2026-10-24, when the paper's generator checked the claim: this
finding first said "within 1.5 % at frames of 178 µs and longer, and 4.0–4.6 % at the fastest
rate". 802.11p at 12 Mb/s has 226 µs baseline frames and is 2.9 % off; what holds is by rate, not
by frame time (the outcome's table in `predictions/A11.md` was right).*

## F105 — at 50 Hz the delta costs a byte per field on every airframe; 25 fields keep a 3.05× gain (revision A9, 2026-10-22)

30 PX4 v1.17.0 SIH flights (quadrotor, fixed wing, VTOL; missions 1–10 each; 1 506 552 records
on the 20 ms grid), with records of 9, 15 and 25 fields:

| fields | delta | keyframe | saving at b = 4 | ratio |
|---|---|---|---|---|
| 9 | 9.0 B | 22.8 B | 70.1 % | 3.51 |
| 15 | 16.0 B | 32.8 B | 67.2 % | 3.31 |
| 25 | 26.0 B | 45.4 B | 63.4 % | 3.05 |

Between airframes the delta differs by at most 0.1 B and the ratio by 0.016. At 20 ms no field
but the roll and pitch rates changes by more than the ±63 units a one-byte zig-zag varint holds,
so the delta is the field count. Compare the paper's 5 Hz public logs, where fast vehicles go
above the floor.

The plan's ~60 B keyframe and 10–13 B fixed-wing delta both missed. The fixed wing flew at
15 m/s, not 15–25 m/s: SIH's airplane does not fly faster, and Mohamed decided the cap
(2026-10-22). The encoding bounds the 9-field delta below 10 B at 25 m/s anyway.

The ratio stays above 2 until a delta of 159–282 B.

**Cross-checks:**

* On nine fields the size code reproduces `wire_v2`'s bytes and frame lengths (tests).
* The rerun from the logs is bit-identical.
* Taking the nearest sample instead of holding it (the logs alternate 16 and 24 ms) moves no
  ratio by more than 0.007. It does remove the fixed-wing 9-field excess over the quadrotor,
  which was the hold's doubled steps (A9-3 held only as registered).

## F106 — a crypto test asserted a false DER range and failed one run in 512 (clean gate, 2026-10-22)

`test_signature_is_fixed_width_64_not_der` (from 2026-07-03, c23b283) asserted that an ECDSA
P-256 signature's DER form is 70–72 B, with a fresh key and nonce on every run. When r or s lies
below 2^247, its DER integer is 31 B, so the DER form is 68–69 B. That happens in 0.21 % of
50 000 signatures measured; analytically about 1/512. The clean gate on 6696614 drew a 69 B
signature.

The code was right: the fixed-width 64 B form pads with leading zeros. Only the test's claim and
two docstrings were wrong. The test now checks the DER length exactly against r and s.
A deterministic test covers the short-integer cases (68, 69, 40 B) and the 2^247 boundary on
every run.

**Cross-check:** 5 000 repetitions of the fixed test pass, 9 of them with a short DER. No number
in the project used the 70–72 B range: signatures are byte-accounted at 64 B.

## F107 — PX4's SIH fixed wing stops near 14 m/s because of a simulator damping term, and speed does not change A9 (2026-10-22)

The registered A9 fixed-wing and VTOL flights were commanded at 15 m/s but held 13.0–13.9 and
12.8 m/s in level flight, mostly at full throttle. A9's outcome had reported the commanded
speed as flown; it is corrected in its addendum.

**Cause:** 6 N of thrust (4 N for the VTOL's pusher) against the aerodynamic drag plus SIH's
linear damping `SIH_KDV · v` (0.2 N per m/s; PX4: "the greater this value, the slower the quad
will move").

**Causal check:** one mission commanded to 22 m/s.

| change | level airspeed |
|---|---|
| none | 10.4 m/s (mission not finished) |
| `SIH_KDV` = 0 | 20.9 m/s |
| `SIH_T_MAX` = 12 N | 21.3 m/s |

**Effect:** at about 18 m/s ground speed the 9-field delta is 9.09 B (nearest sample) against
9.00, and the capacity ratio is 3.503 against 3.503. The 25-field ratio is 3.058 against
3.03–3.05.

**Cross-check:** the two different ways of flying faster give the same sizes to 0.02 B.
`results/raw/sih_speed_limit.csv`, `results/raw/record_size_speed.csv`.

## F108 — compiled, the receiver serves 289 neighbours per Pi 4 core, 628 with lazy verification (revisions A8, A13; pi-B, 2026-10-22)

The identity gate's 10 000 frames on pi-B:

| receiver | per frame | neighbours per core |
|---|---|---|
| Rust (`ed25519-dalek`) | **0.277 ms** | **289** |
| Python | 1.409 ms (the paper's 1.43) | 57 |
| Rust, batches of 64 | | **643** |
| Rust, lazy: tag + decode 10.2 µs, then batches 117.2 µs | | **628** |

* Rust is 5.1 times faster than Python, and verification is 97 % of its time.
* Batch-of-64 verification costs 0.435 of a single verification.
* With lazy verification, records are evidence ≤ 171 ms after sampling.
* **2026-10-28 (review of 2026-10-27, S-24; Mohamed's choice):** the nodes column above is
  1/((Λ/b)t) rounded. The paper and thesis now print Eq. (4), 1 + ⌊1/((Λ/b)t)⌋, which counts
  the receiver itself: **290** for Rust and **629** lazy; Python (57) and batches of 64 (643)
  are unchanged.

Every plan statement of A8 and A13 that was run held. A8's energy statement was not run: it
waits for the rig's calibration (G22). My A13-2 bound (170 ms) missed by 1 ms, an arithmetic
slip in the registration.

**Cross-check:** the Python cost reproduces 1.43 ms on the same board to 1.5 %.
"124 neighbours need ~3 cores" (F84) is a property of the interpreter: compiled, the channel
binds again.

## F109 — an outsider's flood is stopped by the 8 B group tag; an insider is stopped by nothing tested (revision A7; pi-B, 2026-10-22)

On pi-B, per frame:

| frame | cost |
|---|---|
| honest | 1 436 µs |
| forged (real sender, newer sequence, another key's signature) | 1 078 µs (it never reaches the store) |
| outsider's frame refused by the tag | 22.5 µs |

UDP flood against one receiver core carrying 41 senders (80 % busy). Honest V falls below 0.95
from the forged-frame rates below.

| defence | V < 0.95 from |
|---|---|
| none | 247 frames/s |
| cheap checks | 171 frames/s |
| group tag, insider | 129 frames/s |
| per-sender cap, forgeries spread over every sender | 123 frames/s |
| per-sender cap, all naming one sender | 2 200 frames/s |
| group tag, outsider | never: V = 0.984 at 3 000 frames/s; the channel carries at most 2 857 |

Plan and agent misses:

* "700 forged frames/s per core": the measured figure is 928.
* "> 100 000 outsider frames/s": 44 400.
* "Cap limits damage to the impersonated sender": only when one sender is named.
* "About 2 % of N_max": 2.6 % by Eq. (6).

**Cross-check:** the interrupted first attempt, ended by a reboot (a jostled power supply),
agrees on V to within 0.013
over 60 rows.

Arithmetic from A8's costs: an unprotected compiled receiver would fail near 2 000 forged
frames/s, within the channel's reach. The tag is needed with either receiver.

## F110 — on a Pi 4, Falcon-512 verifies three times faster than Ed25519 (revision A15, timing; 2026-10-22)

liboqs 0.16.0 on pi-B:

| | sign | verify |
|---|---|---|
| Falcon-padded-512 | 638 µs | 88.2 µs |
| Ed25519 (`cryptography`) | 87.8 µs | 258.7 µs |

On the quiet host: 157 µs sign, 28.2 µs verify. At the design's rates Falcon costs a sender
0.8 % of a core and a receiver of 124 neighbours 13.7 %. Falcon's price is airtime, not
computation.

**Cross-check:** three 10 s repetitions agree within 1 %, and the host-to-Pi ratio (3.1×)
matches Ed25519's (3.0×).

## F112 — compiled, the lean sender is the cheapest: 17.1 µJ per record against the first format's 58.4 (revision A8, energy; pi-B, 2026-10-22)

pi-B on the INA219 rig, the rig check passed the same day, 5 × 60 s repetitions per run:

| run | µJ per record | added power |
|---|---|---|
| control, first format, every record signed | 118.0 (inside its registered range; October 116.2) | 0.747 W |
| compiled lean sender, b = 4 | **17.1** | 0.660 W |
| compiled lean sender, b = 1 | **60.7** | 0.646 W |

* The lean format is now 3.4 times cheaper than the first format with batching, and 1.9 times
  cheaper without. The paper's reversed order (Python lean at 155.4 µJ) was the interpreter's.
* My registered ranges missed low: the compiled loop draws 12–14 % less added power than the
  Python figure used to predict it.
* The sensor's gain is assumed (G22 waived by Mohamed, 2026-10-22).

**Cross-check:** the metered rate (38 600 records/s) reproduces the board timing of the
compiled sender (103.4 µs a frame) to 0.2 %. Power × time gives the metered energy.

## F111 — at the registered 15–25 m/s, fixed-wing records cost the quadrotor's plus 0.2 B (revision A9-fast, 2026-10-22)

A9's ten airplane and ten VTOL missions were re-flown at their drawn speeds. The profile:

* SIH's brake removed (`SIH_KDV` 0);
* the airplane's thrust raised to 12 N;
* TECS reset before the mission.

Cruise held within 1 m/s on all 20 flights, with no touchdown; mean ground speed was 20.1 and
16.2 m/s.

| airframe | 9-field delta | ratio |
|---|---|---|
| airplane | 9.22 B | 3.511 |
| VTOL | 9.21 B | 3.503 |
| quadrotor | 9.00 B | 3.503 |

At 25 fields: saving 63.3 %, ratio 3.04. The plan's "10–13 B for fixed wings" misses at its own
speeds.

**Also found:** every registered A9 airplane flight had a ground-level first leg. The cause is
TECS's reference altitude starting at sea level (A9 Addendum 2); excluding those records
changes nothing.

**Cross-check:** the nearest-sample and altitude-floor sensitivities move no delta by more than
0.16 B. Against A9's own flights of the same missions, the airplane's delta grows by 0.16 B.

## F113 — the batch controller's peak ages are 1.5 frame periods, not one: the source sends each frame within the next period (revision A4/A4b, found drawing its figure; 2026-10-24)

Drawing `fig_adaptive.png`, fixed b = 4 showed a mean peak age of **124.3 ms**. The paper's
"Age Under Loss" gives **83.7 ms** for the same design with no loss (87.7 ms at p = 0.05).
Both use one definition: the time from the newest record of the previous frame to the arrival
of the next frame.

**Cause, checked in the source.** `ns3/authbc-adaptive.cc` is the published traffic source of
the capacity runs (`authbc-delay.cc`, J = one period). It closes a frame at the end of its
period and sends it at an instant drawn uniformly over the *next* period. The peak age is then
P(1 + U), a mean of 1.5 P. `analysis/aoi_under_loss.py` sends at fill, which gives P.

* fixed b = 4, P = 80 ms: 1.5 × 80 = 120 ms, plus 4 ms of channel = 124.3 ✓;
* below 30 nodes, b = 1, P = 20 ms: 1.5 × 20 + 0.9 = 30.9 ✓.

**What changes.**
* The capacities do not change: the source's phase is what they need.
* The controller's saving of **21 ms** of peak age is measured under this source. A sender
  that transmits at fill would see about two-thirds of it, since the saving scales with the
  period; that is an argument, not simulated.
* The paper now says the ages include the send instant and run half a period above
  Sec. Freshness. `tests/test_figures_revision.py` pins the 1.5-period mean.

**Cross-check:** the explanation predicts both the b = 4 and the b = 1 values from the period
alone, with no fitted term.

## F114 — the contention model let a station collide with itself; it never moved a capacity (found preparing G27; 2026-11-03)

**What was found.** G27 needed the event model of docs/02 §6g with a rule for a radio's own
queued frames as a parameter. `src/authbc/sim/dcf_unsaturated.py` is frozen, so its loop was
copied into `src/authbc/sim/dcf_own_queue.py`. The copy's first test failed:

* one simulated saturated sender spaced its frames by **94.6 µs** where the standard's arithmetic
  gives 101.5 µs;
* with every counter set to 0 it spaced them by **27.9 µs, less than DIFS**, which is impossible.

**Cause, checked in the source and by count.** Inside the detection window of a frame, the loop
makes every station that "decides to send" a sender of the same group. That includes the station
whose frame it is, if one of its own frames arrives in those 4 µs. That station then appears
twice in one group: two frames are counted, the group is a collision, and both are counted lost.
`on_send` shows these groups directly.

**The fix, in the new module only.** The frame waits in its station's queue. This makes no random
draw, so wherever the frozen model forms no such group the two agree bit for bit
(`tests/test_dcf_own_queue.py`, over 6 loads × 3 seeds and 4 windows). With the fix, every
rule's one-sender gap matches its closed form within 1 µs (48 of 48).

**How much it mattered**, measured from the frozen model's own groups, 30 seeds per point
(`analysis/own_queue_rules.py --defect` → `results/raw/g27_frozen_defect.csv`). Each repeat is a
frame never sent and counted lost; a group of one station alone was no collision, so its genuine
frame is put back as well:

| where the frozen model is used | loss | without the defect |
|---|---|---|
| cell C (per-record signing) at N = 28 and 35; cell D (AUTHBC) at N = 97 and 124 | 3.08 %, 5.00 %; 2.96 %, 5.04 % | unchanged (1 group in about 900 000 frames, or none) |
| F73's points, two boards at 124 / 174 / 211 frames/s | 0.270 / 0.618 / 1.374 % | −1.0 / −2.0 / −1.7 % of the loss |
| two saturated boards (F76's "11.9 % in the event model") | 11.90 % | 11.71 %; 2/17 is 11.76 % |
| the registered grid, three to five boards | 0.64–5.25 % | −0.0 to −0.5 % of the loss |

**What changes: no capacity, no registered verdict.**
* At the capacity cells a station sends 12.5 or 50 frames/s. A second frame of its own almost
  never arrives within 4 µs of the first, so the capacity crossings, the design map and every
  registered prediction made at those rates are untouched.
* F73's verdicts stand. The model column moves by 1–2 %; the failure at occupancy 0.85 is by a
  factor of 0.56.
* F76's figure of 11.9 % "in the event model" is 11.7 % without the defect. The paper prints the
  standard's 11.8 % (\hwSatStd), which is the closed form.
* ⚠️ **One printed number moves in its second digit.** The paper's three ratios
  (\hwPoolLowRatio, \hwPoolMidRatio, \hwPoolHighRatio: 1.13 / 0.79 / 0.56) divide the 36
  windows by the registered predictions, and those contain the defect. Against the corrected
  model they are 1.14 / 0.81 / 0.57. The registered predictions stay what was registered. Whether the
  paper quotes them or the corrected model is Mohamed's decision; until he makes it, nothing in
  the paper changes.

**The frozen file is not edited.** Its registration holds it byte for byte, and every prediction
made with it stands as registered, defect included. `dcf_own_queue` is the corrected loop, and the
module docstring and its test name the difference.

**A second convention, examined and kept.** An arrival during an idle period moves the slot grid
to the arrival, so a running counter loses the part of a slot that had gone by. For one saturated
sender the gap comes out +0.18 to +0.31 µs above the closed form at 490–1200 arrivals/s and
+0.59 µs at 2000 (30 seeds; standard error 0.08). The convention predicts 0.15–0.61 µs:
arrivals/s × 67.5 µs of backoff × half a slot. That is under 1 % of the backoff and the same for
every rule, so it is kept and documented.

**How it went unseen.** Every earlier use of the model sent at most 211 frames/s per station, and
there the defect is at most 2 % of the loss. The test that exposed it was the first to ask the
model about one station alone, a case the frozen code refuses (`n_nodes ≥ 2`). It is the pattern
of F74 one level down: **a model is checked where it is used; ask it the case with a known answer
too.**

## F115 — G27: no tested rule for the radio's own queued frames fits all three measurements; F76's reading withdrawn (2026-11-03)

Registered at `5ec2eda` before any rule was run with two stations (`predictions/G27.md`, which
holds the full tables). Five rules for how a radio sends its own queued frames were taken from
measurements of commercial cards (Bianchi et al., INFOCOM 2007) and from the vendor's burst mode;
one, a shorter backoff slot, has no source. Each rule's one parameter was set from the single
sender's measured gap (F74, F75). Each rule was then screened against two saturated senders (F76,
loss and rate on air) and scored against F73's 36 windows.

| | frame burst on (the driver's setting; 24 windows) | frame burst off (12 windows) |
|---|---|---|
| passes the saturated screen | **none**; the standard itself fails it on rate (519 against 522–532 frames/s) | the shorter slot only (11.8 % lost, 523 frames/s) |
| fits all three loads of F73 | none | the burst only, which failed the screen (8.9 % lost against 10.9–13.0 %) |
| survives both | **none** | **none**: the shorter slot gives 1.27 % at 211 frames/s against at most 1.09 % |

The same holds under every sensitivity calibration. All five registered expectations held.

**What this changes.**
* **F76's registered reading is withdrawn** (correction notes in F73 and F76). F76 assumed that an
  own-queue rule cannot act when both stations are saturated, but every station then holds a
  queue. The saturated runs constrain the rule. With frame burst on, none of the five rules that
  give the single sender's spacing meets that constraint.
* The paper says "the cause is not established", and that stands. The thesis (ch. 9, "the cause
  that the saturated case leaves standing is the radio's handling of its own queued frames") needs
  a sentence. That wording is Mohamed's; a proposal is in `docs/OPEN_ITEMS.md` §3.
* No capacity is touched: they are simulated for radios that keep the standard's rule.

**Seen after scoring, not a result.** The burst rule reproduces the "off" windows at all three loads
and loses too little when saturated. A burst only while the radio hears no other station would
combine the two. That idea was formed from these results, so it can only be tested by a new
registration on new measurements.

**Method note.** The 36 windows had been published, so this is a postdiction: the protection was
procedural. The rules came from sources, each parameter came from a closed form on other data,
everything was committed before the runs, and all the rules are reported.

## F116 — AUTHBC's advantage survives the contention windows of real cards: ratio 3.48–3.52 against 3.53 (W1a; 2026-11-05)

Registered at `8d649ed` (`predictions/W1a.md`), before any ns-3 run at these windows. No measured
card keeps the standard's contention window (Bianchi et al., INFOCOM 2007). Ralink and Realtek use
a quarter of it, Broadcom under Linux half; in 802.11a terms, windows of 4 and 8 slots where the
standard gives 16. ns-3 at both, 840 runs:

| window | per-record (C) | AUTHBC (D) | ratio |
|---|---|---|---|
| 16, the standard | 35.26 | 124.55 | 3.53 |
| 8 | 30.35 | 106.85 | **3.52** |
| 4 | 25.33 | 88.09 | **3.48** |

* Both crossings lie within 1 % of the event model's predictions (band ±3 %).
* Both ratios lie inside the registered 3.3–3.8.
* Every bootstrap interval is fully bracketed and tight.
* In the model alone, the five rules calibrated on our own chip (G27) give 3.44–3.56.

**What it changes.** To "the capacities belong to an ideal radio" there is now an answer: they
do, and they fall by up to 29 % for the windows real cards use. **The ratio, which is the paper's
claim, moves by 1.5 %.** The paper's wording is Mohamed's to choose (OPEN_ITEMS §3, Q12).

## F117 — no telemetry of the schema can reverse the ordering: AUTHBC keeps 2.75× at the largest records (W4a; 2026-11-05)

Registered at `1dc2301` (`predictions/W4a.md`), before any capacity was computed. Records were
built at two bounds:
* **the schema bound:** every field alternating between the extremes of its range, so every
  delta is a full span;
* **the physical bound:** the schema's speed limit at 50 Hz.

Each was encoded by `wire_v2`, decoded and verified. Sizes: delta records of 28 B (schema) and
13 B (physical); frames of 233 and 188 B; per-record signing at 150 B at its schema bound and
125 B at its smallest. Event model, 30 seeds (`results/raw/w4a_worst_case.csv`):

| AUTHBC frame | against per-record, published | against per-record, smallest |
|---|---|---|
| published mean (173 B) | 3.55 | 3.29 |
| physical bound (188 B) | **3.39** | 3.14 |
| schema bound (233 B) | **2.97** | **2.75** |

**Break-even:** delta records of 223 B, eight times the schema's 28 B. All five registered
expectations held; the closed form against the model held by 0.01 points (2.99 % against 3 %).

**What it changes.** "Telemetry is synthetic" (paper §4.4) can no longer threaten the result's
direction. The synthetic data decide the size of the advantage, between 2.75 and 3.55, not its
sign. The paper's wording is Mohamed's to choose (OPEN_ITEMS §3).

## F118 — the signed encoding is injective (proven and tested), and the time window outlasts a GNSS outage by hours with a TCXO (W6; 2026-11-05)

* **W6(b).** The proofs assumed the canonical encoding injective. docs/02 §11 proves it:
  `to_map` has the left inverse `from_map`; RFC 8949 decoding is a function; CBOR's major types
  separate the kinds of item; `Record` refuses booleans. A record's signed bytes (a map) and a
  frame's (an array) can never coincide.
  `tests/unit/ledger/test_canonical_injective.py` runs the left inverse, distinctness,
  determinism, the key order and the disjointness over the whole record domain with `hypothesis`.
  No counterexample was found.
* **W6(a).** A5's outcome depends on an outage only through the separation of the two clocks,
  so the holdover is exactly inversely proportional to the oscillators' offset (docs/02 §12).
  With A5's thresholds (72 / 108 ms for a 150 ms window) and Lombardi (NIST), *Fundamentals of
  Time and Frequency*, Table 17.5:
  * 30–45 min at A5's 20 ppm (an assumption without a source);
  * **10–15 h with a TCXO** (1×10⁻⁶);
  * 1 000–1 500 h with an OCXO.

  The paper's "a delayed frame is refused only while GNSS time is available" understates A5's own
  result. Wording is Mohamed's.

## F119 — at 802.11b the contention model predicts ns-3 within 1 %, and five stations stand for many up to the crossing (W1b, Phase 0 of the 2.4 GHz campaign; 2026-11-05)

Registered at `38a5370` (`predictions/W1b.md`) before any 802.11b grid run. Mohamed's boards
beyond the two Pi 4 are 2.4 GHz only. There a Raspberry Pi broadcasts at 802.11b's 1 Mb/s
(F35), so the model was first tested at 802.11b, as F5 tested it at 802.11a. The constants are
ns-3.48's own: slot 20 µs, DIFS 50 µs, window 32, 192 µs of preamble and header, 8 µs a byte.
Nothing was fitted.

* **Crossings:** per-record 9.72 (model 9.65); AUTHBC 31.05 (model 31.12). **The ratio is 3.20**
  (model 3.23), against 3.53 at 6 Mb/s, lower as A11's trend with rate says.
* **A12's equivalence at five stations:**
  * within 0.005 up to the crossing;
  * beyond it, five stations lose 0.03–0.12 more than many, as the model predicted.
* **One registered miss:** the model's five-station value at N_eq 12 (overload), −0.057. ns-3
  discards frames after 500 ms in its MAC queue, and the model never does. The largest delay
  reaches that limit in exactly the two overloaded cells.

**What it changes.** The 2.4 GHz hardware campaign rests on a model tested at its PHY, and five
boards can measure each design's crossing. The hardware grids stay below overload, where any
queue's discard policy, ns-3's or a driver's, decides the result. Next: W1c, the hardware
predictions, registered before any board session.

## F120 — the BeagleBone Blues cannot join an ad-hoc cell, and three radios cannot measure the capacity ratio (2026-11-05)

**The Blues have no ad-hoc mode.** Mohamed's extra boards are a Raspberry Pi 3 Model B and two
BeagleBone Blue (TI WiLink 8 WL18xx, "WL18MODGB"), all 2.4 GHz only.
* On both Blues, `iw list` lists no IBSS.
* The kernel refuses one: `iw phy phy0 interface add ibss0 type ibss` → "Operation not supported
  (-95)". Monitor and mesh interfaces can be created.
* Mainline `wlcore/main.c` announces STATION, AP, P2P and MESH_POINT, not ADHOC. Bisecting the
  file's 359 commits shows ADHOC was announced from 2011 and deleted by commit **7845af35e0de**
  ("wlcore: add p2p device support", 2015-07-30), which gives no reason. The IBSS code paths
  remain and are unreachable.
* TI's forum (in search results; its pages refuse automated fetches) calls ad-hoc "not supported,
  and no plan to support it". The BeagleBoard list says it is unsupported in both the driver and
  the firmware.
* Wi-Fi Direct is no substitute: a P2P group is a BSS whose owner relays its clients' broadcasts,
  not every node broadcasting directly.
* The Pi 3's BCM43430 does support IBSS.

**Three ad-hoc radios cannot reach the capacity crossing without overload.** A12's mapping keeps
the contending load (N − 1)·f fixed, so the total offered load grows as N/(N − 1). At the W1c
model's crossings:

| stations | AUTHBC | per-record |
|---|---|---|
| 5 | 0.88 | 0.87 |
| 4 | 0.94 | 0.93 |
| 3 | **1.06** | **1.05** |

In overload a queue's discard policy decides delivery (F119).

**What it changes.**
* W1c (five boards) is superseded by **W1d** (three radios, the contention model only, channel 11,
  `predictions/W1d.md`).
* The capacity ratio on hardware needs a fourth ad-hoc-capable station: a Blue injecting
  ad-hoc-format frames in monitor mode (to be probed) or a purchase.

## F121 — W1d stopped at its rate check: the Pi 3's radio throttles its own sending, and no board in the kit can capture frames (2026-11-05)

*⚠️ Its reading of the Pi 3 ("a limit inside the radio") is WITHDRAWN by F122: repeated with the Pi 3
moved beside the Pi 4s and one Blue unplugged, the Pi 3 kept 422–454 frames/s with no decay. The rest stands.*

`predictions/W1d.md` (tag `prereg-W1d`, `914b7ec`), S0 on channel 11, nine usable windows.
* **Held:**
  * background 0.091 % (W1d-2);
  * both Pi 4 at 1 Mb/s with a cycle of 1 946 µs (W1d-1);
  * shorter than the standard's 2 224 µs (W1d-4).
* **Failed: the Pi 3's cycle, 4 714 and 5 043 µs** in the two rate windows, outside 1.9–2.6 ms.
  The registered stop rule ends the campaign; S1 was not run.

**The Pi 3 (BCM43430/1, firmware 7.45.98).** Three diagnostics after S0, disclosed, with the Pi 3
alone in the cell (`results/hw/channel24/diag_2026-11-05/pi3/`):
* The CPU was 99 % idle while the sender fell behind; every frame reached the radio's counter.
* Power save and Bluetooth do not set the rate: 254 / 219 / 209 / 202 frames/s with power save
  on / off / off with Bluetooth blocked / on again.
* **The rate falls with continuous sending and recovers with rest:** 266 → 183 frames/s over
  eight 10 s runs after nine idle minutes, with no SoC throttling.

The limit is inside the radio. Thermal or a transmit-time budget, the closed firmware does not
say. Even rested, it sends at 3.76 ms a frame against the standard's 2.22 ms, so it is not a
station of the model.

**No frame-level capture is possible with this kit.**
* The Blues' monitor interfaces delivered 0 frames in three set-ups:
  * through S0 on channel 11, while 58 668 frames were sent;
  * `wlan0` as monitor on channel 1;
  * a monitor interface beside a connected `wlan0` on channel 1, where the router beacons at
    −69 dBm.
* The Pi 4's stock driver offers no monitor mode.

W2's option (a), a frame-level record, needs a radio this kit does not have.
F120's probe of a Blue injecting ad-hoc-format frames was not run. A monitor interface
that receives nothing gives little hope that one transmits, but that is untested.

**What holds and is new.** The BCM4345 at 2.4 GHz leaves 82 µs between frames (1 946 − 1 864 µs
on air), against the standard's mean of 360 µs: short of the standard as at 5 GHz (F74), a
second band for G27. Saturated alone, each Pi 4 lost 0.70–0.81 % of its frames at the receivers;
at 50 frames/s, 0.05–0.18 %. That is W2's "one sender losing 0.5–0.9 % alone", recurring at
2.4 GHz.

**What it changes.**
* The only ad-hoc radios that keep 1 Mb/s at the standard's pace or faster are the two Pi 4. A
  hardware test of the contention model at 802.11b is now N = 2 with one chip.
* The capacity ratio, and N ≥ 3, need other radios.
* The choice is Mohamed's (`docs/OPEN_ITEMS.md`, Q15).

## F122 — the Pi 3 is not slow: S0's failure came from outside it. ⚠️ F121's reading of the Pi 3 is WITHDRAWN (2026-11-05)

Mohamed moved the Pi 3 beside the two Pi 4s, moved Blue 1 farther away, unplugged Blue 2 and asked
for the tests again. S0's plan and the decay test were repeated unchanged: the same kit (hashes checked against the repo), the same
channel 11, the same plan. It was a disclosed repeat, not scored (`predictions/W1d.md`, second
addendum; `results/hw/channel24/s0r_2026-11-05/`).

*Expected, stated before the run:* the Pi 3 at 4.7–5.0 ms again, decaying from 266 to 183
frames/s.

**Measured:**
* the Pi 3's cycle was **2 507 and 2 452 µs**, against 4 714 and 5 043 in S0;
* after rest, 8 runs of 10 s gave **435, 422, 429, 428, 434, 442, 447, 454 frames/s**, with no
  decay, although the board warmed more (45.1 → 50.5 °C) than when it decayed (43.5 → 47.2 °C);
* the Pi 4s (1 944 / 1 946 µs) and the background (0.091 %) were unchanged.

**What is withdrawn.** F121 read the Pi 3's slowness as "a limit inside the radio that tightens
with sending and relaxes with rest (thermal or a transmit-time budget)". That was wrong.
* The three diagnostics were all run under the same unknown condition, so they ruled out the
  host, power save and Bluetooth but could not rule out the room.
* "Recovers with rest" rested on two sequences, both run under that condition.
* The decay was real; its cause was misassigned to the radio.

**What is known.**
* Something external made the Pi 3 defer. Two things changed together: the Pi 3's place and
  Blue 2. Which one mattered is **confounded and will stay so**: Mohamed will not use Blue 2.
* It touched the Pi 3 and not the Pi 4s, which points to proximity or to a difference in how
  the two chips sense the channel.
* A deferring sender loses nothing, so the background windows (0.09 % in both sessions) could not
  see it. Only W1d's single-sender rate check could.
* Rested and alone, the BCM43430 sends a frame every 2.20–2.37 ms, against the standard's 2.22 ms
  and the BCM4345's 1.95 ms.

**What it changes.**
* The Pi 3 may be usable after all, but not until the disturbance is identified or excluded. Any
  session in which it acts would bias contention silently, through a sender that defers rather
  than loses.
* Since the cause stays unknown, any further session must watch for it. A single-sender rate
  check for every board before and after the session would do so; it is the only measurement
  that sees a deferring sender. Then Q15, with three radios back in play.
* **The lesson:** a diagnostic that varies only the board's own settings cannot clear the
  environment. One condition outside the board (here, the room) must also be varied before the
  cause is placed inside it.

## F123 — on real radios of two chip families, the contention model holds at 11 of 12 points at 802.11b (W1e; 2026-11-05)

`predictions/W1e.md` (tag `prereg-W1e`, `2409d36`, pushed before the session).
* **The set-up:** three Raspberry Pis side by side, 10–15 cm apart, on channel 11; two Pi 4
  (BCM4345/6) and a Pi 3 (BCM43430/1); W1d's sixty contention and control windows between one rate
  check per board before and one after.
* **Valid session:** all six rate checks in band.
  * Pi 4s: 1 944–1 946 µs.
  * Pi 3: 2 293 and 2 358 µs.
  * Background: 0.174 %.
* **All 66 windows usable.**

| group | occupancy 0.50 | 0.70 | 0.85 |
|---|---|---|---|
| A–B (Pi 4 + Pi 4) | **1.44× (failed; band to 1.40×)** | 0.95× | 0.81× |
| A–C (Pi 4 + Pi 3) | 1.16× | 1.12× | 0.96× |
| B–C (Pi 4 + Pi 3) | 1.26× | 1.16× | 0.93× |
| A–B–C | 1.29× | 1.26× | 1.06× |

Measured loss minus background, against W1c's registered model rows, with nothing fitted.

* **The miss.** Over the band's top by 0.0075 percentage points, less than the background's
  standard error (0.033). These were the session's first windows. It is reported as a miss.
* **Expectation wrong.** I expected the Pi 4 pair to fall below the band at high load, as at 5 GHz
  (F73: 0.56×). It gave 0.81×, inside. The own-queue departure of F73/F115 does not show at
  802.11b.
* **Pattern, reported, not scored.** Every group sits above the model at low load and drifts
  down with load: 1.16–1.44× at 0.50, 0.81–1.06× at 0.85. This is W2's symptom ("loss above the
  model at occupancy 0.50") at a second band.
  * Untested reading: a receiver-side loss that grows with the received rate. One saturated sender
    loses 0.66–0.80 % at the receivers against about 0.17 % at 50 frames/s. A background measured
    at 50 frames/s under-subtracts it.
* **Disclosed events during the session.** A USB adapter was plugged into the PC (windows 28–46)
  and Blue 2 was powered (windows 55–65). Nothing in those windows differs from the rest.

**What it changes.**
* W1's hardware support is no longer two radios of one chip at one band. The contention model,
  on which every capacity rests, now has a registered test on three radios of two chip families at
  802.11b: 11 of 12 points inside bands set in advance.
* The capacity ratio still needs a fourth station (F120). The TP-Link on a Blue is the candidate:
  its community driver offers ad-hoc mode, to be verified.
* W2's low-load excess is now a two-band, two-chip pattern. Its reading needs the background
  measured at the contention rates, not at 50 frames/s.

## F124 — a TP-Link TL-WN722N on a Blue joins the cell but broadcasts too fast to be the model's station; the kernel driver cannot slow it (2026-11-05)

The candidate fourth station for the capacity ratio (F120, F123) is a USB adapter, TP-Link
TL-WN722N v2/v3 (Realtek RTL8188EUS), on BeagleBone Blue 2. Two engineering probes were run,
disclosed and not scored (`results/hw/channel24/probe4_2026-11-05/`, `probe4b_…`).
* **The driver.** The Blue's kernel drives the adapter with its staging driver `r8188eu`, through
  wireless extensions only (no `iw`, no out-of-tree code).
* **Ad-hoc mode works.** It is accepted once the interface is up ("Operation not permitted" while
  down). The adapter joined the Pis' cell on channel 11 and exchanged pings both ways.
* **It receives well:** 99.45 % of pi-A's saturated frames, against pi-B's 98.79 %.
* **It sends too fast.**
  * It delivered every offered rate (600, 1 000 and 2 000 frames/s) without saturating: a cycle
    of 499.9 µs at 2 000 frames/s.
  * At 1 Mb/s this frame takes 1 864 µs on air, and the Pis' cycle is 1 945 µs, so its frames take
    at least 3.9× less time.
  * Its rate and backoff are unknown; an OFDM rate is likely, since 11 Mb/s DSSS with the
    standard's backoff would need about 0.6–0.7 ms.
* **The fix did not reach broadcasts.** `iwconfig rate 1M fixed` was accepted, yet 1 000
  frames/s were still delivered.

**What it changes.**
* As driven by the kernel, the adapter is not a station of the model: airtime differs, and the
  rate checks would fail it.
* Making it one needs control of its broadcast rate. That means the community `rtl8188eus` driver
  (cfg80211: `iw ibss join … mcast-rate`, and monitor mode), whose kernel-level build awaits
  Mohamed's approval (out-of-tree code as root on the Blue), or radios bought for it.
* The probes cost no registered measurement.

**F124, addendum (same day): every route in the kernel driver checked; one route found in the community driver.** Mohamed: "before trying [the community driver], try other ways to fix 1M rate with the current driver". Read in the sources, not guessed.
* **Kernel staging driver** (Linux v5.10, `drivers/staging/rtl8188eu`):
  * `iwconfig … rate` is a **no-op**. `rtw_wx_set_rate` (`os_dep/ioctl_linux.c`, l. 1380) builds a
    table and returns 0 without touching the hardware. That is why probe 2 saw no change.
  * Data frames take the rate adaptation's choice (`hal/rtl8188eu_xmit.c`, l. 252). Only ARP, DHCP
    and EAPOL go at the 1 Mb/s management rate.
  * **A broadcast's rate set is the cell's *basic* rates** (`hal/usb_halinit.c`, l. 1904–1910:
    `mask = update_basic_rate(cur_network->SupportedRates, …)`), and the adaptation starts at the
    highest.
    * As a joiner, the TP-Link takes them from the Pis' beacons. The Pis' driver ignores
      `basic-rates`: brcmfmac only logs them (`brcmfmac/cfg80211.c`, l. 1824, rpi-6.12.y).
    * As the creator, the TP-Link hard-codes all four CCK rates as basic (`core/rtw_ieee80211.c`,
      l. 42–47).
  * It has no module parameter for the rate or the wireless mode (`rtw_wireless_mode` is fixed at
    BG_24N in `os_intfs.c`, l. 29) and no private ioctls.
* **The community driver** (aircrack-ng/rtl8188eus, commit `af3bf004`):
  * Its `join_ibss` ignores `mcast-rate` and `basic-rates` (`os_dep/linux/ioctl_cfg80211.c`,
    l. 3519–3572), so `iw … mcast-rate 1` would not work either.
  * But a fixed rate set through `/proc/net/rtl8188eu/<iface>/rate_ctl` overrides **every** data
    frame, broadcasts included, with fallback off (`hal/rtl8188e/usb/rtl8188eu_xmit.c`, l. 393–398).
    It is parsed as `"<hex rate> <fallback>"` (`core/rtw_debug.c`), and 0x00 is 1 Mb/s
    (`DESC_RATE1M`).
  * The file is compiled in by default (`CONFIG_PROC_DEBUG` in `include/autoconf.h`).
  * Building and loading that driver is external code as root on Blue 2, and so Mohamed's call.
    It is to be verified by a rate probe, as F124's probes were.
* ⚠️ **Path corrected in F125:** the driver's folder is `/proc/net/8188eu/<iface>/`
  (`DRV_NAME "8188eu"`, `include/autoconf.h`, l. 28), not `/proc/net/rtl8188eu/`.

## F125 — with the community driver and its rate fixed at 1 Mb/s, the TP-Link paces like a Pi 4; the Blue froze when the adapter left ad-hoc mode (2026-11-05)

> ⚠️ **CORRECTED the same evening (F126): Blue 2 did not freeze in its revert.** The revert
> completed (back on the home Wi-Fi, DHCP and NTP at 17:38:00.448), and then the board **reset**
> within about 30 s. The iwd start-up race then kept it off the LAN for about 77 minutes. The
> lines below about a freeze are kept as written; read F126 for what happened.

Probe 3 of the TP-Link as node 4 was disclosed and not scored
(`results/hw/channel24/probe4c_2026-11-05/`). It ran the community driver (aircrack-ng/rtl8188eus
`af3bf004`), built on Blue 2 with Mohamed's approval ("do it").

* **The setting took.** The board read back `FIXED CCK_1M 0x00 0` after `echo "0x00 0" > rate_ctl`.
* **It reaches the air.**
  * Offered 1 000 frames/s, the TP-Link's saturated cycle at both Pis, in both windows, was
    **1 963–1 964 µs** (span over sequence range) and 1 976–1 986 µs (span over frames
    received). Probe 2 gave 999.7 µs.
  * Stated before the run: 1.9–2.6 ms if the setting works, about 1.0 ms if not.
  * The Pi 4s' cycle is 1 945 µs (W1e), so the two chips pace within 1 %. Both are short of the
    standard's 2 224 µs.
* **The arithmetic agrees with 1 Mb/s.**
  * At 1 Mb/s the frame takes 1 864 µs on air, so the shortest possible cycle is 1 914 µs (with
    DIFS). The measurement leaves about 2.5 slots of backoff on average.
  * At 2 Mb/s (1 028 µs with the long preamble, 932 µs with the short) the cycle would need
    44–49 slots of backoff on average, beyond the first attempt's maximum of 31.
* **It waits rather than drops, like the Pis.**
  * Offered 22 000 frames, it sent 11 388 (10 918 late).
  * The driver counted `tx_packets` equal to the frames sent, with **`tx_dropped` 0**.
  * So the sequence numbers follow the air's pace, and the Pis' gaps (68–130 frames per window)
    are losses on the air.
* **Loss, reported and not scored.**
  * Saturated: 0.6–1.1 % at the Pis. W1e's one-sender saturated loss was 0.66–0.80 %.
  * At 50 frames/s: pi-A lost 1.55 %, pi-B 0.27 %. Probe 1, with the kernel driver, lost
    0.27–0.45 %. This is one window, so it is noted, not explained.
  * **What it received of pi-A (window 03) was lost** with the freeze below. By the byte count
    alone, the count had five digits.
* **The Blue froze when the session ended, during its revert, and stayed frozen until restarted.**
  * Its log lost exactly **177 bytes**. That equals the three lines written after window 03 (the
    receive summary with a five-digit count, "window 03 done", and
    `rate_ctl at end: FIXED CCK_1M 0x00 0`). No other sequence fits: a four-digit count gives
    176, and a reading of `RA` gives 160.
  * Window 03's files are 0 bytes, stamped 17:37:57.
  * Neither the revert nor the deadman logged anything.
  * At 17:52, a scan from pi-A found no ad-hoc beacons on channel 11.
  * **So it froze while the adapter was being taken out of ad-hoc mode.** Which step froze (rate
    back to auto, leave the cell, link down, or type change) is not known. The journal of that
    boot was truncated by the unclean stop and is unreadable.
  * The board's hardware watchdog is inactive (`watchdog0` inactive, `RuntimeWatchdogSec` off,
    `kernel.panic` 0), so a freeze lasts until the power is cut.
* **Two faults kept the Blue off the LAN; both are fixed and verified.**
  1. **A udev rename lost a boot race.** iwd had the adapter up at 53 s, udev reached it at 59 s,
     and a link that is up cannot be renamed. So the TP-Link took `wlan0` and the home Wi-Fi.
     **Fix:** the driver option `ifname=tplink0` names it at registration (`os_intfs.c`, l. 3061);
     systemd-networkd leaves it unmanaged.
  2. **iwd's start raced the TI radio.** iwd uses only a radio's default interface. When the radio
     was registered before its interface, iwd logged "No default interface for wiphy 1" and never
     connected it. This happened on all four restarts after the freeze.
     * Restarting iwd with both present connected it at once.
     * **Fix:** iwd starts after `sys-subsystem-net-devices-wlan0.device`, as `Wants=`, so it
       still starts if the radio never appears.
     * **Verified by a reboot:** on the LAN by itself at 19:18:49, connected 59 s after boot.

**What it changes.**
* **The TP-Link can be the model's station at 1 Mb/s.** This is the first fourth station in the
  kit, and the capacity ratio on hardware needs one (F120).
* **It cannot yet run a session.** Every session ends by taking it out of ad-hoc mode, and that is
  where the board froze. The freeze is to be root-caused (Law 3) before any registration counts on
  this station.
* The probe cost no registered measurement.

## F126 — Blue 2 did not freeze after probe 3: it reset seconds after its revert succeeded, most likely from its power supply. ⚠️ F125's "froze in the revert" is CORRECTED (2026-11-05)

Mohamed: "intensively find why". The diagnosis was run with his approval of a hardware watchdog
(30 s) and reboot on panic. Every step was disclosed and nothing was measured
(`results/hw/channel24/diag_freeze_2026-11-05/`).

**What happened at 17:38.**
* **The revert ran to the end.** Probe 3's boot (`8fe1d97c`) logs the Blue's own radio
  associating with the router at 17:37:59.9, DHCP at 17:38:00.16, and **the time server reached
  at 17:38:00.448**. That is its last entry: no shutdown and no kernel message follow.
* **A new boot (`bae4c597`) then starts from zero.** Its clock was restored from the last saved
  time, 17:38:00.
* **Probe 3's lost 177 bytes date the reset.** Their file size reached the card but their text
  did not, so the reset fell between about 17:37:58 and 17:38:27.
* **In that boot, iwd met the radio before its interface existed.** It logged "No default
  interface for wiphy 1" at 59.6 s, while the interface appeared at 59.8 s. So the board ran
  about 77 minutes off the LAN, with 730 journal entries and no fault logged.
* That is the race fixed in F125. I read the cut-off journal file as a freeze; it was a reset
  followed by a stranded boot.

**Why power is the leading suspect, and what is not known.**
* At the time, nothing in software could reboot the board. The hardware watchdog was inactive,
  `kernel.panic` was 0 (a panic hangs and does not reboot), and no shutdown was logged. **An
  abrupt reset is a hardware event**, and the supply is the first candidate.
* **Now Blue 2 runs from micro-USB power only, the PC's.** The TPS65217 status register reads
  0x84: USB input present (bit 2), 12 V input absent (bit 3), bits as in
  `include/linux/mfd/tps65217.h`. The ADC channels I take to be the battery and the jack read 0;
  that mapping is not verified.
* **What powered it during probe 3 is not known: Mohamed's "official supply".** Boot `b42c1d3a`
  ran without a break from 07:52 to 15:36, across his change to that supply. A swap of one
  micro-USB supply for another would have cut the power, so the barrel jack (12 V), plugged in
  while the PC's USB was still connected, is more likely. **To be confirmed by Mohamed.**
* **The TP-Link's USB port lost its 5 V twice:** `VBUS_ERROR … <AValid`, in 2 of the 18 readable
  boots. Both came while cables were being changed: at 14:39:38, around the change to the official
  supply, and at 19:03:06, during the restarts before the PC was connected; that time the TP-Link
  enumerated only 4½ minutes after boot. They may be plug-in transients rather than a weak supply.
* **On the PC's USB, about 14 exits from ad-hoc mode gave no reset, no freeze and no VBUS
  error**, each one read by its boot ID:
  * tests 1–2 (Blue alone);
  * replay 1 (probe 3's plan, the Pis present, 3 s between steps);
  * a 10-cycle loop (back to back, the TP-Link alone);
  * **replay 2, faithful to probe 3:** fresh boot, the TP-Link joining the Pis' cell, the same
    pace (516.9 against 516.6 frames/s), the exit back to back in 2.3 s.
* **Not shown:** a reset reproduced under probe 3's supply, or any supply voltage measured. The
  cause of the reset is open; power is the leading suspect, not a finding.

**Found on the way.**
* **The driver's join-or-create rule** (`rtw_do_join`, `core/rtw_ioctl_set.c`, l. 99–151) decides
  from its list of earlier scan results, not from what is on the air:
  * an empty list (a fresh boot) makes it scan, then join the cell found;
  * a non-empty list makes it pick from the stale list, and with no match it **creates** a cell
    without scanning.

  So after any earlier ad-hoc use, the TP-Link may found its own cell (BSSID `02:11:87:…`) and
  the Pis merge into it (replay 1). The driver ignores a BSSID given to `iw ibss join`. A session
  must start it from a fresh boot, or log the BSSID it joined.
* **A driver defect on the creator path.** `rtw_cfg80211_ibss_indicate_connect` reads the channel
  (l. 964) before it fills in the network it created (l. 979). On the first cell created after a
  boot it reports channel 0, and cfg80211 rejects it with `WARN_ON(!channel)` (`net/wireless/ibss.c`,
  l. 69, v5.10.168). Seen once, in test 1; harmless to traffic.
* **Alone in its own cell, the TP-Link was not paced.** It accepted 1 000 frames/s with
  `rate_ctl` fixed at 1 Mb/s, so its frames were not going out at 1 Mb/s, or not at all. With
  peers present it paced at 1 Mb/s every time. Unexplained; it matters only for a cell with no
  other station.

**What it changes.**
* F125's conclusion that the TP-Link cannot yet run a session rested on a freeze in the revert,
  which did not happen. **Remaining before any registration counts on the TP-Link: one
  unexplained reset.** The next steps are to learn probe 3's supply from Mohamed, then try to
  reproduce the reset under it, with the boot ID read after every exit.
* Blue 2 now has a hardware watchdog (30 s) and reboot on panic. A hang no longer lasts.

**F126, addendum (same night): probe 3's supply confirmed, and two statements above corrected.**
Mohamed: probe 3 ran on **a 5 V micro-USB adapter** (his "official supply"), not the 12 V jack.
* ⚠️ **Wrong above:** "boot `b42c1d3a` ran without a break from 07:52 … so the barrel jack is more
  likely". 07:52 was a clock restored from a saved timestamp. By its uptime (3 552 s, ending
  15:37:39) that boot began at about 14:38:28, at the change to the adapter.
* ⚠️ **Wrong above:** "the TP-Link enumerated only 4½ minutes after boot". It was 68 s; that too
  was a restored clock.
* **The same error twice:** wall-clock times inside a boot whose clock was restored. Times within
  a boot are now read by uptime.
* **Corrected tally, by uptime:**
  * **On the 5 V adapter (14:38–19:04):** 2 of its boots logged `VBUS_ERROR … <AValid` on the
    TP-Link's port, at 71.4 s and 67.6 s. In each, the TP-Link enumerated only then (72 s and
    68 s), against about 7 s in clean boots. Probe 3's reset came in this period.
  * **On the PC's USB (from 19:05):** 3 boots with no VBUS error, and about 14 exits from ad-hoc
    mode with no reset.
* **The supply is now the leading suspect for the reset**: every power anomaly on record fell on
  the 5 V adapter. It is still an association. A reproduction on the adapter, or its voltage
  measured, would make it a finding.

**F126, second addendum (same night): the reset does not reproduce on the 5 V adapter either; its
cause is undetermined.** Mohamed reset Blue 2 onto the adapter at about 20:53 for the test.
* **The boot was clean.** The TP-Link enumerated at 7.0 s, with no VBUS error.
* **Replay 3 was faithful.** A fresh boot; the TP-Link joined the Pis' cell (`c2:1f:e7:…`); its
  cycle was **1 961.9–1 962.8 µs** (probe 3: 1 963–1 964); the exit ran back to back in 2.3 s.
  No reset.
* **The 10-cycle loop gave 10 clean exits.** No reset and no VBUS error; the boot stayed
  `8beb5ee8` throughout.
* **Tally: one reset in 26 exits from ad-hoc mode.**
  * 1 of 12 on the adapter, 0 of 14 on the PC's USB. Fisher's exact test gives p = 0.46, so **the
    reproduction does not support the supply as the cause.** The addendum above, which made it
    the leading suspect, went beyond its evidence.
  * VBUS errors: 2 of about 7 adapter boots, 0 of 3 PC boots; just as weak.
* **What stands.**
  * The reset was real and a hardware event (watchdog off, `panic=0`, no shutdown logged).
  * It is rare: about 4 % of exits, with an interval far too wide to rest a rate on.
  * It came seconds after the Blue's own radio restarted.
  * Its cause is undetermined. Measuring the supply voltage during exits (the INA219 rig) is the
    remaining test that could settle the power question.
* **Replay 1's slower cycle (2 006–2 011 µs) is not the instrumentation.** Replay 3 carried the
  same instrumentation and paced as probe 3 did. The remaining difference is that the TP-Link had
  **created** the cell in replay 1. Its pace as creator is untested; in a session it must join.
* **What it means for a session with the TP-Link.** The reset has struck only during the exit,
  after the windows. With the watchdog and the iwd fix, the board now comes back by itself. The
  safeguards a registration would need:
  1. Write each window's files to the card (`sync`) before the next window, and before the exit.
     Probe 3 lost window 03's files for lack of this.
  2. Log Blue 2's boot ID before and after every window; a window across a change is unusable.
  3. Start the TP-Link from a fresh boot and log the BSSID it joined. `02:11:87:…` means it
     created its own cell, which voids the session.

## F127 — on four real radios the contention model holds at N = 4 and AUTHBC's capacity crossing lands within 7 % of the model; the ratio is not measured, because the stronger sender wins collisions (W1f; 2026-11-05)

`predictions/W1f.md` (registered at `prereg-W1f`, `cd85eeb`, before any window), session
`results/hw/channel24/w1f_2026-11-05/`.
* **The stations:** pi-A, pi-B, the Pi 3 and the TP-Link on Blue 2 at `rate_ctl` 1 Mb/s, side by
  side.
* **The session was valid:**
  * all 78 windows usable;
  * node 4 in the Pis' cell at 1 Mb/s throughout, with no reset;
  * bracket 1 941–2 470 µs, all in the band;
  * b = 0.0996 %.
* **Contention at N = 4: 3 of 3 inside their bands:** 0.86×, 0.75× and 0.65× of the model at
  65, 91 and 111 frames/s per board.
* **AUTHBC's four-board crossing: 31.57 against the model's 29.50 (+7.0 %), inside ±10 %.**
* **Per-record's: not determined.** Its curve stays above 0.95 at the grid's last point (9.5,
  every window 0.9505–0.9538), which is 3.5 % short of overload. **The ratio is therefore not
  measured.** It is below 31.57 / 9.5 = 3.32 if the per-record crossing is above 9.5, and has no
  lower bound from these data.
* **Every loaded point lies above the model, 14 of 14,** and the cause is visible in the raw
  files: **loss depends on the sender, not on the receiver.**
  * At A32: pi-A's frames are lost at 8.3 %, pi-B's at 7.7 %, the Pi 3's at 4.9 % and the
    TP-Link's at 1.5 %, nearly equally at each receiver. The order is the same at every load.
  * Without capture, a collision loses every frame involved at every receiver, and equal senders
    lose alike.
  * The 5.6× spread means collisions are won by particular senders: **capture by the stronger
    sender** (the TP-Link has an external antenna, the Pis on-board ones). A collision then costs
    one frame, not two, matching the 0.65× at high load.
  * The model has no capture.
  * Transmit power and antenna gain were not measured, so capture is the reading the pattern
    supports, not a measurement.
* **It agrees with what came before:** F73's Pi 4 pair at 5 GHz (0.56× at high load), and W1e's
  high-load points (0.81–1.06×).

**What it changes.**
* **The contention model now holds on hardware at N = 2, 3 (W1e) and 4 (here).**
* **One capacity crossing is measured on hardware**, within 7 % of the model and above it.
* **The departure has one direction.** Real radios of unequal strength deliver more than the
  model near the crossing, so simulated capacities err low, not high, on that count.
* **The ratio on hardware stays open.** Measuring it needs the per-record curve bracketed below
  overload (a grid of 9.6–9.8, loads 0.97–0.996), or senders of equal strength. Either is a new
  registration and Mohamed's call.
* **Blue 2: no reset in this session or its pilot,** now one in 28 exits from ad-hoc mode (F126).

**F127, addendum (2026-11-06): equalising the senders, what the drivers allow.** Mohamed chose to
test the capture reading by making the senders equal (W1g).
* **The TP-Link's power cannot be set in software.** In its driver, `iw … set txpower` and
  `/proc/…/tx_power_offset` are both stored and never applied (`ioctl_cfg80211.c`, l. 3957–3990;
  `adapter->power_offset` is only zeroed, set and printed). It can only be weakened by placement.
* **The Pis' power can be set.** brcmfmac writes the firmware's `qtxpower` with its override flag.
* The calibration rule was fixed before any calibration run:
  `results/hw/channel24/w1g_cal_2026-11-06/PROTOCOL.md`.

## F128 — W1g is void: the balance did not survive a reboot of Blue 2, and the Pi 3 drifted out of its rate band; this kit cannot measure the ratio (2026-11-06) ⚠️ CORRECTED in its addendum: the cause is UNDETERMINED (Blue 2 was later found displaced; when it moved is unknown); the reciprocity argument and "cannot measure" are retracted

`predictions/W1g.md` (registered at `prereg-W1g`, `26f3ba8`), session
`results/hw/channel24/w1g_2026-11-06/`, calibration `results/hw/channel24/w1g_cal_2026-11-06/`.

**The calibration first.**
* Three runs at the A31 rate reached the pre-set balance rule (sender spread 1.30×: the TP-Link at
  90 cm, pi-B at 8 dBm).
* But total loss stayed **0.59–0.65× of the model** (4.58–5.00 % against 7.70 %).
* Equal per-sender means do not remove capture: each receiver keeps its own strongest sender.
  That made the rule in `PROTOCOL.md` the wrong proxy, my error, stated before the session.
* Mohamed chose a re-scoped W1g: the ratio measured with capture present, the grid moved to
  bracket both crossings.

**The session was void, by two registered conditions.**
* **The balance failed (V5): spread 5.08×.** The TP-Link's frames were lost at 1.2 % against the
  Pis' 4.7–5.9 %, dominant at every point.
  * Its reception of the Pis was as in calibration 3, so, by reciprocity, it did not move: **its
    transmit strength changed between boots** (calibration 3 and the session, each from a fresh
    boot).
* **The bracket failed (V1).** The Pi 3's cycle after the session was 2 780 µs (band ≤ 2 600).
* **The Pi 3 drifts across the day.** Before / after: 2 293 / 2 358 µs (W1e, 13:34), 2 357 /
  2 470 µs (W1f, 21:46), 2 509 / 2 780 µs (W1g, 03:48). Not heat, not power (46 °C, not
  throttled); cause unknown.
* **Reported:** neither curve crossed 0.95 inside the grid (A32 0.952, P9.75 0.951). Both
  crossings lie within about 1 % of overload on these radios.

**What it changes.**
* **The ratio cannot be measured on hardware with this kit:**
  * capture cannot be removed with these radios;
  * the balance that reduces it does not hold across a reboot of the TP-Link's host;
  * one of the four stations drifts out of its rate band within hours;
  * on these radios both crossings sit at the edge of overload, where the method is weakest
    (W1b).
* **The hardware results stand as F123 and F127.** The contention model holds at N = 2, 3 and 4
  on real radios. AUTHBC's four-board crossing is measured within 7 % of the model. Capture is the
  dominant departure, in the direction in which simulated capacities are conservative.
* **A hardware ratio would need four identical radios** with transmit power that can be set and
  holds (a purchase), or a testbed.


**F128, addendum — ⚠️ CORRECTED (2026-11-06, morning): the cause of the imbalance is
undetermined.**

**What is new.** At about 08:25 Mohamed found **Blue 2 and its dongle displaced closer to the
Pis**, and restored them to 90 cm. When they moved is unknown: any time after about 03:00.
* Blue 2's own radio (the TI chip) logs the home router's signal at each reconnect: −79/−80 dBm
  through calibration (03:04–03:25), −78 at W1g's boot, −79 just after W1g. That would argue
  against a move before W1g.
* But the same signal went from −90 to −74 dBm between 08:28 and 09:00 across a power-cycle with
  nothing moved. So it cannot date a move.

**Retracted:**
* **The reciprocity argument.** The inference was invalid.
  * When the TP-Link receives, only the Pis' frames compete, and with the Pis 10–15 cm apart their
    relative strengths barely change when the TP-Link moves.
  * Its unchanged reception could not exclude a move.
* **"Its transmit strength changed between boots"**, stated as the finding. Two explanations
  remain, neither established:
  * (a) Blue 2 and its dongle had moved before W1g;
  * (b) the TP-Link differed between boots.
* **"This kit cannot measure the ratio."** Two of its four reasons are unproven:
  * "the balance does not hold across a reboot" is (b);
  * "both crossings within about 1 % of overload" was measured with the TP-Link dominant. In the
    balanced calibration 3, loss at A31 was 5.0 %, which puts V ≈ 0.95 near A31.

**What stands:**
* the void, on V5 and V1;
* capture cannot be removed;
* the Pi 3 drifts, and a reboot is the untested remedy.

**Lessons:**
* Before using a measurement to exclude a cause, ask whether that cause would have changed the
  measurement.
* A fact found later (a displacement) is not a cause until its time is known. I first wrote "the
  move explains it", and caught that before committing, by checking what could date the move.

**Next.** Mohamed asked to try again: W1h (`predictions/W1h.md`) runs W1g's session only after a
balance gate on the session's own boot and placement. That covers both (a) and (b).

## F129 — the Pis broadcast at 6 Mb/s in their first ad-hoc session after a boot, at 1 Mb/s in later ones; and no board can be reached during a session (W1h pilot and diagnostics; 2026-11-06)

`results/hw/channel24/w1h_pilot_2026-11-06/` and `results/hw/channel24/diag_rate_2026-11-06/`.
Both are disclosed, not scored.

**What the pilot showed.** In its first 12 windows, run after the Pis were freshly rebooted, each
Pi sent **600.0 frames/s of 145 B with nothing late or dropped**, and the receivers got 13 043–13 199
of 13 200.
* At 1 Mb/s a 145 B frame takes about 1 860 µs on air, so 600/s is impossible there.
* In every earlier session the Pi 4s were channel-limited at about 520/s, and the Pi 3 at
  405–442/s.

**The diagnostics: the rate from two frame sizes.** Each Pi sent alone, saturated, once with 145 B
and once with 1 000 B of payload. The difference in cycle is the 855 extra bytes on air
(`rate_from_sizes.py`).

| run | Pis' uptime | ad-hoc session on that boot | rate (pi-A / pi-B / Pi 3) |
|---|---|---|---|
| t0 | 15 min | 2nd (after the pilot) | 0.98 / 0.97 / 1.01 Mb/s |
| t1 | 1 min | 1st | **5.96 / 5.98 / 6.13 Mb/s** |
| t2 | 6 min | 2nd | 0.97 / 0.97 / 1.02 Mb/s |

* In t1 the 145 B cycle was 353 µs: an OFDM frame at 6 Mb/s.
* So the Pis' **first ad-hoc session after a boot broadcasts at 6 Mb/s; later sessions use
  1 Mb/s.** A time threshold between 2½ and 6 minutes after boot would also fit; the session
  order is the simpler reading.
* Node 4 was absent in t0–t2, so it is not the cause.
* The mechanism is inside the firmware. brcmfmac ignores `basic-rates` and `mcast-rate` (F124
  addendum). The router's basic rates are 1, 2, 5.5 and 11 Mb/s.
* Rate cannot be set here; only its effect can be checked.

**What it means.**
* **Every earlier scored session is unaffected.** Each passed its registered rate checks, before and
  after, at 1 Mb/s (W1d–W1g). A session at 6 Mb/s would fail them (1 666 µs at 600/s, below the
  1.9 ms band).
* **Rebooting the Pis before a session would void it.** After a Pi boots, one ad-hoc session must run
  first, disclosed and not scored.

**And: no board can be reached during a session.**
* The Pis' only link is the ad-hoc cell.
* Node 4's kit takes Blue 2's own radio off the air for the session, as its header says.
* I had checked that Blue 2's SSH server allows forwarding, but not that Blue 2 stays on the LAN
  during a session. The pilot's mid-session fetch therefore failed, and the W1h gate is read after
  the attempt (Mohamed's choice).

**Also this morning.** Blue 2 did not rejoin the LAN after one reboot. Its journal, selected by boot
ID, shows its radio scanning without ever finding the router, at a time it read the router at
−90/−92 dBm. A power-cycle brought it back (−74, then −69 dBm).

**F129, addendum (2026-11-06, 14:16): the cell's creator sets the rate, not every fresh Pi.**
* The Pi 3 alone was rebooted (14:07) and ran its first ad-hoc session after the boot in W1h's
  preflight: **1 Mb/s** (2 192.5 µs, channel-limited). pi-A and pi-B were warm, and the cells
  are created by pi-A, launched first.
* In both 6 Mb/s runs (the pilot, t1) all three Pis were fresh.
* Time since boot does not explain it. The pilot joined at about 3½ minutes of uptime and ran at
  6 Mb/s; the Pi 3 joined at about 3½ minutes now and ran at 1 Mb/s.
* **Reading:** a cell created by a Pi in its first ad-hoc session after a boot runs its broadcasts
  at 6 Mb/s; Pis that join it take its rate. Two cases each way; the mechanism is in the firmware.
* The preflight's check 1 covers every case.

**F128, a further reading (2026-11-06, 14:16).** At the placement Mohamed restored, three Blue 2
boots gave the TP-Link's frames 1.17 %, 1.17 % and 1.20 % loss at A31/G31 (W1g, W1h attempt 1,
W1h preflight). The calibration runs gave 3.19–4.46 %.
* The TP-Link shows no sign of a per-boot difference.
* The difference from calibration is in the geometry, of which the displacement found at 08:25 is
  one known change.
* When the geometry changed stays unknown (F128 addendum).

## F130 — W1h is void by a hair: its balance held at the gate (1.43×) and not at the session's own A31 windows (1.55×); every other condition held (2026-11-06)

`predictions/W1h.md` (registered at `prereg-W1h`, `0bdb157`, with two deviations Mohamed approved:
Blue 2 at about 120 cm, and pi-A held at 8 dBm like pi-B). Session
`results/hw/channel24/w1h_2026-11-06/a2/w1h_2026-11-06_a2/`.

**What it took to reach balance.**
* At 90 cm the TP-Link dominated on every boot: 1.17 / 1.17 / 1.20 % against the Pis'
  2.9–6.4 % (F128).
* At 120 cm it lost 6.30 %, and the spread moved among the Pis: pi-A 3.21 % against the Pi 3's
  6.34 %.
* With pi-A at 8 dBm the preflight read 1.499× (GO).
* The 3-minute preflight (Mohamed's rule) stopped three long runs before they started.

**The session.** The gate said GO at 1.433×, so it was the session.
* **It was void on V5:** the session's A31 spread was 1.549×, with all four of its windows
  1.53–1.63×.
* Between the gate and A31 (12 minutes), pi-A's frames went from about 5.2 % lost to 4.1 %.
* **Every other condition held:**
  * the rate checks, the Pi 3 at 2 592 µs before and 2 489 µs after;
  * b = 0.19 %;
  * node 4's join and rate;
  * both Pis' power.

**Reported, not scored** (void):
* the AUTHBC crossing 30.99 (model 29.50);
* the per-record crossing 9.33 (model 8.93);
* the ratio 3.32 (model 3.30, band 2.974–3.635).

An independent script agrees exactly. These numbers support no claim: the session failed a
condition fixed before it ran. **The rule is not widened after the fact.**

**What it shows.**
* Balance within 1.5× is reachable on these radios only near the rule's edge. It drifts by about
  0.1× within half an hour, so the 1.5× rule is met or missed by chance.
* A re-run needs a new registration with a rule fixed in advance. Mohamed's decision.

## F131 — W1i: the adaptive preflight did not tune; at 10–15 cm the senders' balance moves less with power than it wanders between runs (2026-11-06)

`predictions/W1i.md` (registered at `prereg-W1i`, `b7d5e37`; one deviation approved by Mohamed, a
retry after a join-ping NO-GO). Folders `results/hw/channel24/w1i_2026-11-06/tune1`–`tune5`.

**The run.**
* Five tuning preflights at Blue 2's 120 cm placement, from (pi-A 800, pi-B 800, Pi 3 auto)
  through (400, 600, auto).
* Spreads: 1.442 (NO-GO on node 4's join ping), 1.320, 1.411, 1.488, and **1.239** (NO-GO on
  check 7, a receive-side loss at node 4 in one window).
* **No long run started; nothing scored.**

**What it shows.**
* **The balance wanders by more than one 2 dB step moves it.** At a single setting the spread read
  1.32–1.55× over two hours, and pi-A's loss 4.1–5.8 %.
* **Power has a weak effect.** −15 dB on pi-A moved its loss from about 3.2 % to about 5.0 %.
* **The Pi 3 is the weakest sender at every setting**, and the software cannot raise it.
* **A reading, not tested:** the boards sit within about one wavelength of each other (12.5 cm at
  2.4 GHz). There, coupling depends on exact positions and orientations rather than on distance
  and power. That would fit both the weak power effect and the drift.

**What it changes.** Balance by software alone is not reliable at this geometry. A physical layout
(spacing, symmetry, fixing) is the open lever; it would need a new registration (Mohamed).

## F132 — W1j: the AUTHBC / per-record ratio measured on four real radios is 3.28, against the model's 3.30; both crossings inside their bands (2026-11-06)

`predictions/W1j.md` (registered at `prereg-W1j`, `bb2dd437`, before the run). Session
`results/hw/channel24/w1j_2026-11-06/w1j_2026-11-06_run/`.

**Setup.**
* The four boards on a 1 m square, the Pi 3 moved 35 cm inward.
* pi-A held at 6 dBm, the Pi 3 at 11 dBm, pi-B at default.
* 802.11b at 1 Mb/s, channel 11.
* The layout and powers were found by short preflights the same evening (disclosed).
* Moving the Pi 3 inward also cured its slow sending (F131's square readings): it is slow whenever
  it sits far from the Pi 4s.

**The result: valid, every registered condition held.**
* Gate 1.092×; the session's A31 spread 1.208×; b = 0.22 %; all eight rate checks in band.
* **The AUTHBC crossing: 30.48** (model 29.50, band 26.55–32.45).
* **The per-record crossing: 9.29** (model 8.93, band 8.04–9.82).
* **The ratio: 3.280** (model 3.304, band 2.974–3.635; −0.7 %).
* An independent script agrees exactly.

**What it shows.**
* **On real radios both crossings sit 3–4 % above the model,** because capture lowers loss (F127).
* **The ratio, the paper's claim, is unchanged by capture to within 1 %.**
* With F123 (contention holds at N = 2, 3 and 4 on real radios) and F127 (AUTHBC's crossing at
  four boards), the hardware now backs the ratio, within its limits:
  * 802.11b at 1 Mb/s;
  * four boards mapped to many by A12;
  * one session;
  * capture present and balanced.

**How it got here: four sessions.**
* W1g was void (the balance, cause undetermined).
* W1h was void by a hair (1.549×).
* W1i had no session (power alone could not balance a 10–15 cm cluster).
* **The layout made the difference:** the 1 m square, plus the Pi 3 nearer the others. The 3-minute
  preflight (Mohamed's rule) found each fault in about 8 minutes instead of 30.

## F133 — W1k: the hardware ratio repeats, 3.272 against W1j's 3.280 (2026-11-06)

`predictions/W1k.md` (registered at `prereg-W1k`, `269588c5`): W1j's session again, on the same
setup, untouched.
* **Valid, every scored claim held.**
  * The crossings: 30.67 / 9.37 (W1j 30.48 / 9.29).
  * **The ratio 3.272** (W1j 3.280, model 3.304).
  * **The repeat within −0.26 %** (registered rule ±5 %).
  * V5 1.149×, b 0.52 %.
* **One control window read 2.58 %.** Without it b would be 0.22 %, and the ratio 3.273: it moves
  by 0.04 %.
* **What it shows:** the four-radio ratio is repeatable on this setup, at 3.27–3.28 against 3.30.
  It is two sessions on one setup, not a sample of setups.

**F114, addendum — ⚠️ CORRECTED (2026-11-06): the middle corrected ratio is 0.80, not 0.81.**
F114 gave the two-radio ratios against the corrected model as 1.14 / 0.81 / 0.57. Generated from
the unrounded values (`analysis/paper_numbers.py`, `hwPool*Corr`) they are 1.138 / 0.802 /
0.567, that is 1.14 / **0.80** / 0.57. "0.81" came from dividing the already rounded 0.79 by
(1 − 0.0195): rounding twice. The paper's Q9 footnote prints the generated values. A first attempt
at generating them used the file's own re-run of the model (0.27 % against the registered 0.29 %
at 124/s) and gave 1.23 / 0.83 / 0.58. That divided by a different simulation sample, not by the
registered prediction with only the defect removed. It was caught by comparing with F114 before
anything was printed.

## F134 — W3a: loss measured on air is no harder on the design than the paper's generated processes; length dependence is far weaker than the bit-error model for long frames, and about as modelled at AUTHBC's size (2026-11-07)

`predictions/W3a.md` (registered at `prereg-W3a`, `d5794428`). Three sessions, pi-A three walls
away at 10 / 4 / 1 dBm, 802.11b 1 Mb/s. Every frame was traced at pi-B, the Pi 3 and the TP-Link
(`bcast_rx.py` keeps the sequence numbers since `43a2f1a4`), and replayed through `LeanReceiver`.
* **Valid, all three claims held:**
  * real loss hurts dependent frames no more than independent loss (V(r = 4) 0.847 against
    0.833);
  * AUTHBC as built loses exactly its own frames (9/9 traces);
  * long frames lose 2.0× the one-record frame against the bit-error model's 5.0×.
* **Reported:**
  * AUTHBC's frame loses 1.24× the one-record frame (95 % interval 1.06–1.45, bootstrapped over
    paired cycles), against the model's 1.14;
  * loss swings by factors of 2–10 between 22-second windows;
  * independent to mildly bursty within a window (mean bursts up to 1.76 frames).
* **What it changes.** "No loss was measured on air" can narrow to this link and setting. The
  length-dependent weak spot is confirmed on air at about the modelled size, not worse.
* **A method note:** with windows this unlike each other, a per-frame interval would have
  overstated the certainty. The penalty's interval is over cycles.

**Addendum, 2026-11-07, writing W3a into the paper and thesis.** Two of the *reported* figures
above, and in W3a.md's outcome, were wrong. No scored claim moves. Both were caught by the
Validate-Results comparison against the outcome's own table.
* **"Mean bursts up to 1.76 frames"** stands. The outcome's range at the higher powers, "1.01–1.15
  against 1.00–1.07", does not.
  * It mixed two sets: its lower end came from the traces at p̂ ≥ 1 %, its independent range from
    all traces.
  * It left out the TP-Link's A trace at 4 dBm, 1.383 against 1.072.
  * Over the claims' set: **1.01–1.38 against 1.03–1.07**, all but that one at most 1.15.
* **The A trace nearest 5 % is 4.70 %, not 4.71 %** (207 of 4 400 = 4.7045 %). The score's line
  printed `p_hat`, already rounded to five places, at four: 0.047045 → 0.04705 → 0.0471. This is
  F114's double rounding again.
  * My first macros did the same to the loss table: 196/4400 = 4.4545 % printed as 4.46.
  * `on_air()` now computes every loss from the counts and refuses a three-place value whose
    third place is 5.
* **Written in:**
  * the paper's §3.2 "Loss on Air" and Limitations "Loss Models";
  * the thesis's `sec:loss-air` (the full loss table) and appendix B row 13.
  * The interval of the length penalty is re-drawn exactly (1.242, 1.062–1.448) from
    `results/raw/w3a_w3a_2026-11-06_cycles.csv` by `w3a_loss.length_penalty_bootstrap`. That is
    reporting added after the outcome, tested in `tests/test_w3a_loss.py::TestTheReport`.

## F135 — C5 as first specified cannot run: at 802.11a 6 Mb/s with constant received power, ns-3 receives a frame perfectly or not at all (2026-11-18)

`ns3/probe_noise_loss.py` → `results/raw/c5_noise_probe.csv` and `c5_noise_probe_rates.csv`.
* **The runs:** two stations, 50 frames/s, 20 simulated seconds, through the audit twin. Every
  link is fixed at one received power (`--rxPowerDbm`, FixedRssLossModel), with no fading, in the
  published PHY.
* **Every lost frame is counted by cause** (`--traceRx=1`): a decode error after a detected
  preamble, or a drop with its ns-3 reason.

**What the probe found, at 6 Mb/s, for 173 B and 425 B frames (1 998 frames each):**
* **from −70.0 to −81.9 dBm: zero decode errors.** The only losses are the 4 per run from the two
  stations' own collisions (ns-3 reasons 4, TXING, and 24, SIGNAL_DETECTION_ABORTED_BY_TX);
* **at −82.0 dBm and below: every frame lost** to reason 9, PREAMBLE_DETECT_FAILURE.

**Why, from the source** (ns-3.48):
* **Detection** (`threshold-preamble-detection-model.cc`:31–40): a preamble is detected only if
  its SNR is at least 4 dB and its RSSI at least −82 dBm.
* **Noise** (`interference-helper.cc`:408–413; `wifi-phy.cc`:186–197): F·k·290 K·B with
  RxNoiseFigure F = 7 dB and B = 20 MHz, that is −93.966 dBm. The PHY reports the same value
  (`--traceRx=2`).
* **So the weakest frame the PHY detects has an SNR of at least 12.0 dB.**
* **The error model**, `TableBasedErrorRateModel` (`yans-wifi-helper.cc`:76;
  `table-based-error-rate-model.cc`:139–240), gives a 6 Mb/s (BPSK ½) frame at 12 dB a loss below
  its precision floor, which it sets to 0. `ns3/authbc-per.cc` calls that model and gives exactly
  0 at −81.9 dBm for both sizes.
* **At 6 Mb/s the decoding threshold therefore sits below the detection floor.**
* **Also from the source:** the model takes its loss from a 32 B table below 400 B and a 1 458 B
  table from 400 B on (`SizeThreshold`), then scales it by 1 − (1 − PER)^(size/table size)
  (lines 226–233). "Size" is the payload chunk's bits over 8, including service, tail and pad.

**At the higher 802.11a rates** (`c5_noise_probe_rates.csv`, −82 … −64 dBm in 1 dB steps):
* **24 Mb/s:** no decode errors;
* **36 Mb/s:** decode errors only at −81 dBm (173 B: 15 of 1 998);
* **48 Mb/s:** 1.6 % (173 B) and 3.7 % (425 B) at −77 dBm;
* **54 Mb/s:** 3.25 % and 8.1 % at −76 dBm.

**What it changes.**
* **Rule R5 (an interior best batch) needs a range of received power in which loss grows with
  frame length.** With constant power at 6 Mb/s, ns-3 has no such range. The batch is then bounded
  only by the deadline and the payload, and R5 does not apply.
* **This is a statement about the conditions of R5, not a failure of it.**
* **C5 is respecified** by work package D of `docs/prompts/CAPTURE_PROMPT.md` (Mohamed,
  2026-11-18):
  * D1 at 48 Mb/s with constant power (`predictions/UC5D1.md`);
  * D2 at 6 Mb/s with per-frame Nakagami fading.

## F136 — C5's setting D2: with per-frame fading at 6 Mb/s, ns-3 still receives a frame perfectly or not at all; the length dependence measured on hardware cannot come from ns-3's channel (2026-11-18)

`ns3/c5_d2_probe.py` → `results/raw/c5_d2_probe.csv`.
* **The runs:** two stations, 802.11a 6 Mb/s, the published PHY and detection model, and
  Nakagami m = 1 (Rayleigh) fading on every link (the twin's `--nakagamiM=1`). Mean powers −70,
  −66.84 and −64 dBm; frames of 146, 173, 281 and 425 B; 3 seeds × 100 s each, about 30 000
  frames per cell.

**What it found:**
* **zero bit errors** in every cell;
* **all loss is frames faded below the −82 dBm detection floor,** plus the 0.04 % faded below the
  −101 dBm receiver sensitivity, which ns-3 drops without any trace;
* **the loss is the same at every length:** at −66.84 dBm, 2.81 % for every size.
* It is 2.81 % against 3.00 % for an exact exponential tail (−1.9 σ; −2.3 σ pooled over 13
  seeds). That is borderline and not established. The draw is an exact exponential in the source
  (`ErlangRandomVariable`, k = 1; `random-variable-stream.cc`:1146–1159).

**The reason.**
* **ns-3 draws the fading once per frame and link,** and holds it over the frame
  (`NakagamiPropagationLossModel::DoCalcRxPower`, `propagation-loss-model.cc`:687–735).
* **So each frame has a single SNR.** Above the floor that SNR is at least 12 dB, where a 6 Mb/s
  frame has no bit errors (F135). Below the floor the frame is not detected.
* **A frame is either error-free or undetected, at any mean power,** and no length dependence can
  arise.

**What it changes.**
* **Rule R5 has no length-dependent loss to act on in ns-3 at 6 Mb/s,** with fading or without.
  D2 is recorded with this probe and has no capacity runs (Mohamed, 2026-11-18).
* **The length dependence measured on hardware must come from something else.** W3a measured
  long frames losing 2.0 times the one-record frame at 802.11b 1 Mb/s (F134). That has to come
  from variation within a frame, such as interference or fading over the frame's duration, which
  ns-3's channel does not model.
* **The best batch for the hardware is therefore predicted from W3a's measured loss, not from
  ns-3** (`analysis/c5_hardware_link.py` → `results/raw/c5_hardware_bestbatch.csv`).


## F137 — the event model of ns-3's rule (`dcf_ns3rule`) loses far less than ns-3 at 2–3 stations; rule A's simulation tracks ns-3 there (2026-11-20)

**Found by a missed expectation.** U-FS expected the finite-station form to fail at N = 3, because
against `authbc.sim.dcf_ns3rule` it lay 1.57–1.62 times too high. It held 12 of 12 against ns-3
itself (`predictions/UFS.md`). An unregistered diagnostic then ran ns-3 at the event comparison's
own cells:
* 802.11b 145 B and 802.11a 1 400 B;
* N = 2, 3; u = 0.3–0.85;
* 10 seeds of 100 s, as the comparison ran;
* `results/raw/diag_smalln_*`.

| PHY, frame | N | u | ns-3 loss | rule A ÷ ns-3 | `dcf_ns3rule` ÷ ns-3 | finite-station ÷ ns-3 |
|---|---|---|---|---|---|---|
| 802.11b, 145 B | 2 | 0.3 | 0.00112 | 0.79 | 0.14 | 0.75 |
| 802.11b, 145 B | 2 | 0.5 | 0.00235 | 1.10 | 0.33 | 0.65 |
| 802.11b, 145 B | 2 | 0.7 | 0.00587 | 1.21 | 0.42 | 0.39 |
| 802.11b, 145 B | 2 | 0.85 | 0.02124 | 1.17 | 0.73 | 0.14 |
| 802.11b, 145 B | 3 | 0.3 | 0.00183 | 1.09 | 0.65 | 1.05 |
| 802.11b, 145 B | 3 | 0.5 | 0.00512 | 1.03 | 0.72 | 0.87 |
| 802.11b, 145 B | 3 | 0.7 | 0.01267 | 0.97 | 0.65 | 0.66 |
| 802.11b, 145 B | 3 | 0.85 | 0.03215 | 1.05 | 0.79 | 0.38 |
| 802.11a, 1400 B | 2 | 0.3 | 0.00110 | 0.87 | 0.22 | 0.65 |
| 802.11a, 1400 B | 2 | 0.5 | 0.00240 | 1.31 | 0.47 | 0.54 |
| 802.11a, 1400 B | 2 | 0.7 | 0.00587 | 1.29 | 0.52 | 0.33 |
| 802.11a, 1400 B | 2 | 0.85 | 0.01411 | 1.26 | 0.52 | 0.18 |
| 802.11a, 1400 B | 3 | 0.3 | 0.00263 | 0.95 | 0.57 | 0.90 |
| 802.11a, 1400 B | 3 | 0.5 | 0.00670 | 1.06 | 0.74 | 0.88 |
| 802.11a, 1400 B | 3 | 0.7 | 0.01551 | 1.11 | 0.76 | 0.74 |
| 802.11a, 1400 B | 3 | 0.85 | 0.03207 | 1.04 | 0.73 | 0.54 |

* **Rule A's simulation** (the loop of Mohamed's `closed_form_model.simulate`) lies
  **0.79–1.31** of ns-3's loss.
* **`dcf_ns3rule` lies 0.14–0.79.** It is up to seven times too low at N = 2 and
  low load, where the detection window is nearly the only mechanism.
* **The 2026-11-17 audit's equivalence** (both rules give 18 capacities within 0.40 %) was found
  at the crossings, with many stations. **It does not extend to small N.**
* **Cause: not established.** The likeliest place is how `dcf_ns3rule` treats an arrival to an
  idle medium, which ns-3 sends DIFS after it arrives. In rule A, and apparently in ns-3, that
  arrival is exposed for 2δ to another station's start; in `dcf_ns3rule` it is exposed for much
  less. Not tested.

**What it changes:**
* **For small-N comparisons, rule A's simulation and ns-3 are the references.** `dcf_ns3rule` is
  not, until its small-N behaviour is explained.
* **C's derivation document compared the form with both models.** Its statements against rule A
  stand; those against "ns-3's rule" (the 1.05–1.22 range and the N = 3 exception) are statements
  about `dcf_ns3rule`, not about ns-3.
* **No published number used `dcf_ns3rule` at small N.**

## F138 — the capture share q in (G22) omits that the colliding partner cannot receive; on ns-3's actual collisions the two-frame closed form is right, and the registered mean was too high by the factor (N − 2)/(N − 1) (2026-11-21)

**Found after U-F's outcome, by an unregistered diagnostic** (`analysis/uf_diagnose.py`,
`results/raw/uf_diagnose_{q,events}.csv`).
* **First sign, without a model:** without fading, the MAC does not depend on received power, so
  the stored equal-power runs at the same cell, PHY and N give the share of frames that collide.
  ns-3's capture share is then q̂ = 1 − L_capture/L_no-capture.
  * At 802.11b cell C it was 0.19–0.22 against the registered mean q of 0.253 (α = 2), and
    0.24–0.28 against 0.322 (α = 3).
  * At 802.11a it was 0.241 against 0.253.
* **Then the events:** twenty F runs at six configurations without fading were rerun with
  `--traceMac=1 --traceRx=2`.
  * Each rerun's delivered fraction equals its stored run's, so the traces only observe.
  * The sniffer's received power equals the model's on every frame that did not collide
    (0.0 dB deviation, 8.2 M checks).

| config | N | runs | collided frames | with two or more others | **ns-3 measured** | ns-3's rule on the actual groups | two-frame closed form on the same events | registered q̄ × (N − 2)/(N − 1) | registered q̄ |
|---|---|---|---|---|---|---|---|---|---|
| FCBP2N | 10 | 5 | 2 860 | 3.6 % | **0.2105** | 0.2092 | 0.2169 | 0.2251 | 0.2532 |
| FCBP3N | 10 | 5 | 2 883 | 3.9 % | **0.2705** | 0.2703 | 0.2771 | 0.2862 | 0.3220 |
| FDBP2N | 33 | 3 | 1 514 | 4.6 % | **0.2440** | 0.2433 | 0.2484 | 0.2452 | 0.2531 |
| FDBP3N | 34 | 3 | 1 686 | 5.8 % | **0.3027** | 0.3020 | 0.3086 | 0.3121 | 0.3219 |
| FCAP2N | 39 | 2 | 5 038 | 4.3 % | **0.2454** | 0.2432 | 0.2466 | 0.2465 | 0.2532 |
| FCAP3N | 41 | 2 | 5 916 | 5.2 % | **0.3078** | 0.3076 | 0.3111 | 0.3138 | 0.3218 |

*q here is the share of (collided frame, receiver ≠ sender) pairs that were decoded, over all
N − 1 receivers: the quantity (G22) needs.*

**What it shows:**
* **ns-3's rule, as U-CAP2 read it, describes ns-3 exactly here.** A receiver that is not
  transmitting decodes frame j if j's power is at least θ = 4 dB over the sum of the overlapping
  frames' powers. That reproduces the measured share within 0.003 in every one of the twenty runs.
* **The two-frame closed form is right per event.** Applied to the same collisions, it lies
  0.001–0.007 above the measured share. Collisions with three or more frames are 3.6–5.8 % of
  collided frames, and account for the small rest.
* **The registered mean q was not.** `analysis/uf.py` averaged the closed form over receivers
  i ∉ {j, m}. But one of a collided frame's N − 1 receivers is its partner m. m is transmitting
  and decodes nothing (half-duplex). Over all receivers, the share is smaller by **(N − 2)/(N − 1)**
  for a two-frame collision, and by (N − k)/(N − 1) for k frames.
* **The omission is in (G22)'s definition as given, not only in my code.** Mohamed's reference
  `analysis/capture_check.py` charges tx·(1 − q) to each collided frame, as if every receiver
  could decode. It stays unchanged.
* **The factor's size:**
  * 0.89 at N = 10, 0.97 at N = 40, 0.99 at N = 140;
  * **2/3 at N = 4**, the hardware's scale;
  * 0 at N = 2, which agrees with capture being impossible there (U-H).
* **The remaining gap to the measured share at N = 10** (0.2251 against 0.2105) is the
  placements: the registered q̄ is the mean over 30 placements at N_ref = 13, and the reruns are
  5 placements at N = 10. On the reruns' own placements the closed form gives 0.2169.

**What it changes:**
* **U-F stays scored as registered** (`predictions/UF.md`).
* **Every future q** is the unconditional share, with the factor.
* **A corrected (G23)** is not a prediction until a fresh registered check on unseen points
  (Mohamed's rule of 2026-11-20). Its effect on U-F's roots is in UF's outcome.
* **No published number used (G22).**

## F139 — U-F's every-sender statistic was the minimum of finite samples: it carries the noise of that minimum, which (G24)'s ε_w, a population quantity, does not; a registration error of mine (2026-11-21)

**Found after U-F's outcome, by an unregistered diagnostic** (`analysis/uf_diagnose.py`,
`results/raw/uf_diagnose_worst.csv`).
* **What was registered** (`predictions/UF.md`): (G24)'s root against ns-3's crossing of "the
  30-seed mean of each seed's worst sender's delivered fraction".
* **What (G24) models:** the worst sender's *expected* delivery, min_j (ε − ℓ_j)/(1 − q_j), from
  the geometry alone.
* **What the statistic measures:** in each 20 s run, each sender's delivered fraction is a
  sample of 250 frames (cell D) or 1 000 (cell C). The minimum over N such samples lies below the
  minimum of their expectations, by roughly the sample sd times the expected maximum of N
  standard normals. Averaging 30 seeds does not remove it: every seed's minimum has the same
  downward bias.

**The test, per run, at the two grid N nearest each every-sender crossing:**
* each sender's expected delivery from (G22), with q_j, ℓ_j from its placement and p_c the run's
  own (so the mean is matched by construction);
* the binomial noise of a sender's delivered fraction: (1 − q_j)·√(p_c(1 − p_c)/n_j);
* the worst sender from 200 Monte Carlo draws of geometry plus noise.

| config | N | sd across senders: measured | geometry alone | binomial noise | geometry + noise | worst sender: measured | geometry alone (what ε_w models) | geometry + noise |
|---|---|---|---|---|---|---|---|---|
| FCAP2N | 34 | 0.0059 | 0.0037 | 0.0051 | 0.0063 | **0.9497** | 0.9576 | **0.9505** |
| FCAP2N | 33 | 0.0061 | 0.0035 | 0.0049 | 0.0060 | **0.9525** | 0.9602 | **0.9534** |
| FCAP2R | 36 | 0.0057 | 0.0031 | 0.0048 | 0.0057 | **0.9506** | 0.9575 | **0.9509** |
| FCAP2R | 37 | 0.0057 | 0.0034 | 0.0049 | 0.0060 | **0.9488** | 0.9543 | **0.9476** |
| FCAP3N | 35 | 0.0064 | 0.0051 | 0.0048 | 0.0070 | **0.9508** | 0.9569 | **0.9504** |
| FCAP3N | 36 | 0.0069 | 0.0054 | 0.0049 | 0.0073 | **0.9475** | 0.9545 | **0.9479** |
| FCAP3R | 37 | 0.0060 | 0.0042 | 0.0047 | 0.0063 | **0.9498** | 0.9555 | **0.9493** |
| FCAP3R | 36 | 0.0057 | 0.0040 | 0.0045 | 0.0061 | **0.9529** | 0.9580 | **0.9520** |
| FCBP2N | 10 | 0.0066 | 0.0058 | 0.0056 | 0.0080 | **0.9460** | 0.9473 | **0.9431** |
| FCBP2N | 9 | 0.0058 | 0.0041 | 0.0046 | 0.0062 | **0.9606** | 0.9648 | **0.9610** |
| FCBP2R | 10 | 0.0058 | 0.0047 | 0.0050 | 0.0069 | **0.9506** | 0.9523 | **0.9484** |
| FCBP2R | 11 | 0.0080 | 0.0069 | 0.0062 | 0.0093 | **0.9222** | 0.9246 | **0.9204** |
| FCBP3N | 10 | 0.0079 | 0.0071 | 0.0051 | 0.0087 | **0.9466** | 0.9495 | **0.9456** |
| FCBP3N | 9 | 0.0059 | 0.0049 | 0.0042 | 0.0065 | **0.9630** | 0.9662 | **0.9630** |
| FCBP3R | 10 | 0.0067 | 0.0057 | 0.0048 | 0.0075 | **0.9499** | 0.9524 | **0.9492** |
| FCBP3R | 9 | 0.0049 | 0.0040 | 0.0039 | 0.0056 | **0.9670** | 0.9690 | **0.9660** |
| FDAP2N | 121 | 0.0107 | 0.0034 | 0.0102 | 0.0108 | **0.9316** | 0.9579 | **0.9345** |
| FDAP2N | 124 | 0.0113 | 0.0036 | 0.0105 | 0.0111 | **0.9290** | 0.9556 | **0.9316** |
| FDAP2R | 128 | 0.0100 | 0.0028 | 0.0096 | 0.0100 | **0.9331** | 0.9579 | **0.9362** |
| FDAP2R | 131 | 0.0103 | 0.0029 | 0.0098 | 0.0102 | **0.9327** | 0.9562 | **0.9339** |
| FDAP3N | 124 | 0.0108 | 0.0047 | 0.0095 | 0.0106 | **0.9345** | 0.9585 | **0.9366** |
| FDAP3N | 127 | 0.0111 | 0.0050 | 0.0098 | 0.0110 | **0.9309** | 0.9559 | **0.9333** |
| FDAP3R | 129 | 0.0102 | 0.0037 | 0.0092 | 0.0099 | **0.9337** | 0.9584 | **0.9376** |
| FDAP3R | 132 | 0.0103 | 0.0039 | 0.0094 | 0.0102 | **0.9327** | 0.9558 | **0.9345** |
| FDBP2N | 28 | 0.0093 | 0.0029 | 0.0090 | 0.0095 | **0.9516** | 0.9671 | **0.9524** |
| FDBP2N | 29 | 0.0098 | 0.0031 | 0.0093 | 0.0098 | **0.9469** | 0.9647 | **0.9493** |
| FDBP2R | 30 | 0.0090 | 0.0027 | 0.0088 | 0.0092 | **0.9493** | 0.9640 | **0.9495** |
| FDBP2R | 29 | 0.0084 | 0.0024 | 0.0083 | 0.0086 | **0.9552** | 0.9682 | **0.9545** |
| FDBP3N | 29 | 0.0091 | 0.0040 | 0.0085 | 0.0094 | **0.9515** | 0.9665 | **0.9526** |
| FDBP3N | 30 | 0.0101 | 0.0046 | 0.0091 | 0.0102 | **0.9462** | 0.9615 | **0.9467** |
| FDBP3R | 30 | 0.0089 | 0.0034 | 0.0084 | 0.0091 | **0.9498** | 0.9648 | **0.9515** |
| FDBP3R | 29 | 0.0084 | 0.0030 | 0.0079 | 0.0085 | **0.9550** | 0.9686 | **0.9558** |

**What it shows:**
* **The spread across senders is geometry plus count noise:** the measured sd equals the two
  added in quadrature within 0.0014 at every point.
* **The measured worst sender equals geometry plus noise** within 0.004 at every point, while
  geometry alone, what ε_w models, lies 0.001–0.027 higher.
* **The size of the gap follows the noise of the minimum** (geometry alone minus measured, per
  family, computed from the file):
  * 802.11a cell D, 121–132 senders of 250 frames: 0.023–0.027;
  * 802.11b cell D, 28–30 senders of 250: 0.013–0.018;
  * 802.11a cell C, 33–37 senders of 1 000: 0.005–0.008;
  * 802.11b cell C, 9–11 senders of 1 000: 0.001–0.004. There the (G24) misses are mostly the
    (G23) causes, F138 and F140.
* **The pattern of `small-sample means against thresholds`, now built into a registration** (the
  fifth instance; the first four are in the status board of `CLAUDE.md`).

**What it changes:**
* **U-F's (G24) results stay failed as registered.** They are not a test of ε_w.
* **For the ledger's every-sender criterion:** a criterion read over a finite window must name
  the window. Over n frames per sender, the worst of N senders reads below its true rate by about
  z_N·(1 − q)·√(p_c(1 − p_c)/n), with z_N the expected maximum of N standard normals (≈ 2.5 at
  N = 120). Either the criterion is a long-run rate, measured so that this term is below the
  tolerance, or it is a finite-window probability with that term in it. Mohamed's decision.
* **Before scoring any extreme** (a minimum, a maximum, a worst node), a registration states
  whether the model's quantity is a population or a sample extreme, and sizes the sample noise
  against the tolerance.

## F140 — (G25)'s loss curve is about 4–5 % optimistic at 802.11b with about ten stations, occupancy ≈ 0.85 and loss targets of 6.4–7.9 % (2026-11-21)

**Found by the split of U-F's four 802.11b cell-C misses** (`analysis/uf_diagnose.py`,
`results/raw/uf_diagnose_split.csv`).
* **Each miss is split into two terms:**
  * **the loss curve:** (G25)'s root at the model's ε′ against ns-3's stored no-capture curve
    (U-D's `Pb1B`, 30 seeds) crossed at the same ε′;
  * **q:** that crossing against the same curve at ε/(1 − q̂), q̂ measured.
* **The closure:** that last crossing against ns-3's capture crossing.

| config | total (G23) error | loss-curve term (linear; quadratic) | q term | closure |
|---|---|---|---|---|
| FCBP2N | +5.02 % | +4.11 %; +3.61 % | +0.90 % | +0.01 % |
| FCBP2R | +6.90 % | +5.21 %; +4.28 % | +1.85 % | −0.16 % |
| FCBP3N | +6.16 % | +4.96 %; +3.95 % | +1.29 % | −0.09 % |
| FCBP3R | +7.24 % | +5.51 %; +4.76 % | +1.65 % | +0.09 % |

**What it shows:**
* **(G22) closes:** fed ns-3's own q̂ and ns-3's own no-capture curve, it gives ns-3's capture
  crossing within ±0.16 %.
* **Most of each miss is (G25)'s curve, not capture.**
  * The crossings are linear between whole N, as the score's. The loss curve is convex, so the
    quadratic column is the better estimate of this term.
  * At ε = 0.05 without capture, the same comparison gives (G25) 9.89 against ns-3 9.72 (+1.8 %).
  * The term grows with the loss target, here ε′ = 0.064–0.079.
* **The regime:**
  * N ≈ 10.2–10.5: 9.2–9.5 other stations, inside (G25)'s stated range of 8 or more;
  * occupancy N·f·T_f = 0.84–0.87 at ns-3's crossings;
  * the no-capture curve read at loss 6.4–7.9 % (ε′ from q̂ or from the model).
  * U-G25's 802.11b cells (occupancy 0.51–0.78 at their crossings, ε = 0.02 and 0.05) held
    within −1.9 … +0.3 %.
* **Cause: not established.** Not tested.

**What it changes:** (G25) is stated as checked at 802.11b up to occupancy 0.78 and loss 5 %.
At occupancy ≈ 0.85 and loss 6.4–7.9 % it is optimistic by about 3.6–5.5 %, depending on the
interpolation.

**Addendum, 2026-11-21: measured directly, without capture (`predictions/UG25H.md`).**
* **The test:** four new 802.11b cells whose (G25) root lies at occupancy 0.82–0.87. (G25) is
  optimistic there by **+1.16 … +2.41 %**, so this finding's band (+3.6 … +5.5 %) held at none of
  them.
* **The regime differs in one respect:** the cells near N = 10 are at loss 5 %, and those at loss
  8 % have 16–19 stations.
* **So occupancy alone does not produce this finding's size.** The larger error is recorded for
  N ≈ 10 with loss 6.4–7.9 % only. Its cause is still not established.

## F141 — a station at the edge of reception is also at the edge of carrier sense: its collision probability is its own, not the swarm's p_c, and (G22) under-predicted its loss by a third (2026-11-21)

**Found by U-F's outlier configuration** `FOUT` (`predictions/UF.md`): FCAP3R (802.11a cell C,
α = 3, Rayleigh) at N = 42, node 0 moved to 250 m, where every one of its links averages
−79 dBm, 3 dB above the −82 dBm detection floor.
* **Registered:** node 0's loss p_c(1 − q_0) + ℓ_0 = **0.448** (p_c = 0.0795 from (G25),
  q_0 ≈ 0, ℓ_0 = 0.368 from the placement), held within ±20 %.
* **Measured** (30 seeds): **0.681**. **Failed, optimistic** (−34.2 %).

**The diagnostic** (unregistered; `analysis/uf_diagnose.py --outlier`,
`results/raw/uf_diagnose_outlier.csv`): seeds 1–5 rerun with the MAC and reception traces,
each delivered fraction identical to the stored run's. Every one of node 0's frames is classed by
the frames whose airtime overlaps it. What each class should show was written into the function
before the traces were read.

| quantity, seeds 1–5 | measured | the model's value |
|---|---|---|
| loss of node 0's frames that overlap no other frame | 0.360–0.368 | ℓ_0 0.364–0.371 (per placement) |
| share of node 0's frames that overlap another | 0.48–0.53 | p_c 0.0795 |
| share of the other stations' frames that overlap another | 0.084–0.087 | p_c 0.0795 |
| loss of node 0's overlapped frames, at every receiver | 0.996–1.000 | 1 − q_0 ≈ 1 |
| share where the other frame started > 25 µs into node 0's, or node 0 > 25 µs into it | 0.31–0.37 | 0 under carrier sense |

**What it shows:**
* **The link term is right:** frames with no overlap lose what the placement predicts, within
  0.009.
* **The collision term is not:** node 0's frames overlap six times as often as the swarm's
  p_c. A start more than 25 µs into another frame, a slot plus the CCA reaction time, means the
  starter did not sense the frame on air.
* **The cause: ns-3 uses one threshold for both.** The −82 dBm preamble detection that a frame
  needs to be received is also what the other stations' carrier sense needs to defer to it
  (`threshold-preamble-detection-model.cc:31–40`). A link that loses a fraction ℓ to fading also
  fails carrier sense at about that rate, in both directions.
* **The size agrees** (an order-of-magnitude check, not a model): with the others' occupancy
  ν = (N − 1)·f·T_f = 0.549 and a miss rate s = 0.367 in each direction:
  * another station starts blind during node 0's frame with probability 1 − e^(−sν) = 0.183;
  * node 0 starts blind into another's frame with probability about sν = 0.201;
  * together 1 − e^(−sν)·(1 − sν) = 0.35 of node 0's frames. Measured: 0.31–0.37.
* **The others are barely affected,** as registered (their mean loss 0.058, their overlap share
  0.084–0.087).
* **(G24)'s registered verdict stands, more strongly:** ε_w,0 < 0 at any N, so no swarm containing
  node 0 meets the every-sender criterion.

**What it changes:**
* **(G22) holds only where every pair senses every other reliably,** the condition U-F's main
  configurations were built to meet (every pair ≥ 32 dB over the floor). A sender whose links
  are lossy is a partially hidden station. Its p_c is its own, and it grows with its link loss.
* **For the ledger:** a node at the edge of range loses more than its link loss and the swarm's
  collision rate together. A deployment rule that admits a node by its link loss alone
  under-counts its loss.
* **No corrected term is used.** A hidden-station p_c would need its own registration, on
  configurations not seen here (Mohamed's rule of 2026-11-20).

## F142 — the hardware-matched model's first form failed its development check under H-all: a co-waiter left from an earlier busy period never holds a counter of zero (2026-11-29)

**Found by the development check** of the hardware-matched model
(`docs/reports/2026-11-29_matched_model/`, `analysis/matched_check.py`), against the event
simulation `authbc.sim.dcf_matched`, which shares no code with the model.
* **The first form** gave every co-waiter the fresh-draw kernel. Under the standard rule and H-post
  it agreed with the simulation; under H-all (C1's shape, 46 % of counters at zero) it predicted
  **1.18–1.29 times** the simulated loss at 10–30 stations, as recorded on 2026-11-29
  (`results/raw/matched_check_2026-11-29.csv`, the simulation before the fix of F143). Against the
  corrected simulation the same model values give 1.18–1.29 again at many stations
  (`results/raw/matched_check.csv` with `matched_check_unsplit.csv`).
* **Cause, found before anything was changed:** the simulation, split by where the colliding
  counters were drawn, lost 4.7 % of frames to ties with counters of the same busy period and 0.5 %
  to counters carried over (H-all, 30 Pi 4s, u = 0.5), where the standard rule lost about the same to
  each. A counter carried over a busy period is never zero (a counter at zero sends), so a fresh
  draw of zero cannot tie with it: κ against a leftover is (1 − q₀)/(W − 1) = 0.041, not Σp² = 0.237.
  Tinnirello and Bianchi's per-cycle model uses the counter a station carries into the cycle (IEEE/ACM
  ToN 18(2), 2010, Eq. (2), p. 544; Case 2, p. 545).
* **The fix** (eqs. H4, H6, H11 of the document) splits co-waiters by kind, with no free parameter;
  with a uniform draw it changes nothing, so (G5) stays exact.
* **Status (Mohamed, 2026-11-30):** the failure **stays recorded**. It was a development check, not
  preregistered, so no tag is backdated. The development cells are evidence for finding the fix,
  not validation; the fixed form's test on new cells is **U-M1** (`predictions/UM1.md`).
* **Recorded as a limit, no tolerance change:** with the fix, the many-station form under H-all is
  still **optimistic by up to 8 %** at 10–30 stations (either countdown). Any design rule that uses
  the H-all form there carries it.

## F143 — a bug in the matched event simulation hid the finite-station form's optimism at three stations (2026-11-30)

**Found while adding the early-countdown variant** (Mohamed's amendment (b), 2026-11-30): the new
per-frame slot counts showed frames carried over a busy period starting in slot 0 under the legacy
countdown, which cannot happen (2.1 % of carried-over frames under H-post, 9.8 % under H-all; three
Pi 4s, u = 0.5).
* **Root cause** (a traced run; failure report in the LOGBOOK, 2026-11-30): the freeze step expired
  a post-backoff counter only after a whole idle slot, so a counter of 0 met by another station's
  start at the end of DIFS survived as a stale 0; the station's next frame queued behind it instead
  of drawing a deferral counter. A second path did the same to a frame arriving inside the
  detection window.
* **Fix and guard:** a post-backoff counter with no frame expires whenever it would have started
  before the medium was sensed busy (the sender rule's threshold);
  `tests/test_dcf_matched.py::test_a_legacy_leftover_never_starts_in_slot_zero` fails on the old code
  in all four of its cases.
* **Effect:** many-station cells moved by under 1 standard error; few-station cells by up to 5.4,
  towards more loss. At **three stations and u ≥ 0.45** the few-station form is now **optimistic by
  up to 14 % under every reading, the standard rule included** (FS itself): U-FS found the same
  against ns-3 at N = 3, u = 0.5 (−9.3 %, −11.9 %). The bug had made the simulation agree with FS
  there: two errors that cancelled.
* **Recorded as a limit, no tolerance change (Mohamed, 2026-11-30).** The development range over 75
  cells is 0.857–1.072; the committed 0.92–1.18 over 45 cells was against the faulty simulation.

## F144 — V1b's pass and HS1's pessimism are two errors of opposite sign: the radios capture, and the calibrated simulation counts too few collisions (2026-12-05)

**Found** diagnosing HS1's four misses (Mohamed, 2026-12-05; `docs/revision/2026-12-05_v1b_sweep_diagnosis.md`,
`analysis/v1b_diagnose.py`, `results/raw/v1b_diagnosis.csv`). From each frame's outcome at both
receivers:
* **Capture:** of a collided frame, the third board still receives it in κ = 0.50–0.60 of cases at
  every load in V1a, C2 and V1b. It nearly always decodes one of the two frames, the stronger
  sender's (pi-A > pi-B > Pi 3, about 90 %). The pair loss is therefore about ¾ of the collision
  rate. The simulation has no capture.
* **Missing collisions:** the simulation (δ = 4 µs) has −11 … −45 % of the hardware's collision rate,
  worst at the lowest loads; at high load the Pi 4–Pi 4 pair is 0.70–0.77 of the hardware's.
  * **A knife edge:** C2's d_rx − d = 44 µs = 2 slots + δ, so whether a Pi 4 post-backoff and the
    other Pi 4's deferral collide is decided by floating-point equality. δ 4.000 → 4.001 µs moves
    the loss by 2–6 %.
  * **δ = 4 µs is ns-3's OFDM figure;** the DSSS aCCATime is at most 15 µs. δ ≈ 10 µs puts the
    simulation's collision rate within −14 … +15 % at 21 of 22 points: a fit, not a result.
* **Ruled out:** beacons and foreign networks on channel 11 (under 1 in 50 lost frames overlapped one).
  A22's low hardware collision rate (about 5 standard errors under its neighbours' trend) is
  unexplained.
* **Consequence:** V1b's 3/3 and the V1a development check (−8 … +5 %) are agreements of two
  errors that cancel at 44–87 frames/s, the fourth mechanism of a plausible wrong number. The
  registered outcomes stand; no number in the paper or thesis moves. The fixes (a rule at equality,
  capture from C2, a DSSS δ) wait on Mohamed and need a new registration and session.

## F145 — the Pi 3's longer rate-check cycle goes with its radio chip, not its host class: a Pi 3 B+ (the Pi 4s' chip and firmware on a Pi 3-class host) cycles like the Pi 4s (2026-12-06)

**Found** in W1t's six tuning preflights (`predictions/W1t.md`, reported item (a), read from the
preflights because no session ran; `results/hw/channel24/w1t_2026-12-06/`). Each preflight runs
R1–R4, one sender alone at 600 frames/s, 145 B at 1 Mb/s:

| board | host | radio, firmware | R-check cycle, six preflights |
|---|---|---|---|
| pi-A, pi-B (Pi 4 Model B) | BCM2711, 1 800 MHz | BCM4345/6, 7.45.265 | 2 022.0–2 062.4 µs |
| **Pi 3 Model B+** | BCM2837B0, 1 400 MHz | **BCM4345/6, 7.45.265** | **2 019.5–2 023.5 µs** |
| Pi 3 Model B | BCM2837, 1 200 MHz | BCM43430/1, 7.45.98 | 2 221.7–2 243.7 µs |

* **What it shows:** the B+ is about 210 µs faster per frame than the Pi 3 B and within the Pi
  4s' range. The Pi 3 B's ~10 % longer cycle (W1j and V1b too, against the Pi 4s' 2.0–2.1 ms)
  goes with its radio (chip and firmware), not with a Pi 3-class host.
* **Limits:**
  * one B+ and one Pi 3 B;
  * the hosts are not identical (the B+'s CPU is 17 % faster, and its kernel newer: 6.12.119
    against 6.12.109);
  * the readings are preflights', not a registered session's.
  * A host effect smaller than the Pi 4s' own spread (40 µs) is not excluded.
* **What it changes:** nothing registered. For the hardware-matched model (U9), which takes each
  radio's measured rule as input, it supports keying the Pi 3's rule to the BCM43430/1, not to the
  board. A Pi 3 B+ is a Pi 4-class station for the access rule.

## F146 — in four-Pi contention, each receiver's losses follow the order of the signals arriving there; the B+'s 14–30 dB two-way deficit puts balance beyond power control (2026-12-06)

**Found** after the fact, across the tuning preflights of three registered series in three setups
of the same four Pis: W1t (morning square), W1u (the B+ moved 25 cm in) and W1v (45 cm up on a
couch). Files: `predictions/W1t.md`, `W1u.md`, `W1v.md`; data in
`results/hw/channel24/w1{t,u,v}_2026-12-06/`. In each preflight, R1–R4 give a 4×4 RSSI matrix (one
sender alone in each window, the others' firmware reading at mid-window). The four G31 windows
give each sender's loss at each receiver.

* **Capture orders the losses.**
  * At each receiver, the three senders' losses were ranked against their signals there.
  * In **55 of 56** usable receiver-steps (W1t 24, W1u 24, W1v 8), the sender heard strongest lost
    least and the one heard weakest lost most. Chance alone gives 1 in 6 per receiver.
  * The one miss is a tie in the readings (W1u step 6 at the Pi 3, −66 / −66 dBm).
  * **The discriminating cases.** Where a receiver's signal order differs from the senders'
    overall loss order, a receiver-local cause (capture) predicts the local order, and a
    sender-level cause predicts the overall order. The local order held in 8 of 9 such cases; the
    ninth is the tie.
  * The 8 come from only two configurations: W1t at pi-A over five steps, and W1u at pi-B over
    three. So they are not independent.
* **The B+'s link deficit.**
  * At the two receivers that hear both pi-B and the B+ (pi-A, the Pi 3), pi-B was 14–30 dB above
    the B+ in every usable preflight of all three setups (means 21.4 / 18.3 / 22.2 dB).
  * The B+ had the weakest average link of the four boards in each setup, even after the couch
    setup raised every link by 8–26 dB.
  * The pi-B ↔ B+ link, with both at full power, is close to symmetric (0 to 7 dB). Every other
    link's asymmetry follows the power settings.
* **What it shows:**
  * The per-receiver loss pattern of these radios is set by the order of the signals at each
    receiver, not by their level. This is direct evidence for F144's capture, receiver by receiver.
  * The B+'s weakness is two-way, so it lies in its antenna path (orientation, surroundings, or the
    board), not in its transmit setting.
  * **It explains why W1t, W1u and W1v could not tune.** Power can move pi-B by at most about
    10 dB (auto, about 14 dBm, down to the 4 dBm floor), and the B+ is already at full power, so a
    14–30 dB gap cannot be closed.
* **Limits:**
  * after the fact, not registered;
  * one firmware reading per link per preflight;
  * the corner order was the same in all three setups, so a property of the B+ board is not
    separated from one of its corner. Its 25 cm move (W1u) and the couch (W1v) did not remove it;
  * the order test uses three senders per receiver, so each receiver-step is a coarse signal.
* **What it changes:**
  * Nothing registered.
  * For the four-Pi arm: power tuning by W1m's rule cannot balance these boards. The B+'s antenna
    path, or the board itself, is the lever. A registered check could rotate or swap the B+ and
    read the R1–R4 matrix alone, a few minutes per position.
  * For the simulation (F144's open item): a capture model for this hardware should rank by the
    signal at each receiver.
* **Correction (2026-12-06, after `a0880ba1`):** W1v's RETRY preflight had been kept in the gap mean (a filter looked for "RETRY" in `tune.csv`); without it the W1v mean is 22.2 dB, not 22.0. Ranges and conclusions unchanged.
* **Out-of-sample test (W1w, registered at `13062934`, 2026-12-06): WEAKENED.**
  * Registered rule: at each receiver whose three readings differ, the full loss order follows the
    signal order. Held ≥ 90 %, fails < 75 %.
  * Result: **19 of 24** receiver-steps (79.2 %). In every one of the five misses, the two senders
    that swapped were 1–3 dB apart at that receiver.
  * Discriminating cases: 4. **The local order held in none.** Three followed the senders' overall
    loss order, and one followed neither. The after-the-fact count above (8 of 9 local) did not
    replicate.
  * After the fact, over all four series: every sender pair **≥ 4 dB apart** at a receiver lost in
    signal order, **202 of 202**; pairs 1–3 dB apart, 30 of 35, all five breaks in W1w. A single
    RSSI reading differs from the kit's per-peer reading by up to 3–7 dB (median 0), so a 1–3 dB
    order is within reading noise. This threshold reading is fitted to these data and needs its own
    registered check before use.
  * **What stands:** capture orders the losses where the signals are clearly apart. The claim that
    the order is "set by the signal order, not by the level" holds only for gaps of several dB. At
    near-ties a sender-level effect appears.
  * The B+'s gap also survived the 90° rotation: 22.5 dB at the start powers (17.5–22.5 over W1w's
    six steps). See `predictions/W1w.md`.

* **The ≥ 4 dB rule, first registered test (W1x, `7b73c015`, 2026-12-07): HELD, 20 of 20 pairs**
  (≥ 95 % held, < 90 % fails) over the two steps that were not RETRYs. The sample is small: a true
  rate of 90 % would give 20 of 20 about one time in eight. Pairs 1–3 dB apart: 3 of 4. See
  `predictions/W1x.md`.

* **The ≥ 4 dB rule, second registered test (W1y, `adb00e2c`, 2026-12-07): HELD, 49 of 49 pairs**
  over six steps (41 of 41 without the step with the Pi 3 B's dip). **Pooled with W1x: 69 of 69.**
  Counted as independent, which the pairs within a receiver-step are not, 69 of 69 has probability
  0.029 at a true rate of 95 % and 0.0007 at 90 %. Pairs 1–3 dB apart: 6 of 8.
  * After the fact (not registered): at pi-B in W1y's steps 4–6 the B+ lost less than the Pi 3
    (6.98–7.58 against 8.37–8.65 %), although the Pi 3 lost less overall. There the B+ arrived 8–9 dB
    above the Pi 3, which had been turned down. The order is set at each receiver. See
    `predictions/W1y.md`.

* **The ≥ 4 dB rule, third registered test (W1z, `9d79df64`, 2026-12-07): HELD, 70 of 70 pairs**
  over six steps. **Pooled with W1x and W1y: 139 of 139.** The full-order rule (not registered)
  matched at all 24 receiver-steps.
  * A consequence seen in W1z: a power step that takes no sender across another at any receiver
    leaves the captures, and so the losses, unchanged. pi-B was turned 14 → 10 dBm (its signal −4 to
    −5 dB everywhere), stayed on the same side of every other sender at every receiver, and its loss
    moved only 5.21–5.74 %. See `predictions/W1z.md`.

## F147 — the Pi 3 B's transmit power falls about 3 dB per commanded dB at 6–11 dBm, while pi-B's follows the request (2026-12-06)

**Found** after the fact in W1w's tuning series (`predictions/W1w.md`, data in
`results/hw/channel24/w1w_2026-12-06/`). Descriptive, not registered.

* **The measurement.**
  * The Pi 3 B (BCM43430/1) was stepped 11 → 6 dBm over six steps.
  * Its R-window signal at the other three receivers fell **2.6 / 2.9 / 3.3 dB per commanded dB**
    (least squares, at pi-A / pi-B / the B+).
  * pi-B (BCM4345/6), stepped 14 → 10 dBm over five, read **1.1 / 1.3** at pi-A / the Pi 3.
  * Over narrower ranges, W1t read 1.7–2.3 for the Pi 3 and W1u 1.6–3.8.
* **Not the request, not the receivers:**
  * the driver read back each setting exactly (e.g. "txpower asked 800: txpower 8.00 dBm");
  * the same receivers read pi-B at close to 1 dB per dB.
* **What it changes:**
  * W1m's tuning rule assumes a 1 dB step moves a sender by 1 dB. On the Pi 3 it moved about 3 dB:
    in W1w it went from second-best (4.73 %) to second-worst (6.48 %) in one step and stayed there.
  * Any power-balancing rule for this chip needs its measured slope, not its nominal one.
* **Limits:**
  * one board of each chip;
  * one firmware RSSI reading per link per step (single readings carry 3–7 dB of noise);
  * W1w's range is 5 dB wide; the earlier series' ranges are 2–3 dB.
  * Whether the chip's output is quantised, or its power table is non-linear at low settings, is
    not separated. No conducted-power measurement was made.
* **Out-of-sample test (W1x, registered): not applicable.** The series stopped at step 2 (the Pi 3
  B's under-voltage) after the Pi 3 had taken two commanded powers; the reading needs three.
* **Out-of-sample test (W1y, `adb00e2c`, registered): HELD, median 3.125 dB per commanded dB**
  (held ≥ 2.0, fails ≤ 1.5).
  * The Pi 3 was stepped 11 → 8 dBm over six steps. Its signal fell 9 dB at each of its three
    receivers: 25/8 at each, a coincidence of the readings, checked by hand.
  * Without the step with its under-voltage: 3.00 / 3.06 / 3.12, median 3.06.
  * **Control: pi-B (14 → 10 dBm), median 1.00.**
  * Consequence seen in W1y: each 1 dB the rule took from the Pi 3 cost it about 3 dB. Its loss rose
    from 5.56 to about 7.4 %, and the spread among pi-A, pi-B and the Pi 3 widened from 1.26 to
    1.74×. See `predictions/W1y.md`.

## F148 — W1aa's void was the TP-Link's response to pi-B's immediate re-sends: it started with them in five sessions and deferred to them in the sixth; in this layout every loss is a collision decided by capture (2026-12-08)

**Found** after the fact, at the desk, by Mohamed's request after W1aa ("Look into the TP-Link/pi-B
overlap at the desk first"; "Also study if we can increase the balance margin to be always in the
safe range").
* Code: `analysis/hw_overlap.py`, with tests in `tests/test_hw_overlap.py`.
* Rows:
  * `results/raw/overlap_desk_2026-12-08.csv`, the 24 G31 windows of six sessions at one layout;
  * `..._run_all.csv`, the run's 36 four-sender windows.
* Method and slips are in `docs/LOGBOOK.md`, 2026-12-08.
* Not registered.

* **The method: one on-air timeline per window, from the Pis' receive times.**
  * The Pis' clocks are mapped onto pi-A's by W1p's line, trimmed. The residual SD is 2.8–4.7 µs for
    pi-B and 7.3–9.8 µs for the Pi 3.
  * Every frame some Pi received is placed: 92.5–99.9 % of each sender's frames.
  * The TP-Link's schedule is rebuilt from the kit's seed.
  * An independent recount (two monitors, a piecewise-median clock, no module code) gives the same
    same-slot counts in the two windows it was run on.
* **What changed between the preflight and the run.**
  * TP-Link–pi-B same-slot collisions fell from 36–48 per 1 000 TP-Link frames (all 20 short-session
    G31 windows) to 10–13 (the run's four). The ranges do not overlap.
  * They stayed at 5–18 in all 36 of the run's four-sender windows, 26 minutes: **the state is set
    per session.**
  * The control pair, the TP-Link with pi-A, was unchanged.
  * The collisions come at **pi-B's immediate re-sends**, its next frame 40–60 µs after its own.
    * In all six sessions the TP-Link had a frame waiting at 25–28 % of them.
    * Waiting, it started in the same slot as pi-B's re-send in **75–85 %** of the short sessions'
      cases, and in **19 %** of the run's.
    * In the run it deferred and went just after the re-send in 74 %.
    * At pi-A's re-sends: 78–82 % against 71 %.
  * The loss classes reproduce every monitor's loss exactly. From pre1 to the run, each of the four
    changed losses moved by its TP-Link–pi-B class to within 0.4 points (for example pi-B at the
    Pi 3: −3.21 points, the class −3.33).
  * **Why the TP-Link defers in one session and not the others is not resolved.** Its starts were
    about 2 µs later in the run after every Pi's frames (a scratch measure). The per-event timing
    error is several µs, too large to test a carrier-sense threshold.
* **Every loss here is a collision decided by capture.**
  * A collision of two Pis is seen only where the third Pi captured one frame. Elsewhere both are
    unplaced.
  * Bracketing each unplaced frame by its own sender's queue found a partner the sender could not
    hear for 86–93 % of pi-B's and 97–99 % of the Pi 3's isolated unplaced frames. The null was
    19–23 %.
  * At the three Pis, the winners are the ones the ≥ 4 dB rule (F146) predicts, in all eight pairs
    4 dB or more apart. The ninth pair, 3 dB apart, is mixed.
  * **At the TP-Link's receiver the driver reports −41 dBm for every peer, so captures there cannot
    be predicted.**
* **The balance margin.**
  * Between the two states, the TP-Link's loss read 6.68 / 4.12 % and pi-B's 7.48 / 5.31 %.
  * Suppose pi-A's and the Pi 3's losses could be put at any one common level. The worst spread
    over the two states still cannot go below √(7.48/4.12) = **1.347×** (`common_level_bound`).
  * So 1.5× could hold in both states with 0.15 to spare, at best. **≤ 1.25× cannot hold** unless
    the TP-Link's or pi-B's own losses move. The flips that would move them need 10–15 dB at the Pis,
    or act at the unobserved receiver.
  * With no TP-Link–pi-B coincidences at all (a state not seen), the same arithmetic gives about
    1.55×.
  * The within-session noise of the spread (bootstrap over windows, 90 %) is pre1 1.087–1.191 and
    the run 1.669–1.924. The state change is about six times that noise.
* **Limits:**
  * one layout;
  * one low-overlap session in six, so no probability of either state is claimed;
  * the TP-Link's own receptions are counts only (its kit keeps no receive times);
  * 7–9 % of the frames in a half-duplex class were received, the timing error at the frame
    boundary. Same-slot counts are not affected by it.
  * The interpolation check of the Pi 3's power (t2 predicted 1.227, measured 1.273, inside its
    interval) is weak. A grid of what-ifs over the other powers was not run, by the plan's gate.
* **What it changes:**
  * Nothing registered.
  * For the four-board arm, the balance threat is a per-session state of node 4's radio, not the
    power setting.
  * The levers, each Mohamed's decision: node 4's radio; the state, which is set at or before the
    join, with an unknown mechanism; the session design (W1h's attempt-until-GO, with the selection
    bias stated); power, bounded at 1.347×.

## F149 — J1: in 18 fresh joins the TP-Link never took W1aa's low state; post hoc, a milder late-start state came in 4 joins, exactly those where every peer read −41 at the TP-Link and its gain sat at 59 (2026-12-08)

**Registered** as J1 (`predictions/J1.md`, tag `prereg-J1` at `7eeff6a2`), Mohamed's request
"test what sets the TP-Link's behaviour at each join". Run 2026-12-08 13:04–13:48, scored once.
* Code: `analysis/hw_join_state.py`, tested by `tests/test_hw_join_state.py`.
* Rows: `results/raw/j1_2026-12-08.csv`.
* Sessions: `results/hw/channel24/j1_2026-12-08/`.
* Method, checks and slips: `docs/LOGBOOK.md`, 2026-12-08 "J1 run and scored".

* **The registered result.**
  * 18 of 18 joins were usable, and all 36 G31 windows read high: share 0.561–0.938.
  * **Level: not separated.** The low state's rate per join is ≤ 0.153 (one-sided 95 %).
  * **Mechanism: not testable.** There were no low joins.
  * Three registers read outside the registration's expected set. This was a slip: the set was taken
    from a cell the TP-Link created, while J1 joins the Pis' WMM/HT cell.
    * Slot 9 µs, OFDM SIFS 0x0e.
    * VO `0x97`: a driver misparse of its own WMM information element (LOGBOOK).
    * None acts on the broadcasts (BE queue), and all were constant.
* **Post hoc, not registered: two kinds of high join.** They split by two of the registered
  secondary readouts, with both windows of each join on the same side.

  | | late (4 joins, 8 windows) | normal (14 joins, 28 windows) | W1aa's run (F148) |
  |---|---|---|---|
  | TP-Link start after the frame it waited through, p50 per window | 53.4–54.5 µs | 50.2–52.6 µs | 54.4–54.7 µs |
  | deferred at pi-B's re-sends (pooled) | 260/980 = 26.5 % | 217/3213 = 6.8 % | 74 % |
  | same slot at pi-B's re-sends (pooled) | 651/980 = 0.664 | 2812/3213 = 0.875 | 0.19 |
  | TP-Link–pi-B same-slot per 1 000 TP-Link frames | 32.7–42.5 | 33.5–54.9 | 10–13 |

  * The late joins were s1's 4th and s2's 2nd–4th. s3 had none.
  * **In collisions, the late joins are high-state joins.** Their same-slot counts overlap the normal
    joins' and are three times the run's. The late state is not W1aa's low state.
* **What went with it, post hoc.** The TP-Link's gain 0xC50 (one of the 13 registered settings) was
  **59 in all 8 late windows** and **56–58 in all 28 others**.
  * There is no gradient below 59. Pooled share by gain: 56 → 0.898, 57 → 0.859, 58 → 0.873,
    59 → 0.664.
  * The gain was constant over each join's 6 reads and differed between joins. There are no reads
    in the J windows, so a change at the rejoin cannot be told from drift over the ~2 min between
    joins.
  * **In all 36 windows the gain equalled the weakest peer's signal percentage** (the runner's RSSI
    is that percentage minus 100): −41 ↔ 59, −42 ↔ 58, −43 ↔ 57, −44 ↔ 56.
  * In the late joins **every peer** read −41. In the normal joins the weakest read −42 to −44, and
    the peers were 1–5 dB apart.
* **The committed sessions agree in direction** (`rssi_node4.jsonl`, read after J1's outcome):
  * F148's five high sessions: weakest peer −42 or −43 in every window.
  * W1aa's low run: pi-A and the Pi 3 at −41 in all 52 windows, and pi-B **stronger** at −36 to −41
    (−39 in 36 of them).
  * So a weakest peer at −41 goes with the later start in 5 of 5 cases (J1's 4 joins and the run),
    and −42 or below with the normal start in 19 of 19. But −41 alone does not give the run's level.
    The run also had pi-B 2–5 dB up.
* **How strong.** If the 4 late joins were placed at random among 18, the chance that they are
  exactly the 4 at gain 59 is 1 / C(18, 4) = 1/3060. But the split was drawn after seeing the data,
  13 settings were looked at, and the RSSI link was found by looking. **This is a hypothesis.**
* **The hypothesis: the TP-Link's response to pi-B's re-sends follows what its receiver sees.** That
  is the gain DIG sets from the weakest peer, or the peers' levels themselves (pi-B's above all).
  It is not a state drawn by the join as such. F148's "per-session state" may then be a 1–3 dB
  difference at the TP-Link.
  * The two candidates can be separated by pinning the gain (0xC50, with DIG's adaptation off) at 56
    and at 59 or more, alternating within one cell, on J1's measure.
* **Limits:**
  * one layout and one day;
  * 18 joins of about 2.5 minutes each;
  * RSSI at 1 dB resolution, read once per window;
  * gain and RSSI reads only in the G31 and R windows;
  * the low state was not seen, so nothing here is tested against it.
* **What it changes:**
  * Nothing registered.
  * For the four-board arm, the balance threat F148 named was absent in 18 joins and 3 cells. A
    milder shift came in 4 of 18.
  * The next test is Mohamed's: a pinned-gain registration, more joins, or neither.

## F150 — J2: holding the TP-Link's gain at 59 rather than 56 reproduced J1's late start in full but only a quarter of its extra deferral; registered verdict "the gain does not set it" (2026-12-08)

**Registered** as J2 (`predictions/J2.md`, tag `prereg-J2` at `06f5eb6c`), Mohamed's choice "A
pinned-gain test". Run 2026-12-08 19:27–20:08, scored once.
* Code: `analysis/hw_gain_pin.py`, tested by `tests/test_hw_gain_pin.py`.
* Rows: `results/raw/j2_2026-12-08.csv`.
* Sessions: `results/hw/channel24/j2_2026-12-08/`.
* Method and checks: `docs/LOGBOOK.md`, 2026-12-08 "J2 run and scored".

* **What a pin moves** (source and bench, before the run): the gain 0xC50; the EDCCA thresholds
  0xC4C, which `phydm_adaptivity` sets from it (L2H = 70 − gain) with adaptivity disabled; and the
  noise-histogram thresholds, measurement only. The linked CCK threshold 0xA0A depends on the RSSI
  alone. So J2 tests **the driver's gain setting with the EDCCA threshold tied to it**.
* **The registered result.**
  * 54 of 54 windows valid; every pinned window held its pin in all three reads.
  * d = mean deferral share at 59 − at 56 = **0.050** (95 % interval 0.031–0.069; per session 0.028,
    0.058, 0.063).
  * **Verdict: "the gain does not set it"**, since the interval's top is below 0.10, half of J1's
    natural contrast of 0.199.
* ⚠️ **The verdict's scope.**
  * It excludes a shift of J1's size from the setting alone.
  * It does not say the setting has no effect: d is positive in every session, and none of 20 000
    permutation draws reached it.
* **Reported, not decided on: the start gap followed the pin entirely.**
  * Start after the frame it waited through, p50 per window:

    | | at 59 (24 windows) | at 56 (24 windows) |
    |---|---|---|
    | J2, held | 52.8–54.3 µs | 49.7–51.1 µs |
    | J1, natural | 53.4–54.5 µs (late joins) | 50.2–52.6 µs (normal joins, 56–58) |

    No J2 window overlaps the other value's.
  * **So J1's late start is the setting's.** About 3 µs, with the EDCCA threshold that moves with it.
  * Same-slot share at pi-B's re-sends: 0.823 at 59 against 0.870 at 56 (pooled). J1: 0.664 late,
    0.875 normal. No window in W1aa's low state.
  * **The spread did not change** (mean 1.320 at 59, 1.338 at 56). A held gain is not a balance
    lever.
* **Post hoc, not registered: the deferral needs something more.** Mean deferral share per window,
  J1 and J2 together, by gain and pi-B's level at the TP-Link (as the driver reports it; each cell's
  range is over its (source, gain, level) groups):

  | | gain 56–58 | gain 59 |
  |---|---|---|
  | pi-B −42 to −44 | 0.057–0.080 (J1 natural, J2 natural and held at 56) | **0.108–0.132** (J2, held; 24 windows) |
  | pi-B −41 | 0.064–0.083 (J1, 3 joins, 6 windows) | **0.267** (J1's 4 late joins, 8 windows; every peer −41) |

  * Neither the gain 59 alone (J2) nor pi-B at −41 alone (J1) gave J1's late level. Only the two
    together did.
  * **A hypothesis:** the later start gives the TP-Link more time to sense pi-B's re-send, and how
    often it does so then depends on pi-B's level.
  * The pi-B −41 row rests on 4 late joins and 3 normal ones, grouped after the data. Other
    differences between those joins (pi-A and the Pi 3 also at −41) are not separated.
* **Limits:**
  * **The driver's RSSI reads did not change within a join**: two windows in J1, 22 windows (11 min)
    in each J2 session. So they may be join-time values, not live levels. Both F149's gain relation
    and the post-hoc table rest on them.
  * The pin moved the EDCCA threshold with the gain. Which of the two sets the start delay is not
    separated.
  * One layout, one day, three cells; pi-B at −43/−44 in all of them.
* **What it changes:**
  * Nothing registered.
  * F149's late start is now attributed: it is the driver's gain setting (with its EDCCA
    threshold). Its large deferral is not attributed.
  * For the four-board arm: the held gain left the spread unchanged.
  * The next test is Mohamed's. One option: the gain held at 59 with pi-B 2–3 dB stronger, which
    tests the interaction directly. Others: separate the EDCCA threshold from the gain, or stop.

## F151 — sorted by who had waited, each part of the loss expression holds in ns-3; by start time it did not (2026-12-20)

**Registered** as U-W1 (`predictions/UW1.md`, tag `prereg-UW1`), one of the two ns-3 checks Mohamed
asked for. 780 traced runs, scored once, recomputed by a script that shares no code.

* **The regrouping changes no number.** Eq. (6) is aK̄/(W + K̄) (both frames had drawn a backoff) +
  a(4δν + 2γ/W) (one had) + 2δν(1 − a) + γ² (neither had). The factor (1 + a) is exact: frames sent at
  once have density ν in idle time and frames that waited νa/(1 − a), and two frames that both waited
  meet only by the tie.
* **The result:** 17 of 18 shares held at 802.11a and 16 of 18 at 802.11b, the least that counts as
  held. The total lay 0.3–7.5 % above ns-3.
* **Where it is weak:** all three misses are in "one waited", 12–29 % short, with 18–21 stations at an
  occupancy of 0.67–0.81. "Both waited" is 4–6 % high there, so the total hides it.
* ⚠️ **The stored 802.11b traces agree less well: 11 of 24**, against 22 of 24 at 802.11a
  (`results/raw/uw1_stored.csv`). Some of those loads are outside Eq. (7)'s range. My first draft of the
  paper's sentence rested on the 802.11a traces alone.
* U-C1, sorted by start time, stays failed as registered.

## F152 — at 802.11b strict timers lower the capacity ratio from 3.19 to 3.06; "the source does not matter" holds at 802.11a only (2026-12-20)

**Registered** as U-T1 (`predictions/UT1.md`, tag `prereg-UT1`). 2 800 ns-3 runs, 200 seeds a point; the
prediction came from an event simulation of the access rule (`analysis/access_rule_sim.c`). **All eight
statements held.**

* **The numbers:**

  | source | per record | AUTHBC | ratio | below 3.19 by (95 %) |
  |---|---|---|---|---|
  | redrawn each period (designated, stored) | 9.72 | 31.03 | 3.193 | |
  | frozen phases | 10.28 | 31.42 | 3.058 | 0.07–0.18 |
  | fixed phase + U(0, 0.1 ms) | 10.30 | 31.62 | 3.069 | 0.06–0.18 |

* **Why:** F61's argument (the mean cannot depend on the source) needs a period's losses to depend on
  that period's phases alone. Frames that wait across periods break it. With ten stations a waiting
  frame meets 2.08 others under redrawn instants and 1.69 under frozen phases; at 802.11a, with 35,
  1.03 and 1.06 (`results/raw/model_check_met.csv`).
* **F61 stands where it was tested,** at 802.11a. Its general wording is withdrawn.
* **What it changes:** one sentence in the paper's simulation section and one in its limits, a remark
  in thesis ch. 8. No 802.11a capacity moves. The hardware ratio is like for like, because the radios
  redraw their instants too.
* **For a deployment:** PX4's stream is nearer to a strict timer. A swarm at 802.11b, 1 Mb/s would gain
  about 3.06, not 3.2.

## F153 — every property of the frame protocol is proven in one Tamarin model; the continuity lemma was never evidence for the link check (2026-12-30)

**Registered** as A6b (`predictions/A6b.md`, tag `prereg-A6b`), as a **confirmation**: the verdicts were
seen in an exploration first. **All 43 verdicts and all 15 on the broken models held.**

* **The model:** `formal/authbc_one.spthy`, sequence numbers, hash chain and clock together. No rule,
  restriction or lemma statement of `authbc_full.spthy` changed (`formal/compare_models.py`).
* **Why the older one did not settle:** the sender sends a link that it reads from its state, and
  nothing told Tamarin what a link can be (18 partial deconstructions). "It needs more memory" was the
  wrong reading. One proven lemma, "a link is genesis or a hash", removes them all; the 43 proofs then
  take 0.2–23 s each and at most 0.8 GB.
* **The proofs are not empty:** five models broken on purpose each give a trace against the property
  concerned (`formal/check_mutants.py`).
* ⚠️ **Continuity, as we stated it, does not test the link.** With any link accepted it is still proven:
  for an honest sender it follows from the signature and the sequence number. What the link adds is that
  two receivers that hold the same frame, each taken directly after its predecessor, hold the same
  predecessor, **even when the sender's key is revealed** (`chain_fixes_the_predecessor`).
* **Weak by nature:** gap detection and the one-tick bound follow closely from the receiver's own checks.
* **What it does not show:** perfect cryptography, one global clock, whole frames and not records, one
  session per key, no key and delta records and no group MAC. It is a proof about the model, not about
  the Python code.

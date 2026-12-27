# 02 — MATHEMATICAL FOUNDATIONS

> **Current state (2026-11-01).** Code docstrings cite this document by section (`docs/02 T3'`,
> `§6g` …), so its numbering is kept. Superseded passages carry dated correction notes in place;
> T7 is withdrawn and kept visible. The constraints as the paper states them now (Eqs. 1–6), with
> worked numbers, are in [`PROJECT_GUIDE.md`](PROJECT_GUIDE.md) §7.
All symbols per doc 01 §2. Every theorem lists its empirical validation hook.
All numeric examples below were verified by script (`pathA_opt.py`, research archive).

## T1 — Overhead-dominance threshold
**Claim.** With inline per-record authentication, the authentication byte fraction is
φ(s,g) = g/(s+g), and φ ≥ α ⇔ **s ≤ g·(1−α)/α**. In particular auth dominates (α=½)
exactly when s ≤ g.
**Proof.** φ ≥ α ⇔ g ≥ α(s+g) ⇔ g(1−α) ≥ αs. ∎
**Numbers (g=64):** JSON 358→15.2%; CBOR 130→33.0%; delta 40→61.5%. Compression moved the
bottleneck to authentication — the thesis motivation. **Validate:** E1.

## T2 — Frame-level batching optimum and the amplification law
**Setup.** Placement B/C packs b records + one auth object (g_a bytes) + header H_f into
one frame: feasibility b ≤ b_max(s) = ⌊(M − H_f − g_a)/s⌋.
**Claim (i).** Per-record auth overhead ω(b) = (g_a+H_f)/b is strictly decreasing, so the
byte-minimal feasible batch is b = b_max(s).
**Claim (ii) (amplification, see T2a for when it applies).** Relaxing the floor, per-record on-air bytes are
C(s) = s + (g_a+H_f)·s/(M−H_f−g_a) = **s · A**, with **A = M/(M − H_f − g_a) ≥ 1**.
Hence every payload byte saved by compression saves A on-air bytes **in the MTU-limited regime**,
and A grows as M shrinks (802.11: A≈1.07; LoRa M=222: A≈1.88 — the low-rate leverage, doc 30).
This is MTU-efficiency algebra, not a new law; ⚠️ **and on 802.11 the regime is never reached —
see T2a.**
> *Provenance of the A values (2026-07-28):* both were recomputed at the current g_a = 64 B
> (Ed25519). The previous figures were 1.06 and 1.35; 1.06 reproduces exactly at the superseded
> g_a = 48 B assumption (1500/1412 = 1.0623), but **1.35 could not be reproduced at g_a ∈ {48, 64,
> 96}** — the LoRa value at g_a=48 is 222/134 = 1.657. Treat the old LoRa figure as unsourced; the
> current one is 222/118 = 1.881.
**Proof.** (i) ω′(b)<0. (ii) substitute b=(M−H_f−g_a)/s into s+ω(b) and factor. ∎
**Numbers (M=1500, H_f=40, g_a=48):** CBOR b_max=10 → 138.8 B/rec, φ=6.3%; JSON b_max=3 →
387.3 B/rec, φ=7.6%; delta b_max=35 → 42.5 B/rec, φ=5.9%. Batching restores auth overhead
to O((g_a+H_f)/M) regardless of encoding. **Validate:** E2.

## T2a — Which ceiling binds, and what compression is therefore worth ⚠️ (2026-07-28)
**Motivation.** T2 derives A **at the MTU limit**, where b = b_max(s) = (M−H_f−g_a)/s makes the
overhead term proportional to s. Once freshness is enforced (docs/02 §7, audit F10) the batch may
be capped *before* the MTU, and then the derivation no longer applies.

**Two ceilings.** b* = min(b_MTU, b_fresh) with b_MTU = ⌊(M−H_f−g_a)/s⌋ and **b_fresh = ⌊Λ·D_max⌋**
(fill time dominates D(b), so the freshness ceiling depends on **neither the encoding nor the
scheme**). Freshness binds ⇔ ⌊Λ·D_max⌋ < ⌊(M−H_f−g_a)/s⌋, i.e. exactly when
**s < (M−H_f−g_a)/(⌊Λ·D_max⌋+1)**.

**Claim (marginal value of compression).**
- *MTU-limited:* C(s) = s·A, so **dC/ds = A = M/(M−H_f−g_a)** — T2 as written.
- *Freshness-limited:* b is independent of s, so C(s) = s + (g_a+H_f)/b_fresh and
  **dC/ds = 1 exactly**. Compression pays 1×, not A×, and the residual authentication cost is a
  **floor (g_a+H_f)/(Λ·D_max) that compression cannot touch at all.**
**Proof.** Differentiate C in each regime; b is constant in s in the second. ∎

**Measured consequence (802.11, M=1500, H_f=40, g_a=64, Λ=20 rec/s, D_max=250 ms).** The boundary
is s < 232.7 B. Every encoding in this study is below it — delta 45, msgpack 65.2, cbor 66.3, json
191.1 — so **freshness binds for all of them and A = 1.0745 is never operative on the 802.11 arm.**
Verified numerically: the marginal rate between adjacent encodings is 1.0000 to 12 decimal places.

**Contrast — the low-rate link is where the leverage actually lives.** On LoRa (M=222) the boundary
falls to s < 19.7 B, so the **MTU binds** for every feasible encoding and **A = 222/118 = 1.881 IS
operative**. The "compression pays ×A" leverage that motivates docs/30 is real — and this analysis
shows it is *exclusive* to the low-rate arm, which strengthens rather than weakens that motivation.

Implemented as `optimizer.binding_constraint` / `effective_amplification`. **Validate:** E2/E5.

## T3 — Loss-robustness frontier (frame-level Pareto-dominates block-level)
**Setup.** Frame-level (B/C): each frame self-verifiable ⇒ V_B = 1−p; a loss costs b
records (loss-locality). Block-level (D): b_D records span n(b_D) = ⌈(b_D·s+g_a+H_f)/M⌉
frames with one signature over all ⇒ V_D = (1−p)^n.
**Claim (i).** The verifiability constraint V ≥ 1−ε admits at most
n_max = ⌊ln(1−ε)/ln(1−p)⌋ frames; if p > 1 − √(1 − ε) (2.53 % at ε = 0.05) then n_max ≤ 1 and
block-level is infeasible beyond a single frame — i.e., **whenever two frames would miss the
robustness target, frame-level batching is forced**. This covers every p ≥ ε.
**Claim (ii).** Even when n>1 is feasible, D's byte saving over B is bounded:
ω(b_B_max) − ω(b_D) ≤ (g_a+H_f)/b_max(s) = (g_a+H_f)·s/(M−H_f−g_a) bytes/record
(≤ 8.8 B for CBOR), while verifiability degrades geometrically. On the (bytes, V) plane,
B Pareto-dominates D for all V > (1−p)^2.
**Proof.** (i) solve (1−p)^n ≥ 1−ε. (ii) ω differences telescope; bound at b_max; V_D
monotone decreasing in n. ∎  **Validate:** E3 (measured V and goodput vs b, p).

**Claim (iii) — robustness to correlated loss (audit F11, 2026-07-28).** The (1−p)^n form assumes
*independent* frame loss, which our emulator also implements — so E3's V_meas≈V_theory agreement is
a consistency check, not a validation. The conclusion nonetheless holds for **any** loss process:

> V_D(n) = P(all n frames of the block arrive) ≤ P(one given frame arrives) = 1−p = V_B,

for any stationary loss process of mean rate p, whatever its correlation — because a joint
probability cannot exceed a marginal. **Equality only at n=1.** So block-level can never
out-verify frame-level, and when ε ≤ p it can never become feasible at n ≥ 2. **Independence is the
worst case for D**; correlation narrows the gap but cannot invert it.
Quantified by Gilbert–Elliott simulation at matched mean p=0.05: V_D(n=2) rises from 0.9025
(independent) to 0.9447 at a mean burst of 10 frames and 0.9498 at 160 — asymptotically 1−p, never
past it, and never reaching the 0.95 feasibility threshold.

### T3′ — a frame coded against its predecessor is not self-verifiable (2026-10-06, audit F46) ⚠️

*Implemented: `models/frame.py` (`verifiability`, `verifiability_gilbert`, `max_ref_interval`);
measured with the decoder in the loop: `results/raw/e3_codec_loss.csv`.*

T3 says V_B = 1 − p because "each frame is self-verifiable". **That premise fails for a delta
encoding whose keyframes are rarer than its frames**, and the design this document headlined was
one: keyframe every K = 16 records, batch b = 4, so only one frame in r = K/b = 4 can be decoded
without the frame before it. A receiver cannot verify what it cannot rebuild — the signature is
over the records, not over the bytes on air — so a lost frame takes every later frame with it
until the next self-contained one.

**Statement.** Let one frame in r be self-contained (r = 1: every frame is). Frame j of a group
(j = 1…r) verifies iff it and the j − 1 before it in the group all arrive, so under independent
loss

        V(r, p) = (1/r) · Σ_{j=1..r} (1 − p)^j                                   (T3′)

V(1, p) = 1 − p is T3. V(4, 0.05) = **0.8811**: the published design missed V ≥ 0.95 at the
p = 0.05 it was specified for. The byte model had amortised the keyframe over frames that T3
treated as independent; the two had never been evaluated on one object (F45).

**Corollary — at ε ≤ p every frame must decode alone.** V(r, p) < 1 − p for all r > 1, so the
target V ≥ 1 − ε with ε ≤ p admits r = 1 only. This is claim (i) of T3 applied to a second kind
of multi-frame unit. A cleaner link buys a longer interval — r = 4 at p = 0.02 (V = 0.951),
r = 8 at p = 0.01 — and what it buys is small: 43.25 B per record at r = 1 against 39.73 at
r = 16.

**Burst loss.** For a two-state (Gilbert) process with mean loss p̄ and mean burst length B
frames, let a = p̄ / (B·(1 − p̄)) be the good-to-bad transition probability. Then

        V = (1 − p̄)/r · Σ_{j=1..r} (1 − a)^{j−1}

which is T3′ at B = 1/(1 − p̄) (memoryless) and is **larger** for longer bursts: losses that
arrive together waste fewer good frames. At p̄ = 0.05, r = 4: 0.881 independent, 0.931 at B = 4.
Bursts never rescue a dependent design at ε ≤ p̄, since V ≤ 1 − p̄ with equality only at r = 1 —
the same joint-versus-marginal argument as claim (iii).

**Length note — p is not the same number for a short frame and a long one.** T3 and T3′ give
every frame one loss probability. At a fixed bit error rate β a frame of L bytes with o bytes of
MAC overhead survives with probability (1 − β)^{8(L+o)}, so two frames on one channel satisfy

        p(L) = 1 − (1 − p_ref)^{(L + o)/(L_ref + o)}          (`frame.length_scaled_loss`)

and a batch, being a longer frame, is lost more often than the one-record frame it replaces. E10
runs this as a third loss process (`ber`): β is set so that the **one-record** lean frame
(145.8 B) is lost with probability p, and each frame is lost by its own length. At p = 0.05 the
design's 173 B frame is lost with probability **0.0573** and **V = 0.9427** — ⚠️ **below the
0.95 it meets at equal frame loss** (measured 0.947, 95 % CI [0.941, 0.952]). It reaches 0.95
only while one-record frames are lost at most **4.4 %** of the time. The budget p = ε had zero
margin (O2); read this way, the batch spends margin it does not have. Every byte and capacity
comparison in this project is at equal *frame* loss and carries this qualification.

**What changed in the design.** r = 1: every frame carries one keyframe and b − 1 deltas. The
first format then costs 74.96 B per record instead of 71.99 (−56.98 % instead of −58.68 %); the
lean format costs 43.25 (−70.33 %).

**Where the chain link sits decides the floor** (`frame_components.csv`, the two `byte model`
frame rows of the first format; drawn in `fig_bytes_vs_batch.png` by `analysis/figures_frames.py`).
With a link in every record, a record of the first format cannot cost less than its delta record,
44 B, at any batch: at b = 12 it still costs **54.32 B**. Moving that link to the frame saves
32·(1 − 1/b) B per record — 24 B at b = 4, which gives **50.96 B** — and the lean header and
record coding take the remaining 7.71 B, to 43.25 B. So of the 31.71 B between the two designs at
b = 4, three quarters is the placement of the link. ⚠️ The two first-format curves are sums of
measured parts; only the lean curve is emitted frames.

## T4 — Scheme selection: Ed25519 self-batch vs BLS cross-signer aggregation
**Own records (self-batch).** One ordinary signature covers b own records, so for
byte-cost Ed25519 and BLS are near-equivalent (64 vs 48 B amortized over b). Ed25519's
verify t_vf^ed ≈ 20–60× cheaper than a BLS pairing on RPi4-class CPUs ⇒ **Ed25519 wins
self-batching outright** (bytes ~equal, compute far lower). [Audit fix of doc 25.]
**Relayed records (cross-signer).** Forwarding b records from distinct signers:
Ed25519 must carry b·64 B; BLS aggregates to 48 B. BLS saves Δ(b) = 64 − (48+H_a)/b
bytes/record but costs Δt = t_av^bls(b)/b − t_vf^ed extra CPU per record.
**Crossover.** BLS is energy-optimal for relayed traffic iff
**P_r · 8·Δ(b)/R > P_c · Δt**, and throughput-feasible iff t_av^bls(b)/b ≤ 1/Λ.
At R=6 Mb/s: radio side ≈ P_r·75 µs vs CPU side ≈ P_c·(1–3 ms) ⇒ **Ed25519 wins on
802.11; BLS's regime is low-rate links and attestation compression** — a falsifiable,
regime-dependent rule the hardware measurements (E4/P7) will pin down.
**Proof.** Energy difference per record = P_r·8Δ/R − P_c·Δt; sign at the stated point. ∎

## T5 — Co-design theorem ("compression pays A-times, then binds")
Combining T1–T4: the joint optimum is **empirically separable** — *verified by exhaustive search
over the full grid (4 encodings × 3 schemes × 4 placements × 32 batches = 1536 points), not proven*;
a non-separable optimum would be found if one existed. Pick the smallest deterministic
encoding e* (min s), placement B (self) / C (relay) at **b\* = min(b_max(s), ⌊Λ·D_max⌋)** (T2a — on 802.11 the second
term binds), scheme per T4; total
on-air bytes per record = s·A (T2), so compression's benefit is amplified by A and grows
as b_max(s) rises, until either the verify-throughput constraint t_verify(b)·Λ ≤ 1 or the
MTU binds. **Validate:** E5 end-to-end vs baselines {A+JSON, A+CBOR, D-overagg}.

## T6 — Authentication-exclusion threshold (2026-07-28) ⚠️ **NOT NOVEL — see the prior art below**

> ⚠️ **Prior-art check, 2026-07-30 (audit F16).** The inequality below is **established**, not ours.
> Gündoğan et al. (ACM ICN 2021) compute exactly `M − H_f − g_a = s_max` for 802.15.4/NDN — 55 B of
> headers leave 73 B, and a 64 B Ed25519 signature reduces application data to 9 B — and the
> post-quantum literature reports NIST signatures as incompatible with 5G SIB1's 372 B limit, which
> is our tier 1. That a fragmented unit delivers with `(1−p)^n` is likewise standard in 6LoWPAN.
> **T6 is therefore a synthesis of two known facts and is presented as an applied threshold, not a
> theorem.** What we have not found stated elsewhere is the *composition*: that the sliced-signature
> workaround the literature proposes is foreclosed whenever ε ≤ p. The EU868 partition is
> application of a known bound to a link nobody had applied it to. This check was run *before*
> publication precisely because F9 was not.
*Implemented: `models/frame.py` (`FlatLayout.exclusion`) and `models/optimizer.py`
(`max_fragments`); pinned: `tests/unit/models/test_exclusion_t6.py`; evaluated over every data
rate: `results/raw/exclusion_matrix.csv`.*

> ⚠️ **CORRECTED 2026-10-06 (audit F47). What this section said until then, kept visible.**
> The statement was `s_max(M) = M − H_f − g_a ≥ s_min` with s_min = 13 B, applied to seven data
> rates: DR0–2 excluded by the signature, DR3 excluded "by six bytes" (7 B of room for a 13 B
> record) and — after F44 — *feasible* under an integer-keyed header (29 B of room). Two things a
> frame must carry were never charged: **the chain link**, which per-frame chaining (§9b) moves
> out of the records and into the frame, and **a record that decodes alone** (13 B was the mean
> *delta* record less its link; T3′ requires a keyframe). And the standard defines twelve data
> rates, not seven. F44's conclusion is withdrawn. The DR0–2 result was right and stands.

T1–T5 ask what a saved byte **buys**. T6 asks the prior question: **whether the link admits
authenticated, hash-chained telemetry at all.** It is a closed form, needs no simulation, and is
link-agnostic — LoRaWAN is just where it bites.

**Statement (T6′).** A frame that verifies alone carries a header H_f, one chain link L, an
authentication object g_a, and at least one record that decodes alone, s_key. A link of maximum
payload M admits such a frame **iff**

        M  ≥  H_f + L + g_a + s_key                                              (T6′)

and no choice of batch size, encoding of later records, or aggregation changes this: those decide
only how the space above the floor is used. Each term is evaluated at its smallest — a claim of
exclusion is made against the smallest frame the format can emit **at all**, not against the
frames one telemetry stream happened to produce.

**Scope — five conditions, each necessary** (four until 2026-10-09; the fifth is audit F80).
1. *The payload limit is the link's.* The limits below are LoRaWAN's regional parameters. The raw
   LoRa PHY carries 255 B at every spreading factor and is not excluded by them.
2. *One public-key signature in every frame.* A symmetric tag is smaller and authenticates a
   link, not an originator; schemes that sign once per several frames trade this bound for the
   one in T3′.
3. *No loss recovery.* Retransmission or coding across frames changes what "arrives" means.
4. *p > 1 − √(1 − ε), 2.53 % at ε = 0.05.* This is what closes fragmentation: a unit spanning n frames verifies with probability
   (1 − p)^n, so V ≥ 1 − ε requires n ≤ ⌊ln(1 − ε)/ln(1 − p)⌋, which is below 2 exactly under this condition.
   At p = 0.01 and ε = 0.05 a unit may span five frames and a signature *can* be split.
5. *The frame is this format.* The signature tier holds in any format: 64 B does not fit 51 B.
   The 115 B rates are different. A signature and a SHA-256 value are 96 B and leave **19 B**;
   the lean header at its floor (16 B) and the framing of the link field (3 B) are exactly 19.
   A hand-packed layout would leave part of those bytes for a record — fewer than the 24.0 B
   this telemetry's keyframe averages, so the rates stay out of reach *for this telemetry*, but
   not "whatever the telemetry". Of the eight exclusions, five are the problem's and three are
   the format's (`paper_numbers.exclusion` holds 19 = 16 + 3 with a guard).

**Four nested tiers, each naming what a redesign would have to change** (`FlatLayout.exclusion`):

| tier | condition | what could fix it |
|---|---|---|
| **signature** | M < g_a | a smaller authentication object only |
| **header** | g_a ≤ M < g_a + H_f | a leaner header |
| **chain link** | … < g_a + H_f + L | taking the link off the air |
| **record** | … < g_a + H_f + L + s_key | a smaller self-contained record |

**The floor of the lean format.** Node 0, sequence 0, one record of zeros — every integer at its
minimum width: H_f = 16 B, L = 35 B (32 B and its field), g_a = 64 B, s_key = 9 B. The frame is
**124 B**, and it was emitted, signed and verified, not computed. Note 16 + 35 + 64 = **115**:
header, link and signature alone are a whole 115 B payload. The first format's floor is 146 B.

**Applied to EU863-870** (RP002-1.0.3 Tables 12 and 13; all twelve data rates; 64 B signature):

| payload M | data rates | verdict | tier at the floor |
|---|---|---|---|
| 50 / 51 B | DR0, DR1, DR2, DR8, DR10 | **excluded** | signature — 64 B does not fit |
| 115 B | DR3, DR9, DR11 | **excluded** | record — nothing is left after header, link and signature |
| 222 / 242 B | DR4, DR5, DR6, DR7 | feasible | |
| *802.11* | 1500 B | feasible | |

**Eight of twelve are excluded, in both formats and under both payload tables**, and none of the
eight depends on the telemetry: each is against the format's floor. **Five are excluded in any
format; three depend on this one** (condition 5). Quote the count with that split.

**What each relaxation buys** (same artifact):

| relaxation | 50 / 51 B rates | 115 B rates |
|---|---|---|
| none | excluded | excluded |
| chain link not sent on air (floor 89 B; 99–112 B measured) | excluded | **feasible** |
| 48 B signature, the smallest standardised (floor 108 B; 118–131 B measured) | excluded (header) | ⚠️ *excluded for this telemetry only* |
| 13 B symmetric tag (floor 72 B; 82–95 B measured) | excluded | feasible |
| 13 B tag **and** no on-air link (floor 37 B; 47–60 B measured) | marginal | feasible |

Three readings of that table:
* The 115 B rates are excluded **by the chain link**, not by the signature: remove the link and
  they fit with 64 B signatures.
* ⚠️ A 48 B signature misses 115 B by **three bytes** for this telemetry (118 B) while a frame of
  zeros would fit (108 B). That is not an exclusion and is not counted as one.
* At 50 / 51 B header and link are 51–58 B before any tag or record: **a hash-chained frame does
  not fit under any authenticator.** The exclusion there is two independent facts, not one.

48 B is a compressed BLS12-381 G1 point in the `minimal-signature-size` variant of
draft-irtf-cfrg-bls-signature-05, which the draft states targets **126-bit security** (not 128 —
corrected 2026-07-29, item A5); the same draft records ECDSA at 64 B.

**Why this matters to the thesis.** It converts the low-rate arm from a table of numbers into a
negative result with a stated domain: co-design has a boundary, T6′ is that boundary, and the
table of relaxations says what each way across it costs.

## ~~T7 — Medium-exclusion threshold~~ — **WITHDRAWN 2026-07-29, same day it was written** ⚠️
*Retracted by its own validation experiment (D3, `results/raw/ns3_delay.csv`). Kept visible rather
than deleted, because the way it failed is instructive.*

**What was claimed.** That capacity can exclude what frame size permits, with the exclusion
threshold at **U ≥ 1** — U being offered load over *saturation* throughput. From that: at N = 50
under the 3GPP 100 ms bound only 4 operating points are runnable, only 2 batch, and the achievable
authentication cut caps at **50 %**.

**Why it is wrong.** U ≥ 1 is not a feasibility boundary. Saturation throughput is what the channel
carries when *every* node is backlogged; a lightly loaded channel collides far less and carries
substantially more. NS-3 measurement at N = 50, 288 B broadcast:

| U (offered ÷ saturation) | delivered | mean delay | access delay omitted by D(b) |
|---|---|---|---|
| 0.111 | 1.0000 | 0.50 ms | +0.011 ms |
| 0.557 *(reference point)* | 0.9898 | 0.52 ms | **+0.033 ms** |
| 1.003 | 0.9884 | 0.57 ms | +0.073 ms |
| 1.672 | 0.9808 | 0.63 ms | +0.133 ms |
| 2.230 | 0.9719 | 0.69 ms | +0.199 ms |
| **≈2.435** | **0.9500** | — | — *(V = 1−ε crossing, **interpolated** between the measured U=2.230 and U=3.345 rows)* |
| 3.345 | 0.9292 | 0.92 ms | +0.418 ms |
| 6.690 | 0.4228 | 2.69 ms | +2.185 ms |

*(N=50, 288 B broadcast, 5 seeds × 20 s per point; `results/raw/ns3_delay.csv`.)*

**The system is still delivering 98.8 % of frames at U = 1.00.** The real boundary — where
verifiability falls to V = 0.95 — sits at **U ≈ 2.435** (interpolated), and at that boundary the 3GPP-compliant
configuration (Λ = 50 Hz, D = 100 ms, U = 1.394) is comfortably **feasible**. So the claimed
exclusion does not exist at N = 50, and the "50 % ceiling" was an artifact of the wrong threshold.

**Second structural error.** The theorem assumed overload manifests as *delay*. It does not:
**802.11 broadcast has no ARQ and no queue buildup**, so excess offered load is dropped, not
queued. Even at U = 8.9 — nine times saturation throughput — mean delay is 2.7 ms. Overload
degrades **delivery**, never latency. Any capacity argument here must be made in V, not in D.

### What survives: the latency–capacity coupling (a cost, not an exclusion)
The underlying mechanism is real and worth stating. Because b ≤ ⌊Λ·D_max⌋ (T2a), tightening the
freshness deadline **shrinks the batch** and therefore **raises the frame rate** the medium must
carry for the same Λ. Latency and capacity genuinely pull in opposite directions. Measured against
the V ≥ 0.95 boundary, that costs swarm size rather than forbidding operation:

| operating point | b | bytes | largest neighbourhood (V ≥ 0.95) |
|---|---|---|---|
| Λ = 20, D = 250 ms *(reference)* | 4 | 58.68 % cut | **N ≤ 213** |
| Λ = 50, D = 100 ms *(3GPP-compliant)* | 4 | **58.68 % cut — identical** | **N ≤ 100** |

**Meeting the standard's deadline costs a factor of two in supportable swarm size and nothing in
bytes.** That is the honest, measured statement, and it is a better result than the theorem it
replaces: the co-design is standards-compliant, and the price is quantified.

**Lesson recorded.** T7 was written from a model quantity (saturation throughput) treated as a
physical limit, and published into docs and the paper before the experiment that tested it existed.
The validation was already scheduled as item D3; running it first would have prevented the claim.

## 6. Channel model — Bianchi DCF (802.11, saturation)
Fixed point over (τ, p_c): τ = 2(1−2p_c) / [(1−2p_c)(W+1) + p_c·W(1−(2p_c)^m)],
p_c = 1−(1−τ)^{N−1}; W=16, m=6. **Solve with damped iteration** p←0.7p+0.3p_new,
tol 1e−12 (undamped oscillates at high N — verified).

**Slot durations — airtime is QUANTISED, not linear (decision D9, 2026-07-28).** An 802.11a PHY
transmits whole 4 µs OFDM symbols and prepends 16 SERVICE + 6 TAIL bits; the MAC carries 36 B of
overhead (LLC/SNAP 8 + MAC header 24 + FCS 4). Therefore:

    PPDU(N) = T_phy + ceil((16 + 8N + 6) / (R·4 µs)) · 4 µs        [N = PSDU bytes]
    T_s(L)  = PPDU(L+36) + SIFS + T_ack + DIFS                     [unicast success]
    T_c(L)  = PPDU(L+36) + DIFS                                    [collision]
    T_air(L)= PPDU(L+36) + DIFS                                    [broadcast; the energy model]
    T_ack   = PPDU(14) = 44 µs

with T_phy=20 µs, SIFS=16 µs, slot=9 µs, DIFS=34 µs. Throughput S = P_tr·P_s·E[payload]/E[slot].

**There is deliberately no "T_fx ≈ 123 µs" constant and no affine `T_air(L) = T_fx + 8L/R`.**
Airtime is a *step* function of L, so no fixed part plus linear term exists. The superseded
continuous form understated a 1400 B data frame by **0.41 %** and an ACK by **12.1 %** measured
against NS-3 3.41 (audit A1); it also used 34 B of MAC overhead instead of the real 36 B.

Verified: PPDU(1436) = 1940 µs and PPDU(14) = 44 µs, both matching NS-3 3.41 exactly, and the
post-success deferral floor SIFS+T_ack+DIFS = 94 µs matching the measured trace.

**Validate:** E5 vs NS-3; expect and *report* known gaps rather than force-fitting. Measured
against NS-3 (**30 seeds**, F30): unicast agrees to **+1.29 … −0.40 %** across N=5–50, broadcast (Ma & Chen) to
**≤1.44 %** — both re-measured on **ns-3.48** after the D4 migration (2026-07-29). On ns-3.41 the
same comparison read +0.6/−2.9 % and ≤1.1 %: **unicast agreement improved, broadcast widened
slightly**, and both are reported rather than quoting whichever version flattered the model.

### 6b. Channel capacity as a co-design constraint (2026-07-28, audit F12)
The channel model was validated against NS-3 but never *used* by the optimizer. It is now a hard
constraint, which turns "how many bytes?" into the question an operator actually asks —
**how many UAVs, at what telemetry rate?**

    U = frames offered / frames deliverable
      = (N_local·Λ_i / b) ÷ (S(N_local, frame) / 8·frame)          [S from §6a, Ma & Chen]

Capacity is **strongly frame-size dependent** — small frames pay the preamble and signature
overhead more often — so U must be evaluated at each configuration's own frame size. Evaluating a
284 B design against the 1400 B figure the NS-3 matrix happens to use overstates headroom by ~2× at
the critical corner.

**Envelope** (`results/raw/capacity_envelope.csv`, `make exp-capacity`), delta + Ed25519 + B:

| N_local | 1 Hz | 5 Hz | 10 Hz | **20 Hz** | 50 Hz |
|---|---|---|---|---|---|
| 20 | 0.02 | 0.10 | 0.12 | 0.14 | 0.26 |
| 35 | 0.05 | 0.25 | 0.30 | 0.35 | 0.65 |
| **50** | 0.07 | 0.35 | 0.42 | **0.50** | 0.91 |
| 75 | 0.09 | 0.47 | 0.57 | 0.67 | **over** |
| 100 | 0.12 | 0.61 | 0.72 | 0.86 | **over** |

PX4's companion-computer rate (50 Hz) is supported to ~50 UAVs; the chosen (50, 20 Hz) point sits
at exactly 50 % utilisation.

**A result, not just a constraint: the baselines cannot physically run at fleet scale.** At
N_local=50, Λ_i=20 the inline baselines demand more frames than the medium delivers —
**A+JSON U = 2.28, A+CBOR U = 1.53** — against the co-design optimum's **U = 0.55**. The
optimisation is not merely more efficient than the Pillar-1 baseline; at this fleet size it is the
difference between working and not working.

⚠️ **This is a THROUGHPUT envelope only.** D(b) in §7 carries no channel-access delay — its M/M/1
term covers a node's own frame queue (ρ ≈ 0.002 here), not waiting for a contended medium. As U
approaches 1 the DCF saturates and real latency rises far above the modelled D(b), *invisibly*.
Read `channel_util` alongside any freshness figure; treat D(b) as credible only at low U. Modelling
DCF access delay is open work.

### 6a. Broadcast is a DIFFERENT model — do not reduce the unicast one ⚠️
The above is the **ACK/unicast** model. AUTHBC's telemetry substrate is **broadcast**, which never
ACKs, never retransmits, and therefore never doubles CW. The obvious reduction — keep the formula,
drop the ACK, fix τ = 2/(W+1) — is **WRONG**: it under-predicts NS-3 by **16× at N=50** (audit F9).
This project used that reduction until P7; it is retained in code only as a labelled failure.

Use instead **Ma & Chen's broadcast model** (`models.broadcast_dcf`), which accounts for the
**backoff counter Consecutive Freeze Process (CFP)**: with CW frozen at W₀, a station that has
just transmitted redraws its backoff and may draw **0**, taking the medium immediately after DIFS,
while every station that deferred necessarily holds a counter ≥ 1. In unicast the ACK timeout
(> DIFS) blocks colliders from doing this, so CFP can only follow a success; **in broadcast there
is no ACK timeout, so every collider can seize the next slot**, and with W₀ small relative to N
this becomes the dominant way any frame succeeds alone.

    τ_s = 2/W₀                                  (NOT 2/(W+1))
    τ_f(i) = τ_s / W₀^i                          (i-th freeze stage)
    p_bs = 1−(1−τ_s)^n ,  p_ss = n·τ_s(1−τ_s)^{n−1}
    E[N_sf] = Σ_i n·τ_f(i)(1−τ_f(i))^{n−1} ,  E[N_bf] = Σ_i 1−(1−τ_f(i))^n
    S = (p_ss + E[N_sf])·8L / (σ + (p_bs + E[N_bf])·T),  T = T_phy + 8(L+MAC)/R + DIFS + δ

Verified against our own NS-3 runs (802.11a, 6 Mb/s, W₀=16, L=1400 B): **saturation throughput**
agrees to **≤0.36 %** on ns-3.41 and **≤1.44 %** on ns-3.48, at N = 5, 10, 20, 35, 50 — a regime the
original papers did not test (they used W₀ = 32 and 128 at 1 Mb/s).

All three quantities are **independently measured** from the PHY trace (`ns3_dcf_residual.csv`,
broadcast rows, median over seeds). Full bounds, both simulator versions:

| quantity | ns-3.41 | ns-3.48 |
|---|---|---|
| success probability p_s | ≤0.36 % | **≤2.49 %** (N=35) |
| idle slots per busy period | ≤0.75 % | **≤0.47 %** |
| saturation throughput | ≤0.36 % | **≤1.44 %** |

⚠️ *Two corrections, 2026-07-29.* The previous text said "all within ≤0.36 %"; the idle-slot column
actually reaches **0.75 %** at N=10 on ns-3.41 — visible in the p7 audit's own table and simply
mis-summarised. And on ns-3.48 the overall bound widens to **≤2.49 %**. (An intermediate claim that
these were not independent measurements — audit F15 — was **retracted**: it rested on a
broadcast/unicast filtering error and on treating an expected correlation as evidence.)

**References (verified from primary sources, docs/literature/):**
- G. Bianchi, "Performance Analysis of the IEEE 802.11 Distributed Coordination Function,"
  *IEEE JSAC* 18(3):535–547, 2000. doi:10.1109/49.840210
- X. Ma and X. Chen, "Saturation Performance of IEEE 802.11 Broadcast Networks,"
  *IEEE Communications Letters* 11(8):686–688, Aug. 2007. doi:10.1109/LCOMM.2007.070040
  *(the letter's eq. (6) misprints p_ss; use the journal's eq. (8))*
- X. Ma and X. Chen, "Performance Analysis of IEEE 802.11 Broadcast Scheme in Ad Hoc Wireless
  LANs," *IEEE Trans. Veh. Technol.* 57(6):3757–3768, Nov. 2008. doi:10.1109/TVT.2008.918731
- I. Tinnirello, G. Bianchi, Y. Xiao, "Refinements on IEEE 802.11 Distributed Coordination
  Function Modeling Approaches," *IEEE Trans. Veh. Technol.* 59(3):1055–1067, Mar. 2010 —
  the unicast counterpart ("anomalous slots"); confirms consecutive channel slots are correlated.

**Decision D9 applied (2026-07-28):** the exact quantised form above is now normative and is used
by **every** consumer — the NS-3 comparison, `models.energy`, and `channel.airtime` — so the repo
has exactly one airtime implementation. Re-freeze consequences: E5's energy column moved
**+0.096 %** (52.1487 → 52.1985 µJ) and E3's goodput **−2.1 %** (small frames pay proportionally
more for symbol rounding). The **auth-byte headline is byte-based and did not move under D9**.
(It later changed for an unrelated reason — freshness enforcement, audit F10 — to **75.00 %, PASS**.)

*Scope note:* T4/E4's ΔRADIO = 8·Δbytes/R is a byte *difference*, which quantisation makes
frame-size dependent (±5 % on ~43 µs). E4 is left on the continuous form: the verdict has ~90×
margin (min κ\* = 31.64 vs plausible κ = 0.34), so no conclusion is sensitive to it.

### 6c. Two constraints the envelope did not show (2026-10-06)

**The receiver's CPU.** A receiver verifies every frame of every neighbour and hashes every
record to check the chain. One neighbour sending Λ rec/s in batches of b, with k signatures per
frame, costs

    c = (Λ/b)·k·t_verify + Λ·t_hash        seconds of CPU per second

and one core is exhausted at **N_cpu = 1 + ⌊1/c⌋** (`frame_experiments.cpu_seconds_per_neighbour`;
the receiver's own sending is not charged — signing is b times rarer than verifying a
neighbourhood). With the timings measured on the Raspberry Pi 4 (`p1_crypto.authbc-pi4a.csv`,
t_hash = 2.7455 µs) at Λ = 50, b = 4, `design_ladder.csv` column `n_cpu_one_core` reads:

| configuration | N_cpu | binds before the channel? |
|---|---|---|
| Ed25519, one signature per frame | **296** | no |
| Ed25519, a signature on every record (k = b, or b = 1) | **77** | see `binds_at_v95` per configuration |
| ECDSA P-256, one signature per frame | **237** | no |
| BLS (96 B, pairing verification), one signature per frame | **10** | **yes** — below even N_sat |

So batching buys CPU as well as bytes (÷ b on the dominant term), and **BLS at this rate is
excluded by the receiver, not by the radio** — a statement about per-frame verification of
independent signers at 50 rec/s, not about BLS aggregation, which T4 treats.
⚠️ One core, one board, no batch-verification API and no parallelism: N_cpu is an order of
magnitude, not a design figure.

**The PHY as a parameter** (`models/phy.py`, `results/raw/phy_sweep.csv`, E15). Every capacity
above is at 802.11a, 6 Mb/s, 20 MHz, because that is where the broadcast model was validated.
Whether 6 Mb/s is a special case is answered by the same closed form with other timing
constants — ⚠️ **a model prediction at every rate but one**; the artifact carries a `validated`
column and only the 6 Mb/s rows set it.

What the sweep shows is a mechanism, not a set of capacities. A frame costs a fixed channel time
before it carries a payload byte — preamble + SIGNAL, MAC/LLC overhead, SERVICE and TAIL bits,
DIFS and the mean backoff (`OfdmPhy.fixed_cost_s`): **173 µs at 6 Mb/s**, and it falls far more
slowly than the payload time as the rate rises (134 µs at 24 Mb/s). Batching divides exactly that
fixed term by b. So the **N_sat ratio of design to per-record baseline grows with the PHY rate**
(lean format: 2.6 at 6 Mb/s → 4.3 at 24 Mb/s on 20 MHz; 2.0 → 3.4 on the 10 MHz channel of
802.11p): a faster PHY makes batching matter more, not less. The ratios are of N_sat, the only
capacity the model defines; the V ≥ 0.95 capacity is simulated (§6e) and at 6 Mb/s only.

### 6d. What certificates cost (2026-10-06; the term itself dates from F34)

A receiver can only verify a signature if it holds the signer's public key, bound to an identity.
The byte model charged nothing for that. `optimizer.bytes_per_record(…, cert_bytes, cert_period)`
has carried the term since the CLAS comparison (added **before** those figures were fetched —
see the method rule in `CLAUDE.md`), with defaults 0/1 so that frozen artifacts are bit-identical.
E11 charges the policy the deployed V2X standards use: a full certificate in one message of
every five and an 8-octet digest of it in the other four (ETSI TS 103 097 `HashedId8`; sizes as
measured in NDSS 2024):

    cert per frame = (162 + 4·8) / 5 = 38.8 B           charged per FRAME, not per record

so a batch of b divides it by b like any other per-frame cost — **9.7 B/record at b = 4 against
38.8 B/record for a frame per record**. `design_ladder.csv` carries both `bytes_per_rec` and
`bytes_per_rec_with_cert`, and the paper's table prints both columns (revision decision R13, `DECISIONS.md`) so that
neither accounting is hidden behind the other.

⚠️ **Two limits.** (i) The charge is an upper bound for this design: implicit (ECQV) certificates
of IEEE 1609.2 are smaller and were never priced (`docs/OPEN_ITEMS.md`). (ii) Capacities are
simulated **without** the certificate bytes: one frame in five would be 162 B longer, and no
simulation here sends such a frame. The certificate columns are byte accounting only.

### 6e. The V ≥ 0.95 capacity is SIMULATED per configuration, not derived (2026-10-06) ⚠️

Until October 2026 every "N_max at V ≥ 0.95" in this project was `n_max(…, u_ceiling = 2.435)`:
one utilisation ceiling, measured in ns-3 at N = 50 with a 288 B frame, applied to every frame
size and rate. That assumed the ceiling does not depend on N or on the frame. **It does.** The
prediction that direct simulation would agree within ±10 % was committed before the runs and
failed (−23.2 % for the lean design); the utilisation at the simulated crossing ranges over
U\* = 1.98–2.61. The whole record — pre-registration, outcome, three follow-ups and which of
their predictions failed — is `predictions/NMAX_DIRECT_EXPECTATIONS.md`; it is not repeated here.

**The definition now in force.** For a configuration (frame bytes L, batch b, rate Λ):

    V̄(N)   = mean over seeds of (frames received by a node) / (frames sent to it),  ns-3, 20 s
    N_max  = the largest N on the simulated grid with V̄(N) ≥ 0.95        (`stats.crossing_point`)
    CI     = percentile bootstrap over seeds of that same statistic       (`threshold_crossing_ci`)
    N_x    = the N at which the piecewise-linear V̄ crosses 0.95           (`interpolated_crossing`)

`ns3/run_nmax_direct.py` runs it (30 seeds per N) and writes `results/raw/ns3_nmax_direct.csv`;
`design_ladder.csv` reads its `n_max_v95` from there and keeps the old figure in
`n_max_load_ceiling` beside `load_ceiling_error_pct` — as the approximation it was, never as the
value. A configuration that was not simulated has **no** V ≥ 0.95 capacity in any artifact.

**The traffic source is part of the definition.** `authbc-delay.cc`'s default sources are
strictly periodic, so nodes keep their relative phases for a whole run; ns-3.48 raises CCA-busy
only at the end of a 4 µs preamble-detection period, and two nodes whose phases fall inside it
collide in every period. A run is then one phase configuration: in the worst seed at N = 29, four
nodes deliver nothing and 22 lose nothing. Follow-ups F1 and F1b established, with predictions
registered first, that this inflates the **per-run spread** (sd 0.034 frozen → 0.0016 with phases
redrawn every period) and moves the mean by less than the 0.005 registered (measured: +0.003 over
the 14 points run under both, with crossings 1–9 % higher — a difference the shared seeds cannot
yet separate from sampling error). By the rule registered in F1b, every
reported capacity uses a send time drawn uniformly within each sending period
(`--txJitterMs` = one period; config key `nmax_source: period`). ⚠️ Two of the follow-ups'
predictions failed and are recorded as failures there.

**A closed form that survived a held-out test (F54).** At the 5 % level, loss is a line in
airtime. With f = Λ/b the frames per second a node sends and T = `bianchi.t_broadcast(L)`,

    0.05 = N·f·(a·T + c)   ⇒   N_max ≈ 0.05 / ( f·(a·T + c) ),      a = 0.0710,  c = 8 µs

c is fixed at twice ns-3's preamble-detection period; a is the mean of the six slopes implied by
the calibration cells (`analysis/nmax_airtime_line.py`). Seven configurations it was not fitted
to were predicted before they were simulated: all seven fell within **3.4 %** (registered
tolerance 6 %), where the single ceiling misses the thirteen by up to **15.3 %**.
⚠️ **Domain, and it is narrow:** one collision domain, 802.11a at 6 Mb/s, the 5 % level only,
frames of 146–565 B, 5–50 frames/s, 32–308 nodes, in ns-3. The residuals are ordered by frame
rate (+3.6 % at 50 /s to −2.4 % at 5 /s) — do not extrapolate. **The line is for interpolating
and for understanding; a quoted capacity is always a simulated value.**

### 6f. Where the classical stream-signing schemes stand (2026-10-06, E17) — sizes MODELLED, capacity SIMULATED (F3, 2026-10-07)

Amortising one signature over many packets is a classical problem, and the review asked where
this work stands against it. `models/stream_auth.py` works each scheme's per-packet cost from
the paper that defined it; `results/raw/stream_baselines.csv` (`make exp-frames`) places each at
the adopted point as **the lean one-record frame with that authenticator in place of the
signature** — same header, same chain link, same record. ⚠️ None is implemented;
digest and signature sizes are this project's (SHA-256 32 B, Ed25519 64 B), not the papers'
(MD5, SHA-1, RSA, 80-bit truncations). Two capacities are given: the saturation bound N_sat of
§6a, and **N_max from the direct ns-3 search of §6e on a frame of that size at that rate**
(five more cells; their crossings were predicted with the airtime line and committed before
the runs — `predictions/NMAX_DIRECT_EXPECTATIONS.md`, follow-up F3; all five held). ⚠️ For a scheme
whose packets do not verify alone, N_max counts frames *delivered* and is an upper bound on
records *verified*.

| scheme | authenticator per packet | frames/s per node | B/record | N_sat | N_max [95 %] | verifies alone | non-repudiation |
|---|---|---|---|---|---|---|---|
| MAVLink 2 signing | 1 + 6 + 6 = **13 B** | 50 | 93.8 | **23** | **42** [41, 42] | yes | no — any holder of the shared key can sign |
| TESLA (Perrig et al. 2000, prototype) | MAC 10 + key 10 + index 4 = **24 B** | 50 | 105.8 | 22 | 40 [40, 40] ⚠️ upper bound | no — after the key is disclosed | no — the MAC key is disclosed |
| Gennaro–Rohatgi 1997 | digest of the next packet, **32 B** | 50 | 113.8 | 21 | 39 [39, 39] ⚠️ upper bound | no — needs every earlier packet | yes |
| EMSS (two digests, signature packet per 100) | **64 B** (+128 B per 100) | 50.5 | 147.3 | 20 | 34 [34, 34] ⚠️ upper bound | no — after the next signature packet | yes |
| Wong–Lam tree, block of 4 | 64 + 2·32 + 1 = **129 B** | 50 | 210.8 | 17 | 28 [28, 29] | yes | yes |
| a signature on every record | **64 B** | 50 | 145.8 | 20 | 35 [35, 35] | yes | yes |
| **this design**, b = 4 | 64 B per frame = 16 B/record | **12.5** | **43.25** | **52** | **124** [124, 125] | yes (per frame) | yes |

**What the table shows.** Every one of these schemes spreads *one authenticator across packets*
and still sends **a frame per record**. On a contended channel a frame costs 173 µs before its
first payload byte (§6c), so the authenticator's size hardly matters: replacing a 64 B signature
by a 13 B tag — giving up non-repudiation — moves N_sat from 20 to **23** and the simulated N_max
from 35 to **42**. Putting four records in a frame moves them to **52** and **124**. The stream-signing literature amortises the signing *cost*; the cost
that binds here is the *frame*, and only batching divides it.

**What it does not show.** (i) Tree chaining is the one classical scheme that keeps both
properties the ledger needs — each packet verifies alone and its origin can be shown to a third
party — and it pays for
them in bytes (129 B per packet at a block of four, growing with log₂ of the block).
(ii) Batching has a cost none of the per-packet schemes has: a lost frame takes b records, and
the records wait for the batch to fill. TESLA and EMSS delay *verification* at the receiver;
this design delays *transmission* at the sender. (iii) A scheme with a much smaller frame is
also lost less often at a given bit error rate (T3′, length note) — an advantage this table
does not credit.

### 6g. Why the crossing is where it is — two mechanisms, nothing fitted (2026-10-08, F58)

§6e simulates each capacity and the airtime line of F54 fits them with one constant. Neither
says *why* loss reaches 5 % where it does. This section does, from the access rule alone.

**The scenario, as the rule sees it.** N stations, one collision domain, broadcast: no
acknowledgement, no retransmission, a contention window that never grows (W = 16 slots). Each
station sends one frame per period 1/f at an instant drawn uniformly in the period. A frame
holds the medium for T = airtime + DIFS (`bianchi.t_broadcast`). A frame that arrives while the
medium is held **defers**: it draws a counter from {0 … W−1}, counts idle slots after DIFS and
sends at zero. A frame that arrives with the medium idle for DIFS is sent at once.

**A frame is lost in exactly two ways.**

1. **A tie.** Two deferring stations whose counters reach zero in the same slot send together.
   Any two stations that are waiting at the same moment tie with probability **1/W** — whether
   both drew fresh, or one holds a counter frozen from an earlier round (a frozen counter is
   ≥ 1, the other's fresh draw is uniform, and they are equal with probability 1/W either way).
2. **The detection window.** A station cannot sense a transmission in its first δ = 4 µs
   (the simulator's preamble-detection time). Whoever decides to send inside that window —
   an arrival that finds the medium apparently idle, or a counter that runs out — sends too.

**A closed form, with nothing fitted.** Let ρ = (N−1)·f·T, the share of time the others hold
the medium. A frame defers with probability ρ. In a queue of such frames a deferring frame
meets ρ/(2(1−ρ)) others already waiting and as many again arrive while it waits (M/D/1), so it
shares its wait with K = ρ/(1−ρ) others and ties with probability 1 − (1−1/W)^K. The window
adds a collision whenever another station starts within ±δ:

    loss(N) ≈ ρ · [ 1 − (1 − 1/W)^(ρ/(1−ρ)) ]  +  (N−1) · f · 2δ

Solved for loss = 0.05 this puts the eighteen simulated crossings within **5.5 %** (mean 2.3 %),
its error ordered by frame length — short frames are flattered, because the time counters take
to run down, which the queue ignores, is a larger share of a short frame.

**What the fitted slope was.** To first order the tie term is ρ²/(W(1−ρ)), so the line's
a·T·N·f is a·ρ with **a = ρ / (W·(1−ρ))**. The eighteen configurations reach 5 % loss at
occupancies of 0.48–0.60, 0.53 on average, where that expression runs from 0.058 to 0.092 and
is **0.071** at the average — the value the fit found. One constant served because the
occupancy at the crossing varies little; it served only to a few percent because it does vary. It sat
near 1/W = 0.0625 because ρ/(1−ρ) happens to be near 1 there, not because the slope *is* 1/W.
Its constant c = 8 µs is 2δ exactly, as it was registered. ⚠️ So the line is the tangent of a curve at one loss level:
at 2 % or 10 % loss, or with another window, it has no reason to hold, and §F5 shows the three
readings part there.

**The exact version** is `src/authbc/sim/dcf_unsaturated.py`: an event simulator of the rule
above — arrival times, carrier sense, counters, post-transmission backoff — with no PHY, no
channel, no packets, and no code of ns-3's. Its constants are the standard's (slot 9 µs,
DIFS 34 µs, W = 16) and the simulator's δ. Against every point ns-3 has run at the designated
source (`results/raw/dcf_model_vs_ns3.csv`, `python analysis/dcf_model_check.py --compare`):

| | this model | the fitted line | the single ceiling |
|---|---|---|---|
| crossings compared | 18 | 18 | 13 |
| worst error | **1.2 %** | 4.0 % | 15.3 % |
| mean absolute error | **0.5 %** | 2.6 % | — |
| delivered fraction, worst of 153 points | **0.0023** | — | — |

Ties are 51–85 % of the loss, more for long frames; the window is the rest.

⚠️ **This is a comparison, not a prediction.** The model was written beside one of those
eighteen cells, and an omission in it — half of the window, the case of an arrival just
*before* a counter runs out — was found from that cell's numbers. Its predictions are for
conditions no run had been made at: the window doubled, and the 2 % and 10 % loss levels
(`results/raw/dcf_model_predictions.csv`), committed before their runs. The registration and
its outcome are follow-up F5 of `predictions/NMAX_DIRECT_EXPECTATIONS.md`: **all six ns-3 crossings
fell within 1.73 % of the model's** (band ±3 %). With the window doubled the per-record cell
goes from 35.3 to **39.2** neighbours (model 39.1) — an eighth more, not twice, because a
longer countdown keeps more stations waiting together.

⚠️ **What it does not show.** The model and ns-3 implement one standard. Their agreement says
the capacities of §6e follow from that rule and a 4 µs detection time; it does not say a radio
behaves so. Capture, hidden terminals and a real preamble detector are outside both
(`OPEN_ITEMS` G4).

> **2026-11-03 (F114, F115).** `src/authbc/sim/dcf_unsaturated.py` let a station whose next frame
> reached its queue inside the detection window of its own transmission send that frame as well:
> a station colliding with itself. At the capacity cells this never happens to within 1–2 frames in 900 000;
> at two boards and 124–211 frames/s it makes the loss 1–2 % too high (F114). The file is frozen and
> stays as registered. `src/authbc/sim/dcf_own_queue.py` is the same loop without the defect, with
> the radio's rule for its own queued frames as a parameter (G27, `predictions/G27.md`).

### 6h. Unequal received power and capture — the same access rule, one more question (2026-10-09, F85)

§6g and every capacity of this work put all stations at one point: equal received power, so a
frame that overlaps another is lost at every receiver. A review named that scenario as the
weakest point of the paper (audit F80). `authbc.sim.dcf_capture` keeps the access rule of §6g
— it calls the same simulator and changes nothing in it — and places the stations uniformly
in a disc of radius R with received power falling as d⁻² (free space; distances under the
simulator's reference metre count as one metre). For each group of frames that start together,
and each station r that is not itself sending:

    r receives the strongest frame i of the group  iff  P(i→r) ≥ θ · Σ_{j ≠ i} P(j→r),   θ = 4 dB

and receives none of the others. A frame sent alone reaches every other station. The delivered
fraction is receptions over frames sent times (N − 1).

**Where θ comes from — read in the simulator's source, not chosen.** In ns-3.48 each arriving
preamble opens a 4 µs detection period; at its end `PhyEntity::EndPreambleDetectionPeriod`
keeps the strongest of the preambles then present and asks
`ThresholdPreambleDetectionModel::IsPreambleDetected`, whose defaults are a signal-to-
interference-and-noise ratio of **4 dB** and a level of −82 dBm. Frames that start together
are exactly what the access rule produces when it fails: a tie, or a decision inside the
detection time.

**What the model does not have.** (i) Carrier sensing is perfect, as in §6g. That holds while
every pair is within energy-detection range (−62 dBm: 37 m at the simulator's 16 dBm
transmit power and its reference loss of 46.68 dB at one metre; the 15 m disc is 30 m across).
Beyond it a station senses others by their preamble, and a
station that can lock onto neither of two colliding frames may take the medium for idle and
send over them. (ii) Noise: negligible at the radii used (the weakest signal at 200 m is
17 dB above the floor). (iii) Hidden stations: every pair is within decoding range at both
radii registered.

**Scale.** With d⁻² the ratios of received powers do not change when the disc is scaled, so the
model gives the same answer at every radius above a few metres; only the simulator can say
whether 100 m differs from 15 m, and by (i) it may.

## 9. LoRa arm — EU868, its OWN parameter set (2026-07-28) ⚠️
**The 802.11 arm's numbers do not transfer.** They differ by two to three orders of magnitude and
the binding constraint is different *in kind*: a regulatory airtime quota, not a frame size or a
latency budget. `models/lora.py` implements this arm; `experiments/lora/` runs it separately.

**Sources (both retrieved and read in full, not recalled):**
- **Semtech SX1276/77/78/79 datasheet, Rev. 7, May 2020** — §4.1.1.5 (Rs = BW/2^SF) and §4.1.1.7
  "Time on air", p. 32:

      Tsym      = 2^SF / BW
      Tpreamble = (npreamble + 4.25)·Tsym
      npayload  = 8 + max(ceil((8·PL − 4·SF + 28 + 16·CRC − 20·IH)/(4·(SF − 2·DE)))·(CR+4), 0)
      Tpacket   = Tpreamble + npayload·Tsym

- **LoRa Alliance RP002-1.0.3 Regional Parameters (2021)** — Table 8 (EU863-870 DR→SF/BW/bitrate),
  Table 13 (max application payload N, *non*-repeater-compatible), regional summary: EU868
  **Duty Cycle < 1 %**. *(docs/02's earlier "LoRa M=222" is Table 12, the **repeater-compatible**
  figure; the non-repeater limit is **242 B**. Provenance now stated.)*

**Λ and D are DERIVED here, not configured.** A frame of airtime T may repeat only every T/duty, so
the sustainable rate is Λ = b·duty/T and the freshness of the oldest record in a batch is that same
interval. **Duty cycle fixes both**, so this arm has no independent D_max to trade against bytes the
way 802.11 does (T2a). This is the **third regime**:

| regime | what caps the batch | where |
|---|---|---|
| MTU-limited | frame size | — |
| freshness-limited | Λ·D_max | **802.11** |
| **duty-cycle-limited** | regulatory airtime quota | **LoRa** |

### Two findings (measured, `results/raw/lora_eu868.csv`)

**(1) Authentication does not fit at all below DR4 — and this is a theorem, not a measurement.**
Per-frame overhead is H_f 44 (**measured**, docs/01 §2a) + signature 64 = **108 B**, against a
regional limit of 51 B at DR0–DR2 and 115 B at DR3, which leaves 7 B — under the 13 B smallest
AUTHBC record. Only DR4/5/6 are feasible, and JSON never fits. **See T6** for the general form, the
proof that fragmenting cannot escape it, and the tier structure: DR0–DR2 fail on the *signature
alone* (64 B > 51 B payload, so no encoding or header design can rescue them), while DR3 fails on
the encoding by **six bytes**.

**(2) The sustainable rate is 55–193× below the 802.11 arm.** At DR5, delta, per-frame chaining,
b=7: frame 231 B, so one frame per **38.4 s** and **Λ = 0.182 rec/s** — a record every 5.5 s, against
the 802.11 arm's 20 rec/s (**110×**). Freshness is likewise **38.4 s**, i.e. **154× the 802.11 D_max
of 250 ms**. Under the 802.11 per-record format it is worse still (Λ = 0.060 rec/s at DR5, **333×**
below).

### 9c. The LoRa capacity envelope — SIMULATED, not derived (D2, 2026-07-29)
*Artifact: `results/raw/lora_capacity.csv` · scenario `ns3/authbc-lora-capacity.cc` on ns-3.48 with
the signetlabdei LoRaWAN module · driver `ns3/run_lora_capacity.py`.*

Everything else in this arm is analytical, deliberately: time on air is the SX1276 formula and the
sustainable rate is the duty cycle, both deterministic, so simulating them would be circular.
Exactly one quantity resists that — **how many nodes can share the channel** — because LoRaWAN
uplinks are pure ALOHA, with no carrier sense and no ACK. The duty cycle says what *one* node may
legally send; it says nothing about fifty.

Measured at DR5, AUTHBC frame 218 B (b=6), one transmission per duty-cycle interval, 3 seeds × 1 h,
against the same **V ≥ 1−ε** criterion the 802.11 envelope uses:

| N | delivered (mean) | min | seeds failing V | meets V ≥ 0.95 (mean) |
|---|---|---|---|---|
| 2 | 0.97166 | 0.84536 | 8 / 30 | ✅ |
| 3 | 0.95981 | 0.76792 | 9 / 30 | ✅ *(knife edge)* |
| 5 | 0.91670 | 0.69592 | 17 / 30 | ✗ |
| 8 | 0.87103 | 0.64879 | 26 / 30 | ✗ |
| 10 | 0.82919 | 0.65097 | 30 / 30 | ✗ |
| 20 | 0.69127 | 0.57121 | 30 / 30 | ✗ |
| 50 | 0.37547 | 0.32828 | 30 / 30 | ✗ |

> ⚠️ **Corrected 2026-08-27.** Until today this table was *verbatim* the purged 3-seed run
> (`lora_capacity_3seed_SUPERSEDED.csv`: 1.0000 at N=2/3/5, 0.8656, 0.7731, 0.5795, 0.2532) while the
> sentence beneath it already said N_max = 3. Rebuilt from `results/raw/lora_capacity.csv` (30 seeds,
> jittered — the canonical run). ⚠️ `lora_capacity_30seed.csv` is the **no-jitter control** despite its
> name; do not cite it here.

****N_max = 3, 95 % CI [2, 3]** (F28 corrected the earlier 5, which came from a 3-seed sample against a
bimodal distribution; S3 then showed the criterion itself was applied to a mean)**, and the cliff is
sharp — 8 % loss already at N=5, 13 % at N=8. That is ALOHA without carrier sense: there is no backoff
to absorb contention, so the transition from "fine" to "unusable" spans less than a factor of two in N.

⚠️ **Never quote `N_max = 3` bare.** Its 95 % bootstrap CI is **[2, 3]** — a knife edge — and at the
certified N=3 **nine of thirty seeds fail the very criterion being certified**. Under a *per-realisation*
reading (≥95 % of runs meet V) the answer is **1**, not 3. Both are emitted in
`results/raw/lora_capacity_ci.csv`. **Mohamed's decision (2026-08-06): report both, headline the mean.**

**The two penalties compound, and this is the number the chapter should lead with:**

| | per-node Λ | N_max (V≥0.95) | aggregate |
|---|---|---|---|
| 802.11a, delta/B, b=4 | 20 rec/s | 213 | **4260 rec/s** |
| LoRa EU868 DR5, b=6 | 0.165 rec/s | **3** | **0.49 rec/s** |
| ratio | 121× | 71× | **≈8600×** |

> ⚠️ **Corrected 2026-08-27.** This table inherited `N_max = 5` from the purged 3-seed run and quoted the
> pre-F30 802.11 figure of 103 at the V≥0.95 threshold (103 is the **U<1** value; the V≥0.95 value at
> Λ=20 is 213). The old row read 0.82 rec/s and ≈2500×. Both columns are now taken at the *same*
> threshold, from `capacity_envelope.csv` and `lora_capacity.csv`.

The arm was already known to be ~120× slower *per node*; it is also ~70× smaller *per domain*, and
the product is what separates the two regimes. **LoRa is not a slower version of the 802.11 arm — it
is a different regime**, which is precisely the "generalisation to the low-rate regime" framing.

⚠️ **Frame size is the module's limit, not ours.** The module enforces RP002-1.0.3 **Table 12**
(repeater-compatible, 222 B); `models/lora.py` uses **Table 13** (non-repeater, 242 B) and documents
that choice. At DR5 that caps b at 6 here where our model reports 7. Both readings of the standard
are defensible; we simulate what the module accepts and state the difference rather than reconcile
it silently.

**Scope.** This is *simulation*, not hardware — item D2's "no measurement of any kind" becomes "a
simulated bound", not a measured one. No LoRa radio was metered, and no energy column exists.

### 9b. Per-frame chaining is the adopted LoRa wire format (F5, decided 2026-07-28) ⚠️

Moving the chain hash from per-record to per-frame (audit F5) is worth far more here than on 802.11,
because the regional payload limit binds — so smaller records convert into *more records per frame*:

| DR | chain mode | b | bytes/record | **Λ (rec/s)** |
|---|---|---|---|---|
| 4 | per_record *(802.11 format)* | 2 | 99.0 | 0.0337 |
| 4 | **per_frame** | **7** | **33.0** | **0.1035** — **3.08×** |
| 5 | per_record | 2 | 99.0 | 0.0601 |
| 5 | **per_frame** | **7** | **33.0** | **0.1822** — **3.03×** |
| 6 | per_record | 2 | 99.0 | 0.1201 |
| 6 | **per_frame** | **7** | **33.0** | **0.3643** — **3.03×** |

**≈3.0× the sustainable telemetry rate for the same regulatory budget**, versus a 26 % airtime
saving and *no* extra records on 802.11 (where freshness, not size, is the wall).

> ⚠️ **CORRECTED 2026-10-06 (audit F48, F46). The per-frame rows above are overstated.** They size
> every record at 33 B/record from a 13 B record body, which is the delta record measured with
> records **50 ms apart**; at 0.18 records/s they are **5.5 s apart**, where a difference costs
> 13.6–17.9 B. They also carry no keyframe, so no frame decodes without the one before it (T3′).
> Sized at the spacing the batch itself implies, with every frame self-contained
> (`results/raw/lora_budget.csv`, 242 B payload):
>
> | DR | as above | first format, corrected | lean format (`wire_v2`) |
> |---|---|---|---|
> | 4 | b = 7, 0.1035 rec/s | b = 4, **0.060** | b = 7, **0.1005** |
> | 5 | b = 7, 0.1822 rec/s | b = 5, **0.127** | b = 8, **0.200** |
> | 6 | b = 7, 0.3643 rec/s | b = 5, **0.254** | b = 8, **0.406** |
>
> So per-frame chaining is worth about **2.1×** in the first format at DR5 (0.127 against 0.0601), not
> 3.0×, and the 3× figure is recovered — slightly exceeded — only by the lean format, which also
> shortens the header and the record. The decision below stands: its argument is that the payload
> limit binds, and that is unchanged. The frozen LoRa artifacts keep the published frames (D6).

*Two corrections landed here on 2026-07-29, both raising the benefit.* The measured H_f = 44 B
(docs/01 §2a) tightened every batch, and the batch grid was **sparse** — it listed
`[…5, 6, 8, 10…]`, omitting 7, so the DR5 per-frame optimum was reported as b=6 when the payload
limit allows b=7. That is the **same grid-quantization defect as audit F3**, and it *understated*
F5's benefit as 2.75×. The grid is now contiguous 1..20 and the true figure is **3.03×**.

**Decision (Mohamed, 2026-07-28): adopt per-frame chaining on the LoRa arm only.** The two arms now
carry the same ledger in two framings, and that asymmetry is the point rather than an inconsistency:

* **LoRa adopts it** because the regional payload limit binds (T2a), so the 32 B saved per record
  becomes *more records per frame*, which the duty cycle converts directly into sustainable rate.
* **802.11 keeps per-record chaining** because freshness binds there (T2a: dC/ds = 1 exactly), so
  the same change buys ~6 % total energy and **no extra records** — too little to pay for losing
  independently-transmitted per-record tamper-evidence.

**This is a wire-format decision, not a ledger change.** `prev_hash_{i+1} = H(record_i)`, so a
receiver holding the frame's first link and the ordered records derives every omitted hash; the
stored ledger is byte-identical either way and `Chain.verify()` is untouched. What changes on the
LoRa wire is that *within* a frame, tamper-evidence rests on the frame signature rather than on
independent hashes — equivalent in strength, since a frame is atomic and signed over its ordered
records, but no longer two independent mechanisms. The first link is **not** redundant and is always
sent: without it, frames could be reordered or dropped undetected.

*Since D6 froze the wire format, this is a recorded deviation, scoped to the LoRa arm. It does not
touch E1–E5 or the 75.00 % headline.* Config: `experiments/lora/config.yaml:adopted_chain_mode`.
Pinned by `tests/unit/models/test_lora_chain_adoption.py`, which also fails if the 802.11 configs
ever acquire a chain-mode key.

### 9a. The LoRa arm as a joint optimization (T5 on the LoRa side)
The LoRa arm is solved the same way as 802.11 — exhaustive enumeration, hard constraints, **full
Pareto set, no hand-picked configuration** (`models/lora_codesign.py`, `make exp-lora-codesign`).
Two structural differences, both forced by the medium:

**(i) The data rate is a fifth design variable.** Spreading factor trades airtime against link
budget, and airtime is exactly what the regulator rations, so DR cannot be fixed in advance without
begging the question. Range enters as a **ratio** between data rates derived from the SX1276
receiver-sensitivity table (Rev. 7, RFS_L125_HF/RFS_L250_HF, Band 1): TX power, antennas and fading
are identical across DRs and cancel, so no link budget is assumed.

    DR6 −120 dBm (1.00×) · DR5 −123 (1.41×) · DR4 −126 (2.00×) · DR3 −129 (2.82×)
    DR2 −132 (3.98×) · DR1 −133 (4.47×) · DR0 −136 dBm (6.31×)

*Without this objective the optimization degenerates:* DR6 has the shortest airtime, so it dominates
on both Λ and D and the entire DR axis collapses to a single point. A test pins that it does not.

**(ii) Λ and freshness are objectives, not inputs.** The duty cycle derives both — Λ = b·duty/T and
D = T/duty — so there is no D_max to respect and no Λ to be given. A larger batch raises Λ (the
preamble and signature amortise) but lengthens T and therefore *worsens* freshness. **That tension
is the LoRa co-design problem and has no 802.11 counterpart.**

Objectives: min bytes/record · **max Λ** · min freshness · max V · **max range**.
Constraints: frame ≤ N(DR) · V ≥ 1−ε · t_verify(b)·Λ ≤ 1.

**Result (`results/raw/lora_codesign.csv`): most design points do not physically exist** — they
exceed the regional payload limit — leaving **258 feasible and 108 on the Pareto front, spanning
DR4/DR5/DR6** (measured H_f = 44 B, contiguous batch grid 1..20). Representative front (delta, placement B, chain per-frame):

| DR | range | b | B/record | Λ (rec/s) | freshness |
|---|---|---|---|---|---|
| 4 | **2.00×** | 7 | 33.0 | 0.1035 | 67.6 s |
| 5 | 1.41× | 7 | 33.0 | 0.1822 | 38.4 s |
| 6 | 1.00× | 7 | 33.0 | **0.3643** | **19.2 s** |
| 6 | 1.00× | 1 | 153.0 | 0.0751 | 13.3 s |

Reading: **doubling range costs ~3.5× the record rate**; within a data rate, batching to b=8 buys
5× the record rate and 5× fewer bytes but 1.5× worse freshness. Every row is a defensible operating
point — the frontier *is* the result.

⚠️ **No energy column.** The only measured radio power in this project (`p_radio_w = 0.218 W`) is a
Wi-Fi figure from the RPi4 rig; reusing it for a LoRa transceiver would be fabrication. Airtime per
record is reported instead — it is what the regulator rations, and it is computed, not assumed.
A LoRa energy column needs a LoRa radio measurement.

## 7a. The operating point is an OPTIMIZATION RESULT, not a chosen constant (B3, 2026-07-29) ⚠️
*Artifact: `results/raw/operating_region.csv` (`make exp-operating-region`). 70 points.*

Λ and D_max are **decision variables of the same optimization the rest of this thesis solves**, not
settings to be picked and then defended. Treating them as constants was the actual defect in item
B3; the fix is to enumerate the region, state every trade-off, and then *declare* a reference point
with its costs attached.

**The governing relation** is b ≤ ⌊Λ·D_max⌋ (T2a), so **the byte results depend only on the
product**. Everything distinguishing equal-product points is channel load: a faster stream at a
tighter deadline buys *identical bytes* and *costs capacity*. That is the whole of B3.

**The constraint that makes it interesting.** 3GPP TS 22.125 V17.6.0 §5.2.2 specifies the direct
UAV-to-UAV local broadcast service — precisely this system: **R-5.2.2-010 ≥ 10 messages/s** and
**R-5.2.2-011 ≤ 100 ms end-to-end**. Applying both to the region:

| | points | best auth cut achievable | at |
|---|---|---|---|
| whole region | 70 | **98.0 %** | Λ=50, D=1000 ms, b=49 |
| TS 22.125 compliant | 18 | **75.0 %** | Λ=50, D=100 ms, b=4 |
| **compliant AND feasible at N=50** | **18** | **75.0 %** | same — **U = 1.39 is well inside the measured V≥0.95 boundary of U ≈ 2.435** |

⚠️ **Corrected 2026-07-29.** An earlier version of this table applied a **U < 1** feasibility test and
concluded that only 4 points were runnable and the compliant ceiling was 50 %. That test was wrong:
U is measured against *saturation* throughput, and NS-3 shows 98.8 % delivery still at U = 1.00,
with the V = 0.95 crossing at **U ≈ 2.435** (`results/raw/ns3_delay_ci.csv`, and the withdrawal notice
above). **The 75 % cut is achievable at the 3GPP deadline.**

**So the honest result of B3 is that compliance costs swarm size, not bytes.** The
standards-compliant point (Λ = 50 Hz — PX4 `MAVLINK_MODE_ONBOARD` — at D = 100 ms) has Λ·D = 5,
therefore b = 4, therefore **exactly the same 75.0 % / 58.68 %** as the reference point. What
differs is channel load, and measured against the V ≥ 0.95 boundary:

| operating point | b | total cut | U at N=50 | largest neighbourhood |
|---|---|---|---|---|
| Λ=20, D=250 ms *(reference)* | 4 | 58.68 % | 0.557 | **N ≤ 213** |
| Λ=50, D=100 ms *(3GPP-compliant)* | 4 | **58.68 %** | 1.394 | **N ≤ 100** |

**Meeting the standard's deadline halves the supportable swarm and changes nothing else.**

### Declared reference operating point: Λ = 20 rec/s, D_max = 250 ms

**Declared, with its costs stated in full — not defended as optimal:**

| what it buys | what it costs |
|---|---|
| b = 4 → **75.0 %** auth-byte cut, **58.68 %** total-byte cut | **Violates TS 22.125 R-5.2.2-011** (250 ms vs ≤100 ms). This is a **declared deviation.** |
| U = 0.557 at N=50 — comfortable headroom | The 100 ms-compliant point with the *same* bytes (Λ=50) sits at U=1.39. ⚠️ *Corrected:* that is **not** infeasible — the measured V≥0.95 boundary is U≈2.435, so it runs. What it costs is swarm size: **N≤100 instead of N≤213** |
| N_max = **103**, vs 32 for the Pillar-1 baseline (3.2×) | Under full compliance the best available cut is **50 %**, not 75 % — a third of the headline is bought by the deviation |
| Λ=20 sits between the standard's 10 msg/s floor and PX4 `ONBOARD`'s 50 Hz | A **ledger** freshness argument, not a control-loop one: TS 22.125 §5.2.2 is *collision avoidance*; a tamper-evident provenance log has a genuinely different deadline. This is a **scope argument and must be presented as one.** |

**Why not the compliant corner (Λ=21, D=100 ms)?** It is reported, and it is *not* dismissed — but
under the adopted worst-case reading of D(b) it is a **knife-edge**: at Λ = 20.0 the b=2 frame takes
**100.37 ms**, 0.37 ms over, so b collapses to 1 and the cut goes to **zero**; at Λ = 20.2 it is
99.38 ms and b=2 holds. A 1 % change in telemetry rate flips the result between 50 % and nothing.

⚠️ **Corrected 2026-08-28 — this fragility is a property of the CONVENTION, not of the design
space.** The 100.37 ms is the *batch-window* figure `b/Λ + T_air`. The **oldest record in that same
frame is aged 50.37 ms** (`(b−1)/Λ + T_air`), less than half the bound, and b=2 is not marginal at
all under the reading the constraint actually asks for (see §7's derivation above). The corner is
knife-edged only if one insists on the worst case, and the passage previously presented it as a fact
about how "tightly this regime is squeezed". Pinned by
`tests/test_math_audit.py::test_the_docs02_7a_knife_edge_is_a_worst_case_figure_not_a_design_fact`.

**Both are in the paper.** Reporting the compliant point costs nothing and forecloses the obvious
objection: the mechanism does not depend on the relaxed deadline — only b does, and b depends only
on Λ·D_max.

*(The impossibility this exposes is stated as **T7** below, beside T6.)*

### Loss probability p — mechanism, not a borrowed number (item B4)
p ∈ {0.02, 0.05, 0.10} is a **declared sensitivity range**, and the reason it is not tied to a
single measured PER is structural: **802.11 broadcast frames carry no ACK and are never
retransmitted** (docs/02 §6a — the same fact that makes T_air = PPDU + DIFS with no SIFS/ACK). A
broadcast receiver therefore sees the *raw* channel error rate, with none of the ARQ that hides loss
on a unicast link. For contrast, TS 22.125 Table 7.2-1 sets 99.9 % reliability (p = 10⁻³) for
managed C2 links *with* retransmission — so our grid is deliberately one to two orders of magnitude
more pessimistic, which is conservative for every claim that depends on it.

**T6 does not depend on the particular value.** Its no-fragmentation step needs only
**p > 1 − √(1 − ε)**, 2.53 % at ε = 0.05: then n_max ≤ 1. At ε = 0.05 it therefore holds at p = 0.05
and p = 0.10 but not at p = 0.02, where a unit may span two frames.

## 7. Energy and latency models
Energy/record: **E = P_c·(t_enc + t_sg/b + t_ver_amort(b)) + P_r·T_air(frame)/b**, where
t_ver_amort = t_vf (A/B receiver-side per record… receiver verifies once per frame in B:
t_vf/b) — implement exactly per placement; document each term. Latency/freshness of the
oldest record in a batch: D(b) = b/Λ_i + T_air + queueing (M/M/1 approx at load ρ =
Λ·T_air(b)/b) — report, and **enforce D ≤ D_max=250 ms in the optimizer**.

#### ⚠️ Which quantity `b/Λ` is — derived 2026-08-28, because it was never derived

`b/Λ` and `(b−1)/Λ` are **different quantities**, and the sentence above names one and computes
the other. With periodic arrivals at rate Λ, a batch window opening at t=0 and closing when the
b-th record lands:

| quantity | value | verified |
|---|---|---|
| **batch-window duration** (open → transmit) | **b/Λ** — b inter-arrival gaps | simulation, exact |
| **age of the OLDEST record** at transmit | **(b−1)/Λ** — it waits out the remaining b−1 gaps | simulation, exact |

Under Poisson arrivals the same split holds in expectation: the window is Erlang(b, Λ) with mean
b/Λ, the oldest record's age is Erlang(b−1, Λ) with mean (b−1)/Λ. Both confirmed by discrete-event
simulation over 200 000 frames, deterministic and Poisson
(`tests/test_math_audit.py::TestFreshnessConvention`).

**The constraint wants the record age.** TS 22.125 R-5.2.2-011 bounds *end-to-end message
latency*, which for a record runs from its sample instant to reception — i.e. (b−1)/Λ + T_air + W_q.

**`b/Λ` is nevertheless retained, as the worst case, and it is exactly that.** A record timestamped
at its sample instant may describe vehicle state up to 1/Λ older, and

        (b−1)/Λ  +  1/Λ  =  b/Λ

so `b/Λ` bounds end-to-end latency *including sampling quantisation*. This is a deliberate
conservative choice. **What it costs, stated because this is an optimization problem:**

| reading | Λ=50, D=100 ms | Λ=20, D=250 ms | B/record | total cut |
|---|---|---|---|---|
| **worst case `b/Λ` (adopted, published)** | b = **4** | b = **4** | **72.0** | **58.68 %** |
| tight `(b−1)/Λ` | b = 5 | b = 5 | 66.6 | 61.78 % |

The adopted reading **under-reports our own saving by ~3 points**. It is kept because a latency
bound should be an upper bound, and because every frozen artifact rests on it. ⚠️ It must not be
described as "the fill time" without saying which fill.

**Enforcement is real (audit F10, 2026-07-28).** "Soft constraint" had been read as
"annotated, not filtered", and was then not annotated either: the optimizer computed
`meets_latency` and discarded it, so the byte-optimal b=31 was reported as the optimum while
sitting at **1552 ms — 6.2× over the bound**. Freshness is now BOTH a hard constraint (a stale
configuration is inadmissible, exactly like one that misses V) and a **fourth Pareto objective**
alongside bytes, energy and verifiability — batching buys bytes with staleness, so an optimizer
blind to freshness is not solving the co-design problem.

Since fill time dominates D(b), the freshness-feasible batch obeys **b ≲ Λ·D_max**, independent of
encoding and scheme (Λ=20, D_max=250 ms ⇒ b ≤ 5; airtime makes b=4 bind).

*Caveat, CORRECTED 2026-08-28:* this paragraph used to read "the M/M/1 queueing term above is
**not implemented** … which makes D(b) a **lower bound** on the true delay". That was true when
written and has been false since: `energy.queueing_delay_s` implements it and `freshness_delay_s`
calls it. ⚠️ **The documentation asserted the opposite of the code.**

Two things about the term, now that it exists. It is numerically irrelevant — ρ ≈ 2·10⁻⁴ at the
adopted point, so W_q is well under a microsecond against a 100 ms budget. And **M/M/1 is a
conservative stand-in for the wrong queue**: arrivals here are periodic and service is a fixed
airtime for a fixed frame size, i.e. **D/D/1, whose waiting time is exactly zero for ρ < 1**. M/M/1
therefore over-states W_q, which is the safe direction for a latency bound.

## 8. Statistical methodology (binding for ALL experiments)
≥30 seeded repetitions per config (seeds 1..30 logged in CSV); report **median and
bootstrap 95% CI** (10k resamples); microbenchmarks: ≥10k iterations after 1k warmup,
GC disabled, single pinned core if possible, discard runs after suspend (clock skew);
comparisons state effect size, never bare means; raw CSVs are immutable once frozen (⚠️ D6).
Any model-vs-measurement deviation >10% must be investigated and either explained in
writing or the model corrected — silent tolerance widening is forbidden.

## 11. The signed encoding is injective (W6(b), 2026-11-05)

**Why.** The proofs (A6) treat a frame's signed bytes as a free term, which Tamarin takes to be
injective, and the paper said "we assume canonical encoding to be injective: two different sets of
records never encode to the same bytes". This section proves it for the encoding the code uses.

**The encoding.** A record is r = (src, seq, ts, ph, pl), with src < 2¹⁶, seq and ts < 2³²,
ph 32 bytes, and pl a map from text to integers that are not booleans (`ledger/record.py`, which
enforces every one of these). m(r) is the CBOR map {"src", "seq", "ts", "ph", "pl"} of
`Record.to_map`. The signed bytes (`placement/wire.covered_bytes`) are:

* inline placements: σ_A(r) = E(m(r)) for each record;
* batched placements: σ_B(r₁ … r_n) = E([m(r₁), …, m(r_n)]) for a frame;

where E is deterministic CBOR (`canonical_bytes`, RFC 8949 §4.2: shortest forms, definite
lengths, map keys in a fixed order).

**Lemma.** σ_A is injective on records; σ_B is injective on finite sequences of records; and no
output of σ_A equals an output of σ_B.

**Proof.**
1. *m is injective.* `Record.from_map` is a left inverse: from_map(m(r)) = r for every record,
   because m keeps every field, under a key of its own, with its type. A left inverse makes a map
   injective.
2. *E is injective on the data items m produces.* RFC 8949 decoding D is a function from
   well-formed bytes to data items, and D(E(x)) = x for every data item x. CBOR's major types
   distinguish unsigned and negative integers, byte strings, text strings, arrays and maps, so no
   two items of different kinds share an encoding. Integers beyond 64 bits are carried as tagged
   bignums (tags 2 and 3), which D maps back to the same integer. Booleans, which Python equates
   with 0 and 1 but CBOR encodes as simple values, are refused by the record (step 1's domain).
3. *σ_A = E ∘ m* is a composition of injective maps, hence injective.
4. *σ_B.* The array of the maps is an injective function of the sequence: a definite-length array
   records n, and its elements are the maps in order, each injective by step 1. E is injective by
   step 2.
5. *Disjoint images.* The first byte of E(x) carries x's major type: 5 for a map, 4 for an array.
   σ_A's outputs begin with 5 and σ_B's with 4. ∎

**What it rests on.**
* RFC 8949's decoding being a function, which is the standard's own guarantee.
* cbor2 implementing it: checked, not proven. `tests/unit/ledger/test_canonical_injective.py`
  runs the left inverse, distinctness, determinism, the key order and the disjointness over the
  whole record domain, not only the telemetry schema, on generated inputs including large
  integers and arbitrary text keys. No counterexample was found.
* The key order is not needed for injectivity, only for determinism. For text keys alone, RFC 8949
  §4.2.1's bytewise order and RFC 7049's length-first order coincide, so either reading of
  "canonical" gives the same bytes.

**What it does not cover.** Different signers: the signature binds the key, and `src` is inside
every record. The on-air format v2 (`wire_v2`): a receiver rebuilds the records from it and checks
the signature over σ, so the wire format needs to be decodable, not injective, and its round trips
are tested in `tests/unit/placement/test_wire_v2.py`.

## 12. How long the time window holds without GNSS (W6(a), 2026-11-05)

**Why.** The paper says "a delayed frame is refused only while GNSS time is available". A5
measured more than that, at one clock quality only: 20 ppm, an assumption of A5 with no source
(`freshness_rule.TimeWindow.drift_ppm`).

**The rule is exact in one variable.** In an outage of length t, two free-running clocks with
frequency offsets of up to ±y part by at most s = 2·y·t (worst case, opposite directions). A5's
simulation enters the outage only through s (`analysis/replay_window.py`: `clock_apart_ms`), so its
results are a function of s alone. A window fails when s exceeds a threshold s* fixed by the
window, and the holdover is **t* = s*/(2y): exactly inversely proportional to the offset.**

**s\* from A5** (`results/raw/replay_window.csv`, σ = 10 ms, 72 000 honest frames per cell):

| window | last s with false rejection below 10⁻⁴ (A5's criterion) | first s above it |
|---|---|---|
| fixed 150 ms | 72 ms (0 of 72 000) | 108 ms (0.31 %) |
| fixed 250 ms | 180 ms (1 of 72 000) | 216 ms (1.6 %) |

**Holdover by oscillator.** The offsets are the "frequency offset after warm-up" of Table 17.5 of
M. A. Lombardi (NIST), *Fundamentals of Time and Frequency*, ch. 17, CRC Press, 2002: 1×10⁻⁶ for a
temperature-compensated quartz oscillator (TCXO), 1×10⁻⁸ to 1×10⁻¹⁰ for an oven-controlled one
(OCXO). The table gives no figure for an uncompensated crystal; 20 ppm is A5's assumption.

| clock | offset y | fixed 150 ms | fixed 250 ms |
|---|---|---|---|
| A5's assumption | 20×10⁻⁶ | 30–45 min | 75–90 min |
| TCXO (Lombardi) | 1×10⁻⁶ | **10–15 h** | **25–30 h** |
| OCXO, worst of its range (Lombardi) | 1×10⁻⁸ | 1 000–1 500 h | 2 500–3 000 h |

Each range runs from the last outage below A5's criterion to the first above it, on A5's
15-minute grid scaled by 20 ppm/y. Over these spans aging adds little: per year, 5×10⁻⁷ for a
TCXO and 5×10⁻⁹ for an OCXO (same table), so ≤ 1×10⁻⁹ over 15 h.

**The design rule** (`TimeWindow.longest_outage_s`) is more conservative than the simulation,
because it keeps the whole no-outage budget of the formula window. A window widened by the known
outage (`TimeWindow.widened`) never refuses an honest frame (A5); its cost is a bound on an
adversary's delay that grows by 2y per second of outage: 144 ms per hour at 20 ppm, 7.2 ms per
hour with a TCXO.

**What it does not cover.** Which oscillator a given flight controller has, and how its offset
moves with temperature in flight. That is a property of the platform, to be read from its
datasheet. Offsets beyond the table's (cold start, before warm-up) are not covered.

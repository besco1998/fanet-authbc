# Decision ledger — rationale · shortage · how to solve

Living record of every design/methodology decision, its justification, the limitation it carries,
and the mitigation. Companion to docs/00 §6 (the formal D0–D7 register) and
docs/audits/AUDIT_HISTORY.md. Updated 2026-07-10.

## Why the frozen data barely moved when we "fixed BLS" — read this first
Two facts that look contradictory but aren't:

1. **The BLS fix (F1) DID change results — but only E4.** `crossover.py` (the file that hard-coded
   BLS=48 B) is imported by **exactly two** files: `experiments/e4/run_e4.py` and its unit test.
   Nothing else. So re-running with 48→96 B changed E4 substantially and nothing else:

   | E4 quantity | before (48 B) | after (96 B) |
   |---|---|---|
   | BLS own-traffic bytes/rec (cbor, b=2) | 112.9 B | **136.9 B** |
   | own-traffic κ* (any b) | 43.2 | **∞** (BLS carries more bytes than Ed25519) |
   | ΔRADIO (ρ=0, b=8) | +2.67 µs | **−5.33 µs** |
   | conclusion (winner) | ed25519 | ed25519 (**unchanged**, now stronger) |

2. **E1/E2/E3/E5 did not change because they never used the buggy value.** E5 already used
   `g_a["bls"] = 96.0` (experiments.py:179) — the BLS=96 B decision *was* applied to T5, it was
   only T4 that got missed. E1/E2/E3 have no BLS crossover at all. So there was nothing in them to
   change.

3. **"and others" (F2, energy) was documented, not numerically changed.** I added a code NOTE that
   the energy radio term uses the unicast fixed airtime (~1 % over-count) and deferred the numeric
   fix to the P7 energy re-run — deliberately *not* re-freezing E5 for a 1 % nominal-energy tweak.
   So E5 energy is unchanged **by choice**, not because the issue is imaginary.

4. **The "byte-identical regeneration" was a *determinism re-check done after* the E4 fix was already
   committed.** It compared freshly-regenerated files against the already-fixed committed state and
   found them identical — proving the pipeline is deterministic and the fix didn't leak. It is
   **not** evidence the fix did nothing (see the table above).

## Why we freeze measurement data at all
The pipeline splits into two layers on purpose (Law 7):

- **MEASURED / frozen:** `p1_crypto.csv` (timings), `ns3_matrix.csv` (simulation). These are
  **non-deterministic** — re-running gives slightly different numbers (CPU scheduler, thermal,
  RNG-in-simulator). We measure them **once, carefully, under controlled conditions**, commit them
  with an env + config-hash header, and never silently re-roll them. Otherwise every `make` would
  quietly move the numbers and nothing would be reproducible.
- **DERIVED / regenerable:** E1–E5 CSVs (formulas over frozen sizes/timings) and every figure.
  These are **byte-stable** — `make figures` reproduces them exactly from the frozen raw, so a
  reviewer regenerates the whole paper from immutable inputs.

This is the standard "raw data immutable, analysis reproducible" scientific pipeline. D6 extends it
to the **wire format** (the on-air bytes are a contract for interop/verifiability — changing them
silently would invalidate the claims).

**The shortage of freezing:** frozen data can go **stale** when an upstream decision changes but the
frozen artifact isn't re-run. That is **exactly what produced F1** — the BLS=96 B decision landed,
E5 was updated, but the frozen E4 kept the old 48 B. Freezing buys reproducibility at the price of
silent-staleness risk.

**How we solve it (now enforced, not just documented):**
1. **Automated reproduction gate** — `tests/integration/test_frozen_reproducibility.py` (run via
   `make verify-frozen`, in CI on every push and in `make all`). It re-derives **every deterministic
   frozen artifact** (E1–E5, framesizes, p1_sizes, e4_crossover, e4_bytes, ns3_contention) from the
   CURRENT code + configs + frozen measured inputs and asserts the data rows byte-match the committed
   CSV. **Any drift ⇒ red CI failure** that forces a deliberate re-freeze — silent staleness (F1) can
   no longer be committed. Verified to catch the exact F1 regression (BLS 96→48 B ⇒ the gate fails).
   The gate is `-m frozen`, deselected from the fast local `make test`, so it doesn't slow the TDD
   loop. The genuinely MEASURED fixtures (`p1_crypto`, `ns3_matrix`) are never re-measured, only
   checked for presence/shape.
2. Every decision change ⇒ use the **decision→artifact blast-radius map** below to re-run + re-freeze
   all downstream artifacts; the gate then confirms nothing was missed.
3. Periodic **whole-repo audits** (like the pre-P7b pass) as a backstop.

## Formal decisions (docs/00 §6)
| id | decision | why | shortage / limitation | how to solve / status |
|----|----------|-----|-----------------------|-----------------------|
| **D0** | gh auth + git identity (manual) | only human step; rest is agent-run | none | settled |
| **D1** | 802.11 arm first, LoRa deferred (doc 30) | focus one PHY | results are 802.11-specific; LoRa's low rate/long range → very different airtime & energy; conclusions may not transfer | build the LoRa arm later; scope every claim to 802.11 in the paper |
| **D2** | Ed25519 self-batch default; BLS only for cross-signer aggregation | audit-corrected architecture | BLS's one strength (aggregation) is **not** exercised by the headline (self-batch); E4 confirms BLS loses on 802.11 for own traffic | keep the BLS story in the relay/cross-signer regime (placement C); don't claim BLS for self-batch |
| **D3** ⚠️ | Ed25519 **batch-verify** needs a native binding; default = sequential verify | avoid a Rust dependency now | sequential verify is slower → the verify-throughput ceiling (Λ) is **pessimistic** for Ed25519; a native batch-verify would raise it | approve a Rust/native step **iff** throughput becomes binding; today claims are scoped to sequential verify |
| **D4** | ~~NS-3 3.41~~ → **NS-3 3.48** (amended 2026-07-29) | the LoRaWAN module pins 3.48; see the amendment row below for the migration gate | version-pinned numbers | documented pin; approved. ⚠️ Every NS-3 artifact was re-measured, both trees kept, `AUTHBC_NS3` selects one |
| **D5** ✅ settled | energy meter: **2× INA219** (was UM25C), **Arduino as meter-host** | Mohamed owns them; I²C-scriptable beats eyeballing a USB meter; two sensors instrument **both** link nodes on one timebase; the Arduino has no OS ⇒ deterministic sampling and **zero CPU contamination** of the benchmarked Pi | shunt **burden voltage** can under-volt an RPi4; measures **whole-board** (not per-component) power; two sensors need distinct I²C addresses; Arduino/Pi timebases must be aligned | 5.15–5.2 V supply; calibrate each sensor vs a known load (>2 % ⇒ stop); bridge `A0` on sensor #2 (0x40/0x41); **GPIO17 sync line Pi→Arduino** tags the measurement window; star-ground everything. Rig + sketch: `hw/RIG.md`, `hw/arduino/ina219_logger/`. |
| **D6** ⚠️ | any change to frozen configs after data collection needs approval | reproducibility contract | can hide staleness (→ F1) | the re-run+re-freeze+re-validate discipline above; config-hash detects drift |
| **D8** ✅ settled 2026-07-28 | **the thesis platform is ARM (RPi4), not x86** | it is the actual deployment target; x86 was only ever a development baseline | every headline that depends on *timing* must be recomputed from the ARM measurements: E5's byte-tied scheme pick becomes **Ed25519** (ARM: 259.5 µs vs ECDSA 326.9; energy 186.8 vs 203.5 µJ), and E4's κ band must use measured ARM powers. The **auth-byte headline is unchanged by D8** — it is byte-based and both schemes are 64 B. *(It read 96.4 % at the time; F3 later moved it to 96.77 % and F10 to the current **75.00 %** — D8 itself moved nothing.)* x86 is retained as a secondary comparison platform (it is what makes the F6 portability finding visible). | re-run E4/E5 with ARM timings + measured powers, then re-freeze |
| **D7** | 2-lane execution | ~8 wks → ~5 | merge/sync overhead; shared files must be frozen | worktree-per-lane discipline; SYNC-only merges (done) |

## Ad-hoc technical decisions (made during execution)
| decision | why | shortage / limitation | how to solve |
|----------|-----|-----------------------|--------------|
| **BLS size = 96 B** (accept blspy AugSchemeMPL G2 sigs; not 48 B min-sig) | blspy default is 96 B; the measured timings are 96 B-mode; a 48 B size with 96 B timings is incoherent | BLS is byte-heavier than Ed25519 (96>64) → loses the byte game except in multi-signer aggregation; the T4 update was initially **missed** (F1) | applied 96 B everywhere (F1 fixed). **Alternative not taken:** switch blspy to PopScheme/min-sig (48 B G1 sigs) — but then **pubkeys grow to 96 B** and timings change; a real fork only worth it if 48 B sigs are specifically wanted |
| **CBOR = canonical schema arrays** (not string- or int-keyed maps) | smallest: 66–69 B vs 111 B string-key | array form needs a **fixed, versioned schema** (not self-describing); brittle to schema evolution | add a schema-version field; document the schema in the paper |
| **Delta K=16 keyframe interval** | balances keyframe overhead vs resync latency | a lost frame desyncs a src for up to K−1 records | tune K to the loss rate; keyframe-on-demand after a gap. ⚠️ **Superseded 2026-10-06 (R3, F46):** the shortage in this row was the defect — with b = 4, K = 16 leaves three frames in four undecodable alone and the design verifies 0.881 at p = 0.05. The interval is now a design variable r, and r = 1 (a keyframe in every frame) is adopted. `encodings/delta_enc.py` keeps K = 16 because the first format is frozen (D6) |
| **e-axis analytical size model for NS-3** (frame *sizes* from measured encoders, not encode-in-NS-3) | NS-3 needs frame-size parameters; sizes are measured-grounded | NS-3 carries opaque bytes of the right *size*, not the real encoded *content* → can't catch content-dependent PHY effects | acceptable for airtime/contention; note the abstraction |
| ~~**Nominal power (P_cpu 3.0 W, P_radio 0.7 W)** pending P7~~ — **SUPERSEDED 2026-07-28 by the P7b measurement: `p_cpu_w`=0.634 W, `p_radio_w`=0.218 W (κ=0.34). E4/E5 re-frozen on measured values.** | keeps E5 deterministic; the auth-byte headline is power-free | energy numbers are **estimates, not measured** | P7 INA219 measurement replaces them; F2 (unicast T_FX) reconciled in the same re-run |
| **Broadcast model = Ma & Chen (2007/2008), NOT a reduction of unicast Bianchi** (F9, 2026-07-28) — *supersedes three superseded explanations: the "18× capture" over-claim, "the capture effect", and our own "we discovered the head start"* | the mechanism (backoff counter **Consecutive Freeze Process**) is published: Ma & Chen, IEEE Comm. Lett. 11(8):686–688, 2007 and IEEE TVT 57(6):3757–3768, 2008. Their closed form reproduces our NS-3 measurement (p_s, idle-slots and throughput, all independently traced) to **≤0.75 %** on ns-3.41 and **≤2.49 %** on ns-3.48 at every N. Capture measured at **0 %** | our in-house reduction τ=2/(W+1) was wrong by **16× at N=50**; their abstract warns unicast models "cannot simply be reduced" to broadcast — we did exactly that. **No novelty is claimed for the mechanism** | `models/broadcast_dcf.py` implements their equations, cited; the reduction survives only as a labelled failure curve; `sim/dcf_ladder.py` kept as an independent cross-check; docs/02 §6a is now normative |
| **NS-3 sinks stop with the sources** (F8, 2026-07-28) | the 500-packet MAC queues drain at full rate after the sources stop; a longer-lived sink credited 0.5 s of extra delivery against a 10 s denominator | every previously frozen NS-3 goodput was **~4.8 % high**, uniformly | fixed in both scenarios and `ns3_matrix.csv` deliberately re-measured; unicast agreement tightens from +1.8…+5.3 % to +0.08…−3.31 % |
| **32 B prev_hash carried per record** | each frame round-trips standalone (frame-level verifiability) | inflates on-air size (~½ of delta's 45 B); redundant if the chain is recomputed | state as an explicit modelling assumption; a P2 chain could drop it from the wire |
| **Per-experiment record sizes** (single-seed for E2/E3/framesizes; 30-seed for E1/E5) | each experiment self-consistent | cross-experiment absolute sizes differ ~4 % (random-walk magnitude sampling — F4) | standardize the paper's headline size table on the 30-seed E1 mean±CI at P8 |
| **E5 scheme = ECDSA** (byte-tied with Ed25519; x86 energy tiebreak) | ECDSA faster on x86 (OpenSSL asm) | x86-specific; likely **flips to Ed25519 on ARM** (F6) | re-measure on RPi4 at P7b; the % auth-cut is identical either way |
| **E5 batch grid** (…24,28,32,36,40) | coarse sweep | optimum reported as b=28 is **grid-quantized**; true MTU b_max=31 (F3) | densify the grid near the MTU knee, or compute b_max analytically (E2 already gets 31) |

| **NS-3 runs are 10 s, not the docs' 30 s** (recorded 2026-07-28, decision C) | 10 s already gives ~5000 busy periods per run × 10 seeds; CIs are tight and the runtime budget was never at risk | an undocumented deviation from docs/04 §3 and the P6 prompt, now recorded rather than silently carried | keep 10 s; docs/04 §3 to be amended at P8 |
| **PacketSocket + PacketSink, not FlowMonitor** (recorded 2026-07-28, decision C) | FlowMonitor measures IP flows; we need MAC-level goodput with no ARP/IP artifacts, and the accounting is provably exact (goodput == trace successes × 8L / simTime to 0.00 % on every seed, audit A12) | deviates from docs/04 §3 and docs/06 §2, which also name a `parse_flowmon.py` that does not exist (the real script is `ns3/parse_ns3.py`) | keep; docs/04 §3 and docs/06 §2 to be amended at P8 |
| **Airtime is OFDM-symbol quantised** (⚠️ **D9**, settled 2026-07-28 by Mohamed) | the continuous 8N/R form was **0.41 %** short on a 1400 B frame and **12.1 %** short on an ACK against NS-3 3.41, and used 34 B MAC overhead instead of the real 36 B (audit A1) | airtime is a **step** function of L, so `T_fx` and the affine `T_air(L)` are gone; E4's ΔRADIO stays continuous (±5 % on a byte difference, immaterial against a ~90× verdict margin) | applied everywhere (NS-3 path, `models.energy`, `channel.airtime`); deliberate re-freeze: **E5 energy +0.096 %** (52.1487→52.1985 µJ), **E3 goodput −2.1 %**; **auth-byte headline unchanged by D9** (it read 96.77 % then; F10 later moved it to **75.00 %**) |

| **Freshness is ENFORCED and is a Pareto objective** (**F10**, settled 2026-07-28 by Mohamed) | docs/02 §7 says "enforce D ≤ D_max=250 ms **in the optimizer**"; batching buys bytes with staleness, so a co-design optimizer blind to freshness is not solving the stated problem | the previous reading ("soft = annotated, not filtered") let the byte-optimal b=31 be reported as the optimum at **1552 ms — 6.2× over** the bound, with the violation computed and discarded. **Headline changes 96.77 % → 75.00 %** (b=31 → b=4, 200 ms, 111.9 µJ) — still a comfortable PASS | freshness is now a **hard constraint** (521→160 feasible) **and a 4th Pareto objective** (82→18 frontier points). Closed form: **b ≲ Λ·D_max**, independent of encoding/scheme. E5 re-frozen; paper/narrative/summary updated. M/M/1 queueing term still unimplemented ⇒ D(b) is a conservative lower bound |
| **Record sizes: one 30-seed sampling protocol** (**F4**, settled 2026-07-28 by Mohamed) | docs/02 §8 mandates ≥30 seeded reps with a bootstrap CI; single-seed sampling met neither | E1 (30 seeds) and everything else (1 seed × 10 000) disagreed by **4.1 %** (cbor 66.25 vs 68.94) because the telemetry generator random-walks, so one long stream drifts to larger magnitudes | `framesizes.size_samples` / `measured_sizes` are now the single implementation (30×1000, fresh stateful encoder per seed) and E1 uses them too; `size_seed`/`size_n` removed from the E2/E3 configs; E1/E2/E3/E5/framesizes re-frozen. **Headline unchanged at 75.00 %**; T2a boundary unchanged |
| **docs/04 §1 cross-platform anchor is PER-CYCLE** (settled 2026-07-28 by Mohamed) | the old "RPi4 is 5–15× slower than x86" is arithmetically unreachable — the clock ratio alone (4.7/1.8 GHz) is a **2.61× floor**, so equally-optimised code *must* land below the band | three measured ops fell below it and the rule said "stop, the harness is broken" when the harness was fine | anchor **withdrawn, not widened** (Law 3) and restated as **"expect 1–4× the CYCLES on ARM; wall-clock = cycles × clock ratio"**. All measurements inside: Ed25519 1.05–1.16×, ECDSA 1.60–1.98×, BLS 3.2× |
| **F6 mechanism: report the measurement, claim no cause** (settled 2026-07-28 by Mohamed) | the portability difference is measured and reproducible on two boards; *why* OpenSSL's P-256 is less portable is a fact about that library, not about this thesis | the first explanation (ADX/BMI2) was **refuted by experiment** — masking those features made ECDSA *faster* — and retracted | state "Ed25519 needs 1.05× the cycles on ARM, ECDSA 1.60×" as an empirical finding with no mechanism attached; no further investigation planned |

| **Per-frame chaining adopted on the LoRa arm ONLY** (**F5**, settled 2026-07-28 by Mohamed) | on LoRa the regional payload limit binds (T2a), so lifting the 32 B `prev_hash` out of each record raises b from 2 to 7 at DR5 and buys **3.03× the sustainable record rate** (Λ 0.060→0.182 rec/s, 99.0→33.0 B/rec) for the same duty-cycle budget *(final values: measured H_f = 44 B and a contiguous batch grid. The first report of 2.7× was low on both counts — a sparse grid omitting b=7 had quantized the optimum, the F3 defect again)*. On 802.11 freshness binds (dC/ds = 1), so the identical change buys ~6 % energy and **zero** extra records | a **recorded deviation from the D6-frozen wire format**, scoped to LoRa: the two arms now frame the same ledger differently. Within a LoRa frame, tamper-evidence rests on the frame signature rather than on independently transmitted hashes — equivalent in strength (frames are atomic and signed over ordered records) but no longer two independent mechanisms | `experiments/lora/config.yaml:adopted_chain_mode: per_frame`; `per_record` retained in the sweep as the labelled counterfactual; stored ledger and `Chain.verify()` **unchanged** (receiver derives the omitted links); **E1–E5 and the 75.00 % headline untouched**; docs/02 §9b; pinned by `test_lora_chain_adoption.py` |
| **LoRa arm ships as a scoped modelling chapter, not a measured arm** (settled 2026-07-28 by Mohamed) | the analytical result (T6 + the 130–470× rate gap) is the thesis-relevant content, and it is derivable from primary specs alone; the hardware to measure it does not exist in the inventory | the chapter must not read as an experimental arm — **no hardware, no energy column, no measured validation** — and LoRa's role is long-range *provenance*, not live telemetry | framed as "Generalisation: the low-rate regime", carrying **T6** as its headline; energy deliberately absent from `lora_codesign.py` (the only measured `p_radio_w` is a Wi-Fi figure); limitations stated in-chapter |

| **NS-3 migrated 3.41 → 3.48** (⚠️ **D4 amended**, 2026-07-29, at Mohamed's direction) | the LoRaWAN module (signetlabdei) pins ns-3.48 exactly, and the LoRa arm needs a multi-node capacity envelope that no analytical model can supply (item D2). Migrating is cheaper than maintaining two simulators | **every NS-3 artifact is re-measured.** Both trees are kept — `ns3/ns3_paths.py` selects one via `AUTHBC_NS3` — because results cannot be shown unmoved by deleting the simulator that produced them | **Gate passed** (`ns3/compare_versions.py`, tolerance stated in advance): worst per-point Δ **2.56 %** inside ±3 %. Agreement bands re-measured and **both reported**: unicast↔Bianchi **+0.6/−2.9 % → +1.28/−0.49 % (improved)**, broadcast↔Ma&Chen **≤1.1 % → ≤1.44 % (widened)**. Delay sweep reproduces with the load-bearing number **identical** (V=0.95 crossing at **U=2.80** on both); 3.48 delivers better at low load (loss 1.02 % → 0.12 % at the reference point), consistent with its `WifiPhy` state-machine race fix. Build needs `-j 3` on this 7.8 GB host or the OOM killer takes WSL down |
| **LoRaWAN module payload limit is 222 B, not our 242 B** (found 2026-07-29 while building the LoRa capacity scenario) | the module enforces **RP002-1.0.3 Table 12** (repeater-compatible); our `models/lora.py` uses **Table 13** (non-repeater) and says so in `test_lora.py` | an independent implementation reads the standard the other way. At DR5 this caps the per-frame batch at **b=6**, where our model reports **b=7** | keep Table 13 in the model (it is the documented choice) and run the *simulation* at a payload the module accepts (218 B, b=6); the discrepancy is recorded in `TRADEOFFS.md` rather than silently reconciled |

## Revision decisions, 2026-10-06 (R1–R18) — the external review of the paper

*Mohamed's instruction: "do the recommended decision". Each row is the option recommended in the
revision plan and adopted on that instruction. Labelled **R** so that they cannot be confused
with D0–D9 above. R17 and R18 were Mohamed's to choose; he chose on 2026-10-08 (the section after this one).*

| decision | rationale | shortage | how to solve |
|---|---|---|---|
| **R1 — corrections plus every piece of evidence that needs no new equipment** | answers every statement of the review inside the thesis calendar | contention is still simulated only | R9 |
| **R2 — build the design as one frame format** (`wire_v2`, "lean": sender, receiver, loss), report first and lean side by side; **the first format stays frozen** (D6) | removes the root cause (F45): a design that is a sum of sizes has no receiver to refuse a frame | two formats to explain; the first format's delta rows are still a byte model and are labelled so (`sized_from`) | none needed — the lean rows are emitted frames |
| **R3 — the keyframe interval r is a design variable**, chosen with b under V ≥ 1 − ε | turns F46 into a result: at ε ≤ p only r = 1 passes | costs 3.0 B/record in the first format (71.99 → 74.96) | a cleaner link admits r > 1; the prize is ≤ 3.5 B/record |
| **R4 — the exclusion is restated on one frame definition, over all twelve EU863-870 data rates, with a matrix of what each relaxation buys** | F47: the old test charged neither the chain link nor a self-contained record, and counted seven rates | **"three of seven" and F44 are withdrawn**; the claim is now eight of twelve under four stated conditions | — |
| **R5 — baselines are a ladder (each rung changes one thing) plus an analytic table of the classical stream-signing schemes** (E11, E17) | A+CBOR confounds "sign every record" with "one record per frame" | the stream schemes are **modelled, not implemented**; capacity for them is the saturation bound only | implementing EMSS in the loss emulator was the rejected, larger option |
| **R6 — V is measured with the codec in the loop, under i.i.d., Gilbert-burst and length-dependent loss** (E10) | E3 drew a Bernoulli per frame and compared it with its own mean | under length-dependent loss the design is **below** 0.95 at the 5 % point (V = 0.943) | stated in the paper; no repair protocol is proposed |
| **R7 — the V ≥ 0.95 capacity is found by direct ns-3 search in N, 30 seeds, bootstrap interval** | the same treatment the LoRa arm already had; closes M4 | **the pre-registered ±10 % prediction failed** (F50) and every 802.11 capacity changed | capacities are now per-configuration simulated values |
| **R8 — record sizes are checked on public PX4 flight logs** | no hardware needed | the logs carry position at 5 Hz: nothing is tested below 0.2 s spacing (F52) | a 50 Hz log, or software-in-the-loop |
| **R9 — no new hardware now; "Hardware Validation" leaves the title** | two radios validate airtime, not contention; the title claimed more | the single most valuable missing measurement (three or four radios in one collision domain) is still missing | Mohamed's Pi 3 is a **3B+**, which has a 5 GHz radio, so a third station is available — `OPEN_ITEMS` G4 |
| **R10 — PHY generality by a model-only sweep** (E15) | cheap, and answers "is 6 Mb/s special?" with a mechanism | validated at 6 Mb/s, 20 MHz only; every other row is labelled a prediction | one ns-3 validation point at 802.11p timing |
| **R11 — the paper's low-rate section becomes the exclusion matrix and one paragraph; the rest moves to thesis ch. 10** | the section was a second paper inside the first | the LoRa capacity work is no longer in the paper | it is intact in the thesis |
| **R12 — retraction and audit history moves to the methods paper, thesis ch. 11 and this repository** | a results paper should state results; the history is a contribution of its own | the paper no longer shows how its numbers were corrected | `paper/methods.tex`, `LOGBOOK.md` |
| **R13 — certificates are a second column, both designs charged** (docs/02 §6d) | neither accounting hidden behind the other | explicit certificates only; capacities are simulated without certificate bytes | `OPEN_ITEMS` S10 |
| **R14 — AUTHBC is defined once; "hash-chained ledger" replaces "blockchain-grade"** | the paper builds a signed hash chain, not a consensus protocol | ⚠️ the expansion written is *"authenticated telemetry for a blockchain-style, hash-chained ledger"* — **Mohamed to confirm the wording** | G1 |
| **R15 — an energy table from the existing INA219 runs** (E16) | the paper said energy was measured and showed none | first format only; one configuration is not reportable (contaminated idle windows) and is shown as such | re-meter with ≥ 10 repetitions; time the lean codec on the Pi |
| **R16 — relay placement gets its equation and a pointer to E4; multi-hop is declared out of scope** | it was named as a design axis and never evaluated | no multi-hop result | future work |
| **R17 — venue and page target** | **DECIDED 2026-10-08 — a networking journal without page charges, after the contention experiment** | the paper is written to 9 two-column pages in the conference class and changes class at submission | the next section |
| **R18 — whether the analysis of the review is committed to this public repository** | **DECIDED 2026-10-08 — no.** It stays outside; nothing here quotes the review | — | — |

**Taken during execution under the same instruction.** ⚠️ Each needed Mohamed's confirmation; **on 2026-10-08 he confirmed** the chain link per frame on both arms, the title and the methods paper's title (next section):

| decision | rationale | shortage | how to solve |
|---|---|---|---|
| **The lean format carries one chain link per frame on both arms** | it is one format; a link per record would put back the 32 B the format exists to remove | ⚠️ the 2026-07-28 decision adopted per-frame chaining **on the LoRa arm only**. It still governs the first format, which is unchanged; the lean format extends it to 802.11. Continuity *inside* a frame then rests on the frame signature alone | confirm, or keep the lean format for LoRa only and report 802.11 in the first format |
| **Reported capacities use a send time redrawn within every period** (`nmax_source: period`) | the rule registered in follow-up F1b before its runs; strictly periodic sources freeze phases (F51) | not the published scenario's default source; a real autopilot's timing jitter is not measured here | the strictly periodic results are kept in the same file for comparison |
| **N_max is the largest simulated N whose mean delivery is ≥ 0.95**, with the interpolated crossing beside it | as registered; the interpolated value was added after the data and is labelled | the grid value is coarse where the grid is | grids were refined near every reported crossing |
| **Every result in the paper is a generated macro** (`analysis/paper_numbers.py`) | a typed number is a copy, and copies drifted three times | LaTeX source is harder to read | `paper/numbers.tex` is the table of values |
| **New experiments are E9–E17; review decisions are R1–R18** | E6–E8 and D0–D9 were taken | `OPEN_ITEMS` also has items named E1–E24 — a third namespace, older | none; cite as "experiment E9" / "item E9" |
| **The paper keeps its August title, less the phrase R9 removed:** *"AUTHBC: Feasibility Boundaries for Authenticated UAV Telemetry — An Exclusion Bound and a Capacity Envelope"*; the exclusion is its first result, as the revision plan specified | the 2026-08-07 framing decision stands, and the review asked for the exclusion first | ⚠️ **A first rewrite in this revision had retitled the paper *"AUTHBC: Co-Designing Record Encoding, Signature Placement and Batching for Hash-Chained UAV Telemetry"* and placed the exclusion after the 802.11 results.** Neither was in the approved plan; both were found on a second pass over it and undone. The thesis title is likewise the August one less "Hardware Validation" | if Mohamed prefers the design-first title, it is one line and the section order is one move (`tests/test_paper_numbers.py` holds the current order) |
| **The methods paper is retitled "Nine Ways …"** and gains three classes (C7–C9) | six classes were found by self-audit, three by an outside reader | ⚠️ a title change | revert the title and keep the section |
| **Eleven of the twelve PDFs added in October are NOT redistributed** (**decided by Mohamed, 2026-10-07**, when asked before the branch was first pushed) | the August decision that copyrighted PDFs stay covered what was already public; it did not clearly cover new ones, and a public history cannot be taken back | the rule "a source is not cited unless it is held and read" can no longer be checked by cloning. `docs/literature/HELD_LOCALLY.csv` lists each file with its SHA-256, size and where to obtain it; the tests accept an absent held file only if it is listed there, and check the hash when it is present. ⚠️ The unpublished commits from `e9d9e44` on were rewritten to remove the files — trees otherwise identical, author and committer dates preserved, cited hashes updated; the four pre-registration commits before it (`6f82599`, `47ebbbb`, `e4e3cdf`, `c2080fd`) are unchanged | a new source is added to the manifest and to `.gitignore`, not committed, unless its licence allows redistribution (the one kept, Li et al. 2025, is CC BY) |
| **The stream-signing baselines are simulated as frames** (follow-up F3, 2026-10-07): five more cells of the direct search, predictions committed first | a baseline with a modelled capacity beside a design with a simulated one is still a weak baseline | ⚠️ a simulated delivery is an **upper bound** on what three of the schemes verify (a packet that waits for a later key, a later signature packet or every earlier packet); the schemes are still not implemented | implement one in the loss emulator — the option R5 rejected |
| **Every ladder size that is not an emitted frame is marked** (†): all first-format rows and the lean row without delta coding (F55) | the caption claimed more than the artifact's `sized_from` column says | one lean row stays a sum of parts | a keyframes-only switch in the lean codec (`OPEN_ITEMS` G20) |
| **The paper cites Haber and Stornetta alone for the hash chain; the body uses the title's two nouns** ("exclusion bound", "capacity envelope") | the review asked for the first; the second keeps the approved title honest | none | — |
| **One new source is redistributed: Rajasekaran et al. 2022, CC BY 4.0** | the 2026-10-07 rule withholds *copyrighted* PDFs; an open-licence one may be shared with attribution, as the one that stayed in October | — | — |

## Decided by Mohamed, 2026-10-08 — every point the revision had left to him

*Asked with options and a recommendation for each (the private audit of the review, §7.6). He
chose; the cost of each choice is stated beside it, as for every decision in this file.*

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **One chain link per frame on 802.11 as well as LoRa** (was `OPEN_ITEMS` G5) | **Yes.** The lean format carries one link per frame on both arms | Inside a frame, order rests on the frame signature alone. The stored ledger is unchanged: the receiver rebuilds every record's link and the signature covers it. The 2026-07-28 decision still governs the first format |
| **What "AUTHBC" stands for** (G1) | *"authenticated telemetry for a blockchain-style, hash-chained ledger"* stays | "blockchain-style" appears once; there is no consensus layer and the text says so |
| **Paper title** (G1b) | *"AUTHBC: Feasibility Boundaries for Authenticated UAV Telemetry — An Exclusion Bound and a Capacity Envelope"* stays. ⚠️ **Replaced 2026-12-26** for the paper (see "one final version of the paper"); the thesis keeps its title | The design-first alternative is dropped |
| **Authors** | ~~Mohamed alone; the supervisor is thanked~~ — **superseded 2026-10-25: four authors** (below) | ⚠️ The acknowledgement carries a placeholder for the name. Affiliation, ORCID and a funding statement are still his to supply |
| **Venue (R17)** | A networking journal without page charges, **after** contention has been measured on radios | Submission now waits on hardware he has yet to find. The class changes from `conference` at that point; the exact journal is chosen then |
| **The analysis of the review (R18)** | **Stays private.** This repository refers to the review and never quotes it | — |
| **Sending the response to the supervisor** | After the bench session | The response will then report the bench results as well |
| **Publishing the revision** | A pull request from `p9-supervisor-revision` to `main`, merged after he has read it | Until then `main` still carries the superseded results |
| **The methods paper** | Keeps its new title ("Nine Ways …") and is held until the main paper is submitted | — |
| **Contention on real radios** (G4) | **Find one or two more 5 GHz radios first**, then run it | Not three stations now. The paper keeps "contention is simulated" until then |
| **One bench session** | All four measurements in one sitting: the lean codec timed and metered (G9), the unusable energy row re-metered (G11), crypto timing on the Pi 3B+ and the BeagleBone (G15), Ed25519 batch verification (G19) | Needs his hands; the scripts and the expected values are prepared first |
| **A real LoRa link** | **No** | The exclusion stays arithmetic on the standard's payload table, with emitted frames |
| **Telemetry at 50 Hz and the real stream's timing** (G7, G12) | PX4 software-in-the-loop on the development machine | Real autopilot software, simulated vehicle and clock: not a flight, and not a radio |
| **Two questions about the simulator** (G6, G18) | Both: fresh seeds for the traffic-source difference, **and** a derivation of the airtime rule's slope | Simulation time; the derivation is tested on predictions committed before its runs |
| **Stream-signing baselines** (G14) | Left as they are: sized from their definitions, simulated as frames | None is implemented |
| **Implicit certificates** (S10) | One sentence; they are not priced | The certificate column is an upper bound, and says so |
| **Two sources** (G8, G21) | He obtains Kurkowski et al. 2005; SSDBFAN is read by the agent | Until the first arrives it stays quoted through a held paper |
| **The thesis, next** | Chapter 2 | — |

*Deferred by him and unchanged: mobility (E20) and the LoRaWAN frozen-phase artifact as a second
short paper.*

## Decided by Mohamed, 2026-10-24 — the reviewer revision in the paper and the thesis

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **Which `main.tex`** | His uncommitted 2026-10-12 restyle (committed as his, 87bd25a) | — |
| **A14 and the hardware items B1–B5** | Not stated in the paper or the reply, not even as future work, until the purchases | A reader sees no plan for measured capacity |
| **5G NR sidelink (A11)** | Future work | One PHY family is simulated, 802.11 only |
| **Generative-AI statement** | Removed from the paper and the thesis | IEEE, Elsevier and MDPI require a disclosure at submission; that statement is his to make there |
| **The registration table the reply promises** | ~~In the paper's appendix~~ — **removed 2026-10-25**; the reply no longer promises it | The paper does not show its registrations; the thesis's Appendix B does |
| **A figure or table for every reviewer point** | Yes, in the paper | The paper grows from 15 pages |
| **The thesis** | Each revision result goes into the chapter it belongs to | More edits than one new chapter |
| **Paper and thesis names (2026-10-25)** | "first format" → **record-linked format**; "lean format" → **frame-linked format**; "keyframe" → **key record**, "delta" → **delta record**, reference interval → **key-record interval**; the configuration → **AUTHBC**, the baseline → **per-record signing**; access-rule model → **contention model** (an event simulation, so not "analytical"); the airtime line → **airtime capacity law**; spoilers → interferers; group tag → **group MAC**; lazy → **deferred batch verification**; GNSS-time window → **timestamp acceptance window**. In paper, thesis, figures, tables and the reply | Code and data keep the old identifiers (`lean`, `first`, `\bprLean…`); only printed text changed |
| **Readability review (2026-10-25)** | Every recommendation of `docs/revision/PAPER_CHANGES.md` applied except L2 and L3 (the introduction's questions and the contribution bullets stay as written) | The paper is 18 pages |
| **AUTHBC's expansion (T5)** | **AUTHenticated telemetry for BlockChain-style ledgers** — supersedes the 2026-10-08 decision ("authenticated telemetry for a blockchain-style, hash-chained ledger") | **Confirmed by Mohamed 2026-10-26**, knowing it reverses his choice of 2026-10-08 |
| **Section order (L5)** | The low-rate section now follows the 802.11 results — supersedes the 2026-10 decision that the exclusion is the paper's first result in the body; the abstract still states it first | **Confirmed by Mohamed 2026-10-26**, knowing it reverses the October order |
| **Authors (2026-10-25)** | Mohamed A. Farouk, Mahmoud Abdelaziz, Ahmed F. Darwesh, Ashraf D. Elbayoumy, all Dept. of Communication Engineering, Military Technical College, Cairo | ORCID iDs and a funding statement are still to be supplied |

## Decided by Mohamed, 2026-10-27 — the review of the 18-page paper (`docs/review 27-10-2026/`)

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **Format (L-01)** | The Springer Nature template of his earlier Communications Engineering submission: `sn-jnl` with `lineno, pdflatex, sn-mathphys-num`; Introduction / Methods / Results / Discussion / Declarations, appendices (⚠️ **headings replaced 2026-12-26** by topic headings; the template stands); **no cuts until he decides** | 40 pages in this layout. Communications Engineering charges an article processing charge, which conflicts with the 2026-10-08 entry "a networking journal without page charges": his to settle |
| **Order (L-02)** | The 802.11 result first everywhere: abstract, contributions, body, conclusion | Supersedes the abstract's exclusion-first order (2026-10-26 entry above) |
| **Capacity at the margin (S-01)** | New ns-3 runs at 97 % delivery, registered first (`prereg-S01`, 3149f70) | 420 runs; both crossings held their predictions (`predictions/S01.md`) |
| **Traffic source and the deadline (S-02)** | Argued from existing data: the strictly periodic (send-at-fill) source gives the same mean capacity; a $D_{\max}$ line and a caption note on Fig. 8 | No new runs with a send-at-fill source |
| **Fig. 1** | Redrawn in TikZ with the agreed names | — |
| **Title (L-21)** | Kept | — |
| **Corresponding author (L-26)** | Mahmoud Abdelaziz, mkaremm@mtc.edu.eg | — |
| **Data and code availability (S-36)** | Not mentioned, nothing done, for now | A journal will ask for the statement at submission |
| **AUTHBC's expansion (L-22)** | Unchanged, as confirmed 2026-10-26 | — |

## Decided by Mohamed, 2026-10-28 — the open options of the 2026-10-27 review

He took the recommendation on each of: venue, length, Table 8, the 48 B BLS variant, the ETSI
version, ASTM F3411, Fig. 10's colors and the template files. The rest (placeholders, S-36, PR #1
and #2, thesis markers, hardware, deferred studies) waits.

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **Venue** | Keep the Springer Nature layout; choose the journal later. The 2026-10-08 rule (no page charges) stands | The paper is not yet aimed at one journal |
| **Length** | No cuts until the journal is chosen; then cut to its limit | 40 pages for now |
| **Table 8, nodes per core (S-24)** | Eq. (4), 1 + ⌊1/((Λ/b)t)⌋, the receiver included: Rust **290**, deferred **629** (were 289 and 628); Python 57 and batches 643 unchanged | One node more in two cells; the reply letter and the revision documents follow |
| **48 B BLS (S-15)** | Not timed; the text states it and the speed it would need | A CPU claim for the 48 B variant rests on its two pairings, not on a measurement |
| **ETSI TS 103 097 (S-30)** | V1.2.1 (2015), the version read | The 2021 version is not cited |
| **ASTM F3411 (S-34)** | RFC 9575 only | — |
| **Fig. 10 colors** | The project's palette: purple, orange and aqua (validated, all pairs) | — |
| **Springer template files** | Kept local and git-ignored | A fresh clone downloads the template before `make paper` |
| **The review folder** | Not decided (the recommendation covered only the template files) | Stays out of git |

## Decided by Mohamed, 2026-11-18 — the 802.11b arm's failed test (U-D)

The registered test of the 15–37-station 802.11b cell (Pb1D) failed: 17 of 18 cases, with the
model 4.97–6.34 % below ns-3, outside the registered ±5 % (`predictions/UD.md`). No bug was found.

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **The failure** | Recorded as failed, on the conservative side. The tolerance is not widened and the model is not changed | The model's ±5 % claim does not hold at 802.11b for 15–37 stations |
| **Next work** | Go on with C3–C5, then the validation document | — |
| **The validation document** | (1) Pb1D stated as failed by 4.97–6.34 %, conservative side, with the periodic-source event model (within 0.4 % of ns-3) as the evidence for the cause, linked to the model's stated Poisson limit. (2) The three-term split (18 of 48 held at 802.11b; 17 of 48 at 802.11a) as its own finding: measured against predicted share per term, which term fails where, and whether the failure is in the DIFS-gap term under ns-3's rule, as the C1 note anticipated | — |
| **A corrected loss expression** | Open item U1: a finite-station, periodic-source version, for the ns-3 small-swarm cells and the 2–5-station hardware sessions; registered and tested on new cells only | Not started; waits for his go-ahead after C3–C5 |
| **C5 as first specified cannot run** (F135) | Follow work package D of `docs/prompts/CAPTURE_PROMPT.md`: D1 at 48 Mb/s with constant power, D2 at 6 Mb/s with fading; plan approved; (G19) defined in the prompt | — |
| **U-C4 failed (a unit's frames sent together)** | Recorded as failed, as registered. Register the spread case with the same roots on new seeds (U-C4S), and a burst correction (frames 2 … n: tie term K/(W + K); unit loss 1 − (1 − p₁)(1 − p₂)^(n−1)) tested on new cells only (U-C4B). The report states the design consequence: back-to-back fragments cost more than (G18); spread fragments match it but wait up to (n − 1)/n of a unit period | The burst correction is a proposal under test, not adopted |
| **D2 met the stop condition** (F136) | Record it with its reason (one fading draw per frame, so a frame is error-free or undetected); no D2 capacity runs; the hardware best batch from W3a's measured loss, not from ns-3 | R5 is untested under fading in ns-3; the hardware's length dependence is outside ns-3's channel |

## Decided by Mohamed, 2026-11-19 — the validation report's open questions (`docs/prompts/NEXT_PHASE_PROMPT.md`)

The five open decisions of `docs/revision/2026-11-18_unified_model_validation.md`, and his answers
to the four questions raised while planning the next phase. Branch `p13-sending-pattern`, from
`p12-unified-model` (not merged; merging is his).

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **U1** (finite-station, periodic-source loss) | Go ahead, redefined as two work packages: (G25), the periodic-source correction, tested on new ns-3 cells (B); a finite-station form for 2–5 stations, derived and checked against an event simulation (C). **C is proposed to him before any registration** | C's form is not registered against ns-3 or hardware until he agrees |
| **D4** (hardware-matched 802.11b) | **No guessed values.** It becomes work package H, done after the receiver rule (D) and capture on hardware (G). It reproduces two groups, reported separately: (a) the 5 GHz two-Pi-4 sessions of 2026-10-09, frame burst off, as the fully specified anchor, also used for C's form once accepted; (b) the 2.4 GHz sessions W1e–W1n at the driver default (frame burst on, F75), each judged from its offered rate and frame airtime: reproduced where a station could not hold more than one frame in its queue, flagged as affected by frame burst where it could. Then a short 2.4 GHz session plan with frame burst off, for his approval | The 2.4 GHz sessions where a queue can build up are not reproduced until a burst-off session exists |
| **The contention window for H** | **F116 is a literature value (Bianchi et al. 2007), not a measurement, and is not used as one.** The one-sender cycle (F121/F123) fits several settings: W ≈ 4 with the standard slot and DIFS, or W = 16 with a 9 µs slot and a 28 µs DIFS, within about 15 µs. If a 2.4 GHz session has two saturated senders, W is inferred from its loss (about 2/(W + 1) at N = 2), marked model-dependent, and from no session H reproduces; otherwise H runs at each candidate setting and reports the spread. G's session plan adds a measurement that separates W from slot and DIFS | H's 2.4 GHz rows carry a spread over window settings, not one value |
| **The capture margin for H** | A bracket. The no-capture end: equal power. The capture end, **labelled an assumed channel**: equal mean received power, Nakagami m = 1 fading per frame, ns-3's frame-capture model on, with q from its closed form. No per-pair powers are invented. **Every future session plan logs per-sender signal strength** | The capture end is an assumption, not a measurement of the room |
| **Fragmented units** | **Spread fragments are the design rule,** with the verification wait (n − 1)/n of a unit period counted in the freshness budget. Burst sending stays a stated limitation. A real implementation bursts by default, so pacing is an explicit requirement. No further burst modelling in this task | The registered burst correction (U-C4B, +9 % optimistic) is not pursued |
| **C7 and C6** | **C7 (LoRa duty cycle): run it** (work package E). **C6 (hidden stations): leave it** as a stated, untested limitation | C6's added term 2h·ν·T_f stays untested |
| **While C waits for him** | D, E and F go on. **F's capacities are registered under both the Poisson model and (G25),** so F stays valid whatever B shows | — |
| **The branch** | He merges `p12-unified-model` once CI passes; new work starts from `main` if merged, otherwise from `p12-unified-model`. Nothing is merged by the agent | — |

## Decided by Mohamed, 2026-11-20 — the stops of the next phase (D, C, E) and the frozen LoRa arm

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **D: the capture curve failed as registered** (430/460; my reading missed `CaptureNewFrame`'s start-time window) | D stays recorded as failed. The corrected reading (`simple-frame-capture-model.cc:71–72`) may be used for F and H **after one fresh registered check**: offsets 12, 15, 16, 17, 20 and 30 µs around the 16 µs edge, one frame size not used before, at 802.11a 6 Mb/s and 802.11b 1 Mb/s. **If any point disagrees, stop** | F and H wait for that check |
| **C: the finite-station form** | **Accepted for N = 3–5 at occupancy ≤ 0.5 only, and registered there.** Not patched for N = 2 or high occupancy. Instead, test the unsaturated fixed-point model (the family of `dcf_unsaturated.py`, Malone–Duffy–Leith type, with each station's own queue, tending to the saturated broadcast model) against the event simulation at N = 2, occupancy 0.3–0.9. **Propose it only if it holds there.** If it does not, the 5 GHz anchor sessions are compared with ns-3 and the event simulation only, and no closed form is claimed at N = 2 | A closed form at N = 2 may not exist in this work |
| **E: C7** | (a) d = 10 % with 20 B recorded as **not applicable**: the Class A receive windows prevent the duty limit. Register one new 10 % cell whose period exceeds 2.5 s (larger payload or higher SF), and run it. (b) The two 1 % failures stay failed as registered, with their bootstrap intervals reported. (c) Report the per-node loss distribution and the worst node for every cell, and state whether loss is bimodal under frozen phases. **If it is, that is a finding for the ledger's every-sender criterion** | — |
| **U5: the frozen LoRa arm** | In a twin, measure how much (a) the ADRACKReq downlinks and (b) the missing 4 B MIC each move every published LoRa number. Keep the analytic payload-exclusion results, which neither touches, apart from the simulated ones. **A decision request only if a number moves beyond its stated precision** | — |

## Decided by Mohamed, 2026-11-21 — F's next steps, U5, and the three hardware sessions

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **F (a): the half-duplex factor (F138)** | Register a fresh check of (G23) with q̄ × (N − 2)/(N − 1), (G22a) of the model document (`docs/revision/unified_closed_form_model.md` §8.1), on placements and seeds never used, **at occupancy ≤ 0.78 only** | U-F stays failed as registered; the factor is used only after this check |
| **F (b): the every-sender criterion (F139)** | Two labelled statistics. (1) Each sender's pooled rate over all seeds and the whole run, against (G24). (2) The worst sender per 20 s window against (G24a) (§8.3), registered as written there: the registered quantity is the left side, E[max_j p̂_j], from independent binomial counts at the predicted p_j; the z_N closed form reported beside it; the independence assumption stated with the prediction | (1) needs one placement over many run seeds: a new twin option `--positionsFile`, gated |
| **F (c): (G25) past occupancy 0.78 at 802.11b (F140)** | **Stated as a limit.** One registered test at occupancy 0.80–0.90, without capture, quantifies the error. No new model | — |
| **F (d): hidden stations (F141)** | **The model is limited to swarms where every station hears every other**, with F141 and the outlier configuration as the evidence. No hidden-station term | A node at the edge of range is outside the model; the deployment rule admits a node only above a link margin |
| **U5: the printed LoRa values** | **Kept.** A stated note in thesis ch. 10 gives the measured shifts of both behaviours, that no N_max moves, that the headline interval is unchanged, and that the EU preset's interval [5, 8] becomes [5, 10] under (a) (the wording approved by Mohamed before it goes in). The ADRACKReq reply is realistic behaviour; the missing MIC is the module's omission. **A later rerun, if asked for, keeps the server and adds 4 B of payload in place of the MIC** | — |
| **U5: the N ≥ 20 reproduction drift** | One rebuild from a clean tree; record the result and close the item | — |
| **The three hardware session plans** (`docs/revision/2026-11-20_session_plans.md`) | **Approved, in the order 3, 1, 2.** Session 3: the saturated pair is the primary test of W, the gap distribution supporting evidence; the timestamp jitter on the same board measured and reported first. Session 1: both senders' signal strength logged at every step; the q measured is stated as the Pi 3 receiver's; time permitting, one step repeated with another board as receiver. Session 2: the side-by-side layout; each window sized so that each sender's expected lost frames are at least 25, the count stated in the predictions, windows lengthened or repeated as needed | Signal strength per sender: `iw station dump` is empty in ad-hoc mode on brcmfmac (driver source); a per-MAC firmware query is tested at the boards first, with RSSI read during single-sender windows as the fallback (Mohamed, 2026-11-21) |
| **W1q's starting power** (2026-11-22) | **A fixed 15 dBm for both senders**, pi-A stepped down from it. The plan said "default"; `auto` reads back 31.00 dBm, the driver's cap, so a step below it has no defined value | The absolute power is the driver's setting, not a measured output; the steps are differences, which is what capture depends on |
| **The U5 note's wording** (2026-11-22) | **Approved and inserted** in ch. 10, "What infrastructure collection would buy". One narrowing on insertion, reported to Mohamed: "the printed deliveries" became "the deliveries printed in this subsection", because the chapter's other printed values (0.960, 0.917, 0.871) move by less than the stated ranges (at most +0.0006 under (a), −0.0016 under (b)) | — |
| **The revert logs each step (2026-11-22)** | **Approved before W1q.** After W1p, pi-B's revert took 159 s twice and ended without a LAN address; a soft reboot (09:54, `last -x`) did not clear it, a power cut did, and its volatile journal kept nothing. `revert_adhoc.sh` now logs each step's exit code and duration and keeps the kernel log in the session folder, then syncs. Same commands, same order | It runs after the last window, so no measured quantity changes; the kit differs from the tagged one in this logging only. A locked chip needs a 10 s power cut, not a reboot |
| **W1r's spacing (2026-11-22)** | **20 cm, recorded as a deviation** (Mohamed's choice, asked before the preflight). The registration fixes W1e's 10–15 cm; the boards were set side by side 20 cm apart, and the choice was move them to about 12 cm or keep 20 cm and record it | About 2.5 dB more free-space loss per link than at 15 cm, so capture differences could be a little larger than in W1e; no prediction changed. Layout: `results/hw/channel24/w1r_2026-11-22/LAYOUT.md` |

## Decided by Mohamed, 2026-11-23 — the last board session, U3, the merges and the thesis

The six open questions of `docs/revision/2026-11-22_decisions_of_2026-11-21_carried_out.md`. Plan
approved the same day, including the thesis placement.

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **1. W1q's gradual capture curve** | **A new registered check on power steps W1q did not use,** with the halfway RSSI reading alone. The curve is used only if it holds | If it fails, the thesis states W1q's scored result alone (5 of 6) |
| **2. The contention window** | **Re-derived once** from 2026-11-22's frame-burst-off rate checks, both families, and **one registered test.** If neither family fits, the window is recorded as **not identifiable without a frame sniffer**, and the hardware as bracketed by the two settings | No further window tests in this phase |
| **3. The Pi 3's extra time per frame** | **Registered only if it fits the same session** (it does, about 3 minutes). Otherwise, or if unresolved, recorded as an unexplained property of the BCM43430 | — |
| **4. One session, fixed end; U3** | Items 1–3 form **one board session (W1s) with a fixed end.** **U3 closes after it, whatever the outcomes.** No further hardware sessions in this phase | Nothing is extended or re-run; a void part is recorded as void |
| **5. Thesis and paper** | **Thesis: all five results** (UF2, UG25H, W1p, W1q, W1r), negative ones and stated limits included. **Paper:** (G25) and capture as validated, the one-collision-domain scope, the hardware capture finding; the window and the Pi 3's timing one line each as limitations. **Placement approved:** a new chapter, "A closed-form model of the channel", between ch. 8 and ch. 9 (the model, its scope and limits, then its validation); ch. 8's eq:line and eq:why kept as the path taken; the hardware sessions in ch. 9; the paper's capacity derivation rebased on (G5) | Drafting starts only after this branch is merged into `main`; chapters 9–12 renumber |
| **6. The merges** | **`p12-unified-model` into `main` now** — done by the agent on his instruction (fast-forward to the CI-green `2713629e`, no merge commit, no force; PRs #1 and #2 then showed as merged, their heads being in p12). **This branch once its report is final and CI is green.** All thesis and paper edits on `main` after that. Supersedes the 2026-11-19 row "nothing is merged by the agent" | — |
| **pi-B in W1s** | Keep the step logging. **If a board's chip locks during the session, it stops its own windows and the stop is recorded** (a check before each window in the runner) | — |
| **W1s's part A, Mohamed's answer while registering** | **A step enters the curve, or is scored, only if each sender's single-sender loss at every receiver is ≤ 1 %** (W1q's steps 10 and 15 fail it: 5.73 %, 2.00 %). Whole-dBm steps, pi-A at 13, 11, 10 dBm; one negative-side step, pi-B at 18 dBm with pi-A at 15, kept only if 18 dBm reads back exactly, else the curve covers Δ ≥ 0 only | The negative step was registered on the mirrored curve (the agent's reading, stated to him before the session) |
| **U3 closed (2026-11-23)** | **Closed after W1s, whatever the outcome**, as decided. W1s: the curve not used; the window not identifiable without a frame sniffer; the Pi 3's timing an unexplained property of the BCM43430. No further hardware session in this phase | The thesis states W1q's scored capture result alone; the window and the Pi 3's timing are one-line limitations in the paper |

## Decided by Mohamed, 2026-11-23 (later) — U3 reopened for a frame-level campaign with a sniffer

Prompt: the frame-level hardware campaign (raw data for every comparison with the model and ns-3).
Plan approved the same day (`docs/revision/` report to follow), with his answers to four questions.
Branch `p14-frame-level-campaign`, from `main`.

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **U3 reopened** (supersedes "U3 closed", above) | One campaign with a sniffer. (a) W1q ran in a triangle with two 1 m sides, W1s in an equilateral 1 m triangle, so W1s did not repeat W1q's radio geometry; (b) a BeagleBone sniffer can give frame-level data that no session so far had; (c) the goal is a complete set of raw data for comparing hardware, model and ns-3 | 4–5 evenings at the boards (the plan's estimate) |
| **Two kinds of session, kept apart** | **Calibration** (C1–C3: airtime, gaps, backoff, power, capture) sets the **inputs** of the hardware-matched ns-3 twin and of the model; **validation** (V1–V4) tests predictions from those inputs. **No session both sets a parameter and scores a prediction that depends on it.** The parameter file is shown to Mohamed before any validation registration | — |
| **The sniffer radio** | **The TP-Link TL-WN722N on Blue 2 in monitor mode, with the community driver build he approved on 2026-11-05 (rtl8188eus `af3bf004`, F125), unchanged.** His answer: that approval covers monitor mode. Fallback if the gate fails: an Atheros AR9271 (mainline `ath9k_htc`), a purchase, his call | The gate S0 (capture ≥ 99 %, TSFT, signal ±1.5 dB, 1 Mb/s DSSS, bad-checksum frames) decides before any scored result |
| **W1q's layout, L1** | Rebuilt from **his photographs or the third side's length**, which he has; accepted only if the Pi 3 reproduces W1q's fingerprint (pi-A −41, pi-B −48 dBm at 15 dBm, ±3 dB). Otherwise stated as new, and he is asked | — |
| **The merges** | `main` **fast-forwarded to `p13-sending-pattern`** (`f476d2a3`, CI green; no merge commit, no force). The campaign runs on `p14-frame-level-campaign` | — |
| **U8 paused** | **No thesis or paper edits until the campaign reports,** so that every hardware number comes from its data | The approved placement (2026-11-23) stands |
| **Hard limits** | No edit to `paper/`, `thesis/`, frozen result files or their scenarios; registration before every scored session; out-of-tree code as root only for an approved build; the safety kit in every session (deadman, frame burst and power set and read back, step logs, `chip_check.sh`) | — |
| **The sniffer's driver, read before any data (Law 2)** | rtl8188eus `af3bf004` as built: radiotap carries per-frame signal (dBm), rate and channel, but **no TSFT** (the receive descriptor's TSF word, dword 5, is never copied to `pattrib->tsfl`, and `fill_radiotap_hdr()` emits TSFT only if it is non-zero); **bad-checksum frames are dropped** (monitor mode leaves `RCR_ACRC32` off, and `usb_ops_linux.c` skips `crc_err` frames outside MP mode); **the short-preamble flag is never set** (`if (0)`); **USB receive aggregation cannot be disabled** (an invalid mode falls back to DMA aggregation, about 0.5 ms), so host times are bunched. The WL18xx: wlcore 5.10 lists no monitor mode and "the fw doesn't provide an api to configure the filters … based on the active roles" | Collisions cannot be seen directly; the preamble is inferred from the airtime intercept (C1), not read |
| **The sniffer build (Mohamed, 2026-11-23)** | **Approved: `af3bf004` plus one line,** in `hal/rtl8188e/rtl8188e_rxdesc.c` after `pattrib->shift_sz = …;`: `pattrib->tsfl = report.rxdw5;` (with a two-line comment), as mainline `rtl8xxxu` does (`rx_status->mactime = rx_desc->tsfl`, `RX_FLAG_MACTIME_START`). The patch (SHA-256 `36b2274c318a12e9…`) is kept in the private tools folder: its context is GPL driver code, not redistributed. **Built and installed at the start of the gate evening with Mohamed at the boards,** in the existing `~/authbc_tplink` tree after checking it is `af3bf004` and the file matches upstream; the current `8188eu.ko` kept as the rollback. `tsfl` has one reader, the monitor-mode radiotap filler, so ad-hoc use is unchanged | — |
| **The WL18xx retest (Mohamed, 2026-11-23)** | **Run once, 60 s:** an AP role on channel 11 with a monitor interface beside it (untried in F121), while pi-A sends a known stream; **expected: 0 frames,** from the source above. Recorded and not repeated | About 5 minutes of the gate evening |
| **After the gate S0 failed (Mohamed, 2026-11-23)** | **The ≥ 99 % rule is kept for C2, C3 and V3.** A registered probe of the overload hypothesis: the sniffer at about 3 m and about 5 m from the senders (or behind a wall), all boards fixed, completeness reported per sender and whether the driver passes checksum-failed frames; a placement that reaches ≥ 99 % is re-gated there. **He will try to obtain an AR9271 adapter** (for example an Alfa AWUS036NHA; a TL-WN722N only if version 1); its gate is prepared to run the day it arrives. **C1 runs now with the TP-Link,** completeness stated per sender, gaps straddling a missing frame excluded by sequence number, the sensitivity stated. **If no suitable adapter by 2026-11-30,** the collision and capture sessions use the receivers' logs as in W1p and W1q, with the sniffer for timing only, and the report states it. Asked: the power-compression check, transmitter or receivers (answered in `predictions/S0.md`, Outcome: most likely the transmitter, not established) | The gate's TSFT statistic (median against mean) is corrected in S0b, on new windows |
| **S0b's signal criterion (Mohamed, 2026-11-27)** | **Scored as agreement between the AR9271 and the TP-Link on the same frames** (frames captured by both only), within **±1.0 dB per step**; both are reported against the set power beside it. **An unscored diagnostic in the same session:** pi-B and the Pi 3 each step 15, 12, 9, 6 dBm while the AR9271 records. If their steps track the set power within ±1.5 dB, record that the AR9271 is linear and the compression is pi-A's transmitter; if they also compress, record that sender and receiver compression cannot be separated without an external reference, and propose the HackRF measurement | Departs from the prompt's "follows the set power ±1.5 dB", because S0 showed pi-A's own output falling about 0.7 dB per dB |
| **Runs without Mohamed at the boards (2026-11-27)** | "I am not at the boards; try to do your best without me touching the boards. Every thing still where it was. Blue 2 only." So: sessions that need no board moved run remotely (P1's extra placement where the sniffer stands, C1), each after a preflight GO; P1's 3 m and 5 m placements, which need the sniffer moved, are **not run** and recorded so; S0b's AR9271 goes on Blue 2 (with the TP-Link, so through a powered USB hub) | A board that locks up stays down until his power cut (`chip_check.sh` stops its windows). The boards had all rebooted together on 2026-11-25 22:27 (a power cut, presumably), unmoved |

## Decided by Mohamed, 2026-11-28 — fixing the model report's three open issues

Prompt: "I want to fix the first 3 issues remaining" of the model report (2026-11-27,
`docs/reports/2026-11-27_model_report/`). Plan approved the same day, with his answers to four
questions. Branch `p14-frame-level-campaign`.

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **Issue 1: the closed form has never been tested on hardware** (W1e, W1j, W1k were predicted by W1c's event simulation; W1r only recorded the closed form) | **Both paths.** (a) **V1a now:** the finite-station form as stated (W = 32, rule A) against a new trio session at occupancy 0.3–0.5, ±15 % on the loss, run remotely. (b) **A hardware-matched form later:** derived from C1's measured backoff, checked against the event simulation, calibrated by C2, a parameter file for his review, then **V1b on a new session** | V1a is expected to fail on the optimistic side (the stored trio point at u = 0.5: 0.40 % against 0.58 and 0.66 %), and its registration says so. It is run because the claim must be tested as stated. The matched form waits on C2 and on his acceptance of its derivation |
| **Hardware sessions without Mohamed at the boards** | **Yes, remotely,** for V1a, and for C2 if needed: boards left in W1s's 1 m triangle, with the safety kit (preflight, chip check, stop a board's windows on a lock-up) | Geometry is as left, not re-measured; the session records RSSI per sender so that a change is visible |
| **Issue 2: "misses on the safe side" holds only for the root of (G5)** | **Scope, plus a registered ns-3 test (UJ) on new cells.** Every positive error in the scorecard is a frozen-phase run (zero jitter and drift, audit A1); with jittered or drifting timers the root is below ns-3 in all 68 stored cases. UJ tests frozen phases against 20 ppm drift (with a 1 µs jitter, the scenario's minimum for a skew), jitter 0.1 ms and 1 ms, and the designated source; an outcomes table written first fixes which scope sentence each result gives | About 1 700 runs, not the ~500 estimated in the question. The scope comes from fresh cells, not from dropping the stored miss |
| **UJ's scope sentence (its outcomes table's "stop and ask" row: the frozen source on the safe side in both new cells, by 0.07 and 0.30 %)** | **Frozen phases are excluded from the safe-side claim.** "The root of (G5) is on the safe side for timers with jitter or clock drift (5 of 5 new cells, 68 of 68 stored); frozen phases lower ns-3's capacity by about 4 %, to the root or past it (stored C, D), so they are outside the claim" | Rests on two new frozen cells at the root and two stored ones past it; real timers and the radios' redrawn sends are not frozen. The law (G9) was optimistic under frozen phases in all four |
| **Issue 3: UD failed ±5 % at 802.11b, 15–37 stations** | **A registered test (UD2)** of (G25) on new 802.11b cells (200 B at 10/s, 320 B at 8/s) at W = 8, 16, 32 and ε = 2, 5, 10 %, ±5 %. **UD stays failed as registered** | Up to about 4 300 runs (seven node counts per target, finer than U-D's grid), not the ~1 500 estimated. UG25 covered only W = 32 and ε ≤ 5 % at 802.11b |

## Decided by Mohamed, 2026-11-29 — a separate hardware-matched model from a literature survey

Prompt: "first check the pi's window setting; if it's a blocked road, then I want a separate model
that matches the hardware, with a proper survey of literature work on it, then derive the formulas
from the literature work, all with math with its corresponding reference". Plan approved the same
day, with his answers to four questions and, later, two more.

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **The Pis' window setting** | **A blocked road** (checked 2026-11-28, read-only): `iw` 5.19 sets only queue lengths; the Raspberry Pi brcmfmac driver has no `set_txq_params` operation and only reads the firmware's EDCA values; the backoff is in closed firmware (BCM4345/6 7.45.265, BCM43430/1 7.45.98). Firmware patching (Nexmon) is not proposed | The radios' rule must be an input of the model, not a setting |
| **The matched model's form** | A **LaTeX document**; a **focused, documented survey** (30–40 sources, protocol written first); **both hypotheses** for the busy-medium rule until C2; **both** few- and many-station forms | The survey found 38 sources; the core 18 were fetched by Mohamed through his library, held locally and never committed |
| **The tie probability per count** | **Exact form, 1 − ∏(1 − κ)**, as derived from Tinnirello and Bianchi 2009's per-cycle rule. It equals (G5)'s tie term exactly in the many-station limit (an identity for geometric counts) and FS only to first order | The gap from FS's k/(W + k) is reported at the 12 U-FS cells; FS stays as validated |
| **Credit for the busy-medium share** | **Corrected in the model report now:** a = ν(T_f − δ)(1 − p/2) has the form of Hassan, Vu and Sakurai 2011, Eq. (6), which predates Sepulcre 2022 | The model document's text is changed only with his approval of the proposed note |

## Decided by Mohamed, 2026-11-30 — the matched model accepted, with two amendments

Prompt: "Derivation accepted, with two amendments", (a) and (b) below, then the limit, the model
document and three housekeeping items; then his answers to four questions. Plan approved the
same day.

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **The derivation** (`docs/reports/2026-11-29_matched_model/`) | **Accepted, with two amendments** | — |
| **(a) What the 45 desk-check cells are** | **Development evidence, not validation:** they were used to find the fix. The first form's 1.29× failure under H-all **stays recorded as failed** (it was a development check, not preregistered, so it is recorded as a failure and no tag is backdated). The fixed form is **registered with its predictions (U-M1) and tested on new cells, before C2 and V1b** | U-M1 runs against the event simulation only; the hardware tests are C2 and V1b |
| **(b) The countdown assumption** | **Stated:** the fix assumes a frozen counter of 1 cannot send at the end of DIFS. Some implementations count down at the DIFS boundary, which brings back ties with fresh zero draws. **The event simulation gains that early-countdown variant**, and **C2 must tell the readings apart**: for each, the gap histogram after a busy period is predicted without fitting and scored against the sniffer data | The model needs an early-countdown leftover kernel (the document's H7) |
| **The early-countdown reading** (his answer) | **A second switch:** draw (uniform = H-post, C1's shape = H-all) × countdown (legacy, or a decrement at the DIFS boundary); four combinations predicted and tested. C2 scores two histograms: fresh frames after a busy period (the draw) and frozen frames at resumption (the countdown) | Four readings, not three; H-all with early countdown, where the fix's assumption bites hardest, is covered |
| **U-M1's tolerance** (his answer) | **±10 % per cell**, model over simulation, fixed before the run and not widened | The development cells were within 8 % under the matched readings |
| **The optimistic miss** | **Recorded as a limit, no tolerance change:** up to 8 % optimistic at 10–30 stations under H-all (many-station form). **Any design rule that uses the H-all form there must carry it** | — |
| **The model document** | **`docs/revision/unified_closed_form_model.md` replaced by his rev 21 export** of the Claude Doc tab, which has the Hassan et al. 2011 credit and the exact per-count tie, 1 − (1 − 1/W)^k (Lemma 1). **`proposed_model_document_note.md` is not applied** (removed) | Rev 21 cites Hassan et al. as [D8], a label defined in the Claude Doc, not in this snapshot |
| **The two IEEE Xplore papers** not held (10.1109/lcnw.2013.6758508, 10.1109/access.2019.2946989) | **He downloads them himself** | — |
| **Where survey downloads go** | **`docs/literature/`**, a folder that survives a reboot, never the scratchpad | — |
| **A bug in the matched event simulation, and the three-station limit** (asked after the plan's stop rule was met) | The bug (a post-backoff counter of 0 survived as a stale 0 when another station started at the end of DIFS) is fixed and regression-tested (LOGBOOK 2026-11-30). With the corrected simulation the few-station form is optimistic by up to 14 % at three stations near u = 0.5 under every reading, the standard rule (FS) included, as U-FS found against ns-3 (−9.3 %, −11.9 %). **Keep ±10 %, and state the limit before U-M1:** the few-station form is optimistic by up to 14 % at N = 3, u ≥ 0.45, under every reading; no tolerance change; design rules there carry it | U-M1's trio cell at u ≈ 0.44 is scored as usual and may fail on the predicted side |
| **His uncommitted work** (his answer) | **Committed, all four files:** the Makefile's `figures` line, `docs/README.md`'s two links, and the files they point at, `analysis/figures_hw_simulation.py` and `docs/AIRTIME_CONTENTION_PROOFS.md` (2295115a). Then the index entry for the new report | The script's outputs in `results/presentation/` stay out of git |

> **Open items live in [`OPEN_ITEMS.md`](OPEN_ITEMS.md)** — the single tracked list of
> everything assumed, deferred, unvalidated or accepted-as-a-limitation. Decisions live here.
> **What each decision COST is in the trade-off register at the end of this file** (formerly
> `TRADEOFFS.md`) — required reading before
> quoting any number: this is an optimization problem, so a reported configuration without its
> alternatives is a selection, not an optimization.

## Decided by Mohamed, 2026-12-01 — the model improvements' sensitivity wording

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **Which elasticities to quote** (work package C, `docs/revision/2026-11-30_model_improvements.md`) | **(G9)'s closed-form elasticities, with the root of (G5)+(G25)'s finite differences beside them** | The brief's 1 % agreement test against the root stays recorded as failed (64 of 70 values differ by > 1 % relative, at most 0.077 absolute): (G9) is the tangent at ρ*, and (G25) adds a dependence on N. A reader sees both numbers |

## Decided by Mohamed, 2026-12-07 — the TP-Link as node 4's radio on the Pi 3 B+, and a confirming preflight

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **Node 4's radio** (the B+'s own radio stayed 14–25 dB down at pi-A in every four-Pi layout, W1t–W1z) | **The TP-Link TL-WN722N on the B+**, on the community driver approved for Blue 2 (`af3bf004`) **plus a three-line signature-only patch he approved** for the Raspberry Pi 6.12 tree ("patch it and rebuild") | W1t's question (does the ratio hold on four Pi radios) is set aside, not answered: node 4's radio is again W1j's. No sniffer during a run (the TP-Link was it; the AR9271 could take the role later). The TP-Link's power cannot be set, so only the Pis can follow it. Out-of-tree kernel code as root on the B+; rollback in the LOGBOOK |
| **Quick unregistered steps before registering** ("go with B, run the quick steps") | Three rounds of W1m's rule: **1.425 → 1.273 → 1.178×, TUNED** | The tuned powers are chosen from unregistered data: a selection of the setup, disclosed in W1aa, not of any scored quantity |
| **The preflight before the session** (W1aa) | **A confirming read of the tuned powers; the session goes ahead if its spread is ≤ 1.5×, the long run's own gate, and the spread is reported either way** | Repeat noise is about ±0.08×, so 1.178× could read near 1.26×; registering the gate's threshold in advance stops a borderline read from becoming a decision made after seeing it. A read between 1.25× and 1.5× starts a run whose own gate may still abort it |
| **The capture-rule miss** | **Scored on all four rounds before registering, its final status stated in W1aa** | 25 of 29; all four misses are the TP-Link over the Pi 3 at pi-B (4–11 dB). The rule does not hold for that pair; the cause is open |

## Decided by Mohamed, 2026-12-20 — the model's corrections applied, and two ns-3 checks run

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **The corrections of the review of December** ("apply the patch") | **Applied to the paper and the thesis.** Eq. (6) is printed by who had waited, with (1 + a) derived; Eq. (7) has its source (Norros *et al.* 1991) and a direct check; the three-radio test names the form it tested; four boards are said not to be N stations; the sweep is read by its intervals | Same equations, so no capacity moves. The paper is about a page longer. The reading of the sweep by capture is after the fact and says so |
| **Two ns-3 checks** ("run the two ns-3 checks") | **Registered and run as U-W1 and U-T1** (`predictions/UW1.md`, `predictions/UT1.md`), their wording for each outcome fixed before the runs | 3 580 runs. The outcomes decide what the two documents say about the parts of Eq. (6) and about strict timers at 802.11b |

## Decided by Mohamed, 2026-12-24 and 2026-12-26 — one final version of the paper

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **Paper title** (replaces G1b of 2026-10-08) | *"One Signature per Frame: How Many UAVs Can Broadcast Authenticated Telemetry on One Channel"*. **The thesis keeps its own title.** In the paper body Eq. (line) is the *airtime rule of thumb*; "capacity envelope" is dropped | The title states the central claim (one signature per frame of four records lets about 3.5× as many UAVs share a channel, and a closed-form model predicts how many). "Exclusion bound" leaves the title; the LoRaWAN exclusion becomes a limit (§7) |
| **Headings** (replaces the Introduction / Methods / Results / Discussion part of L-01, 2026-10-27) | **Topic headings**: problem and prior work, design, capacity model, simulation, hardware, limits, recommendations. The sn-jnl template and the rest of L-01 stand | Methods no longer has its own section: the ns-3 setup and statistics open §5, the implementation and measurement methods are Appendix C |
| **Names** | *capacity model* for the closed-form equations, *event simulation* for our simulator, *ns-3* for ns-3; the event simulation is never "contention model" in the paper. *Node* for a sender, *board* for a device that stands in for several, *collision domain*, *few-station form* | The thesis keeps its older names. The three figures whose legends carry a name have paper copies (`*_paper.png`); the thesis files are unchanged |
| **Hardware presentation** (2026-12-24, with the limits sentence and the two thesis figure files approved as they are on 2026-12-26) | §6 opens with 3.28 over five valid sessions against 3.30 from the **event simulation** for four boards, about 3.2 for separate nodes (factor 0.976 from the event simulation), beside the capacity model's 3.12 for separate nodes, **which was not the registered prediction**. One neutral sentence on the five excluded runs; session detail in the appendix. The three-radio test is one sentence in the limits and an appendix | The agreement is stated as agreement on the capacity ratio only. The history of the sessions leaves the main text |

## Decided by Mohamed, 2026-12-26 — the final referee review applied

The review (kept outside the repository) had 28 points. Mohamed approved them with changes; no result,
raw file, registration or pass criterion moved, and nothing was simulated or measured for it.

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **Which runs count** (A2) | A long run is one complete planned sequence of windows. **Twelve** aimed at the ratio: five gave it, W1f was valid but did not determine it, six are void (W1g, W1h's two attempts, W1n session 1, W1aa: balance; W1ab: the adapter left the cell). The mean of the eight ratios (3.29) is a check made afterwards | The build now checks each void run by its own registered reason (`paper_numbers.VOID_RUNS`, `tests/test_long_runs.py`); the old check passed on W1ab for the wrong reason |
| **The published schemes** (A1) | TESLA with four records per frame is a row of the table: 141.3 nodes, more than AUTHBC, but 23 % of its records in time and no non-repudiation. One record per frame is said to be our choice, not the sources' | A MAC tag with four records per frame was not simulated, and the paper says so |
| **The model's range** (A4) | Below an occupancy of 0.82. Above it the model is optimistic, by 7.7 % in one stored case. 71 further stored cells were scored afterwards and are labelled so | The model is not recommended above 0.82 |
| **Eq. (8) and its sources** | Roberts and Virtamo 1991: the exact queue, and that a Poisson assumption can overestimate. Norros *et al.* 1991, Eq. (3.4): the approximation. Replacing (1 − ρ)/ρ by 1 − ρ, and the normalisation, are **our** changes. Mohamed read both papers; neither PDF is in the repository | The support for R at our loads is ns-3, not the reference |
| **Eq. (B4)** (A12) | Stays: it is the registered, scored form. The exact tie probability is a later remark | Its range above an occupancy of 0.5 has not been established |
| **Symbols** (A26) | Paper only: ℓ payload, q signatures per frame, β = (N − 1)fT. The thesis keeps its symbols and says once that its contention model is the paper's event simulation | — |

## Decided by Mohamed, 2026-12-27 — the introduction, and five corrections

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **The introduction** | It leads with the capacity model; title and section order stay. One commit (`e029fa78`), so that it can be reverted. The second contribution is "The design and its accounting" and not "the design it leads to": the records show that the design came first (batching under one signature in July, built as one frame on 6 October) and this model later (17 November) | The order of the contributions differs from the order of the sections. "The cost that binds is the frame" is now 2.2x from sharing the frame and 1.6x from one signature per frame |
| **The 35 of 40** | Kept, in the paper's appendix only, as a check made afterwards. On the 24 cells known when our form was chosen both forms hold on all; on the 16 registered cells ours holds on 16 and the published form on 11 | It is not an independent validation, and the text says so |
| **LoRa, EU gateway preset** | The paper gives 8 nodes [5, 8] with the gateway's downlinks and 8 [5, 10] without them (`u5_lora.csv`) | — |
| **Above occupancy 0.82** | One range everywhere: -0.3 to +7.7 % on nine cells, positive on all but one | Replaces "turns optimistic" |
| **The intermittent tests** | `TestTheSentLog` sends for 30 s instead of 0.3 s (Mohamed's approval, 2026-12-27); its checks are unchanged. The delta round-trip test is not changed | The machine's stalls reach 10.5 s (`OPEN_ITEMS.md`, E-SK) |
| **Security wording** | Paper and thesis name each proven property with its Tamarin model, and list the unfinished lemmas once (App. D.7; thesis §3.4.3) | An unfinished lemma is neither proven nor refuted |

## Decided by Mohamed, 2026-12-27 — the review of the 61-page paper and the 176-page thesis

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **Loss on radios** | No claim that the model predicts absolute loss on radios at any load. The three-radio test (losses 0.3–0.7 %) lost more than the model, the four-radio sessions less; the two differ in load **and** in the number of radios | The cause of the difference is not established |
| **The sweep's line, 0.69 p + 0.18 %** | The slope is *consistent with* capture, which was not tested. The offset is unexplained | Corrects an error: the text set the offset beside the loss without contention, which `dsss_hs2.py` had already subtracted before the fit |
| **The exclusion's fourth condition** | p > 1 − √(1 − ε), 2.53 % at ε = 0.05, replaces ε ≤ p in the paper, in Theorem 4.4 and wherever the argument needs that two frames are not allowed | ε ≤ p stays where it concerns a frame that depends on its predecessor. `docs/02` and `docs/PROJECT_GUIDE.md` still print the older, sufficient condition |
| **Sign of the PHY table** | Positive means more nodes than ns-3, as in the model-check table. Flipped in `paper_numbers.py` only; the artifacts keep ns-3 against the model | The error is relative to the event simulation's own value |
| **The ledger audit's time** | One core of a desktop PC (Core i5-14400F), one run | — |
| **Not applied** | The IJDSN article number: the registry gives another one (155014771773819). RFC 9575's editor as first author: it needs a second entry in the fixed list of name exceptions of `tests/test_citations.py` "Three to four times too high" stays in the thesis: the two old times are in `hw/BENCH_SESSION.md` and `tests/test_bench_session_hw.py` checks the ratio | Open for Mohamed |
| **RFC 9575's editor, and the older condition in two documents** (approved later the same day) | The editor is printed first, as on the RFC's title page; the registry omits the name, so the entry is the second in the citation test's list of name exceptions, backed by the stored official text. `docs/02` and `docs/PROJECT_GUIDE.md` now use p > 1 − √(1 − ε) where two frames must not be allowed | At ε = 0.05 and p = 0.02 a unit may span two frames; `docs/02` said the exclusion held there too |

## Asked by Mohamed, 2026-12-28 — headings, a frame figure, a visible comparison, clearer text

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **Headings** (his ask) | Noun phrases everywhere in the paper and supplement; "When to Use It, and When Not" is now **Limitations**. No heading is a question or a sentence | `tests/test_paper_numbers.py` follows the new names with the same conditions |
| **The frame figure** (his ask) | `paper/fig_frame_layout.tex` in Section 4.1; the field-by-field byte table moved to Appendix A | — |
| **Position against prior work** (his ask) | Section 2 in three groups with a grouped Table 1; `fig_prior_work.png` in Section 6.3 with the capacities of the published schemes; their table of values moved to Appendix D | One record per frame for the others stays our choice, and the text says so |
| **RFC 9575's Wrapper and QEdgeChainDB** | **Removed again (Mohamed, 2026-12-29)**: not named as related proposals in Section 2, Table 1 or Section 6.3. RFC 9575 stays cited where it was before, for paging and for the sizes in the supplement | Both sign several messages at once, so the paper must never claim that this is new or first |
| **Title** (Mohamed, 2026-12-29; replaces the 2026-12-26 one) | *"One Signature per Frame: Capacity of Authenticated UAV Telemetry Broadcast on a Shared Channel"* | The thesis keeps its own title |
| **Byte sizes of the frame** (his check, 2026-12-29) | 30 seeds x 1000 records encoded again and cut into fields by a separate parser, at 50 and 20 ms spacing: 145.77, 173.00 and 372.00 B; header 23, link 35, key record 24.0, delta 9, signature 64. All as printed | — |

## Asked by Mohamed, 2026-12-30 — one Tamarin model

| decision | chosen | what it costs, or leaves open |
|---|---|---|
| **The proofs** | One model with the chain and the clock replaces "three models, not composed" in the paper and the thesis (F153). The five older models and their registration stay in the repository | A frame is still one unit, with one session per key; key and delta records and the group MAC are not modeled |
| **Continuity** | The text says what each check gives: signature and sequence number for an honest sender, the link for the shared predecessor | Found by breaking the model on purpose |

## Decision → downstream frozen artifacts (blast-radius map)
Use this whenever a decision changes, to know exactly what to re-run + re-freeze + re-validate.
- **BLS size** → `e4_crossover.csv`, `e4_bytes.csv`, `framesizes.csv`, E5 (`g_a` dict). *(F1: E4 was the missed one.)*
- **encoder/schema** → `p1_sizes.csv`, `e1_dominance.csv`, `framesizes.csv`, E2/E3/E5 (sizes), all size figures.
- **measured timings (P7)** → E4 (crossover), E5 (energy), the crypto anchor tables.
- **powers (P7)** → E5 energy column only (headline auth-bytes unaffected).
- **airtime/T_FX** → energy model → E5 energy; NS-3 comparison uses its own airtime (separate).
- **MTU / H_f / batch grid** → E2, E3, E5 (feasibility + b_max).
- **lean frame layout (`wire_v2`, `models/frame.py`)** → `frame_components`, `e3_codec_loss`, `design_ladder`, `exclusion_matrix`, `lora_budget`, `phy_sweep`, `stream_baselines` → `paper/numbers.tex` → every table of the paper and of thesis ch. 7, 8, 10.
- **`ns3/authbc-delay.cc` or the direct-search plan** → `ns3_nmax_direct_runs.csv` → `ns3_nmax_direct.csv` → `design_ladder.csv` (`n_max_v95*`) → `numbers.tex`, `fig_nmax_direct.png`. ⚠️ Hours of simulation; the frozen gate checks the summary against the runs file, not the runs against ns-3.
- **measured timings (P7)** also → `design_ladder` (`n_cpu_one_core`), `freshness_budget`, `energy_table`.

---

## Trade-off register — what every decision bought, and what it gave up

*Formerly `docs/TRADEOFFS.md`, merged here on 2026-11-01 so that each decision and its cost are
in one document. Rows written before the October 2026 revision carry the numbers of their date;
where a later finding changed a row, a correction note follows it.*

### Trade-off register — what every decision bought, and what it gave up

*Formerly `docs/TRADEOFFS.md`, last changed 2026-10-09. Copied verbatim on 2026-11-01; headings moved down one level and relative links re-pointed.*

*Created 2026-07-29 on Mohamed's instruction: **this is an optimization problem, so the work does
not rest on finding the best numbers. State everything, choose what to stick with, and state the
trade-offs for every decision.***

That is a methodological requirement, not a formatting one. An optimization result is only
meaningful if the feasible region and the objectives are visible; a single reported configuration
with its alternatives suppressed is a *selection*, not an *optimization*. This file is the index of
every choice that shapes a reported number, with its cost stated in the same breath as its benefit.

**How to read the status column.** `DECLARED` — chosen deliberately, alternatives reported, cost
accepted. `MEASURED` — settled by measurement, not judgement. `FORCED` — the alternatives are
infeasible, so there was no real choice. `OPEN` — not yet settled (see `OPEN_ITEMS.md`).

Companion documents: **`DECISIONS.md`** (the decision log with dates and blast radius),
**`OPEN_ITEMS.md`** (what is still unresolved), **`audits/model_provenance.md`** (the findings
behind several rows here).

---

#### 1. The operating point

| # | Decision | Bought | Gave up | Status |
|---|---|---|---|---|
| **Λ = 50 rec/s, D_max = 100 ms** — **ADOPTED 2026-07-30** | primary operating point | b=4 ⇒ 75.0 % auth / **58.68 % total cut** (identical to the alternative — only Λ·D_max sets b); **fully compliant** with 3GPP TS 22.125 (≥10 msg/s, ≤100 ms); Λ=50 Hz is PX4 `MAVLINK_MODE_ONBOARD`, read from source | **~2× swarm size**: N ≤ 100 at V≥0.95 (35 at saturation) instead of 213 (103). Requires the vehicle to actually stream at 50 Hz | **ADOPTED** (B3, docs/01) |
| Λ = 20 rec/s, D_max = 250 ms | reported alternative, **no longer the headline** | b=4 ⇒ same 58.68 % cut; supports **N ≤ 213** at V≥0.95 | **Violates TS 22.125 R-5.2.2-011** (≤100 ms). The deviation buys **no bytes** — only swarm size. Retained because a deployment outside §5.2.2's scope may prefer it, and because hiding it would hide the size of the trade | **REPORTED, not adopted** |
| ⚠️ **Λ < 40 Hz with D_max = 100 ms** | — | compliant | **b = 1: the co-design collapses to a 12.2 % cut.** b ≤ Λ·D_max means holding b=4 under a 100 ms deadline needs Λ ≥ 40 Hz. **The batching benefit is not available at every compliant point** — it is a constraint on the application's telemetry rate, not on the cryptography | **FLOOR OF THE REGION** (B3) |
| | *alternative:* Λ=50, D=100 ms | fully compliant, **identical bytes** (Λ·D=5 ⇒ b=4), PX4 `ONBOARD` is a real mode, and **feasible** — U=1.39 is inside the measured V≥0.95 boundary of U≈2.435 | halves the supportable swarm: N≤213 → **N≤100** | reported |
| | *alternative:* Λ=21, D=100 ms | compliant, lowest channel load | cut halves to 50 %; **knife-edge** — at Λ=20.0 the b=2 frame takes 100.37 ms, so b→1 and the cut → **0 %**. Superseded: Λ=50 is compliant *and* keeps the full cut | reported, not adopted |
| **N_local = 50** | neighbourhood size | a swarm the baselines cannot serve (32) and the co-design can (103) | not independently cited; justified *by* the envelope rather than by a density source | **MEASURED** as a curve (B2) |
| **p ∈ {0.02, 0.05, 0.10}** | loss grid | mechanism-grounded (802.11 broadcast has no ACK, no retransmission ⇒ receiver sees raw channel error) | no single measured FANET PER; 20–100× more pessimistic than TS 22.125's managed-C2 99.9 % — conservative, but not tied to a measurement | **DECLARED** (B4) |
| **ε = p** | verifiability target | makes T6's n_max = 1 exact, closing the fragmentation escape | a looser ε would admit fragmentation and weaken T6; the theorem is stated with its condition (ε ≤ p) rather than the value | **DECLARED** |

> **Corrected 2026-11-01.** The capacities in this table (100, 213, 103, 35 and 25 / 32 / 103)
> came from one load ceiling, which a registered test showed is not invariant (F50, 2026-10-06).
> Capacities are now simulated per configuration: 35 → 124 drones at 5 % frame loss and
> 27.6 → 97.3 at 3 % (`results/raw/design_ladder.csv`, `results/raw/capacity_97.csv`). The
> 58.68 % saving is now 70.3 % in the frame-linked format. The decisions themselves stand.

#### 1a. LoRa channel count — why "use as many channels as possible" is right for a gateway and wrong for us

*Raised by Mohamed 2026-07-30. The intuition is correct for the infrastructure case and inverts for
ours, so it is recorded rather than answered in passing.*

| option | what it buys | what it costs | verdict |
|---|---|---|---|
| **1 channel (868.1), all nodes** — **ADOPTED** | **every node can hear every other node.** The only configuration in which a single-radio peer receives the whole neighbourhood | ~3× the collisions of a 3-channel deployment at the same load | **ADOPTED for the ad hoc arm** |
| 3 channels (868.1/.3/.5), gateway collects | **MEASURED (F25):** ~**2.68× aggregate delivery at N=50** (0.2532→0.6781) and reaches N=100 at 0.5308, which the peer config cannot. ⚠️ But **N_max only 5 → 8** at V≥0.95 — the threshold sits on a near-vertical part of the curve | ⚠️ **a single-radio peer tuned to 868.1 cannot hear a frame sent on 868.3.** Fine for a gateway with 8 demodulators across all three; **broken for peer-to-peer broadcast** | **correct for infrastructure, not for us** |
| 3 channels + multi-radio peers | collision reduction *and* full reception | 3 radios per UAV — a hardware change, not a configuration | out of scope |

**Two facts behind this, both verified at source:**

1. ⚠️ **Extra channels buy zero extra airtime.** The EU868 duty cycle is enforced **per sub-band**,
   not per channel, and all three mandatory channels sit inside **g1 (868.0–868.6 MHz), which has a
   single 1 % budget** — confirmed in the ns-3 module: `AddSubBand(SubBand(868.0e6, 868.6e6, 0.01,
   14))`. Hopping across them spreads the *collisions*, it does not raise the *rate*. So `Λ` and the
   whole duty-cycle-derived batch argument (docs/02 §9) are unchanged by channel count.
2. **Broadcast requires a shared channel.** For a provenance ledger every peer must receive every
   record. With one radio per node, that is only possible if all nodes transmit and listen on the
   same frequency. Channel diversity and broadcast reachability are in direct conflict, and the
   ledger needs reachability.

**Net:** more channels is the right answer to "how many UAVs can report to a ground station" and the
wrong answer to "how many UAVs can hear each other". We are asking the second. See F21.


#### 2. What is claimed, and how

| # | Decision | Bought | Gave up | Status |
|---|---|---|---|---|
| **Headline = total bytes (−58.68 %), reported as a decomposition** | honest attribution | claim matches evidence; all four axes genuinely contribute to *total* bytes | a smaller, less quotable number than the 75 % it replaces | **FORCED** by F13 |
| **Never quote the bare 75 % auth cut** | — | forecloses *"is your result just the definition of batching?"* — for that metric it is: the ratio is **1 − 1/b**, invariant to H_f, g_a, encoding and scheme | the most memorable number in the thesis | **FORCED** by F13 |
| **Load-bearing claim = feasibility envelope** | N_max 25 / 32 / **103** | a capability statement that genuinely needs all four axes *plus* the channel model | depends on the channel model's validity, which is validated for throughput only (D3) | **DECLARED** |
| **Report both the compliant and the declared operating point** | costs nothing (identical bytes) | kills the "you picked a loose bound" objection outright | two numbers to explain instead of one | **DECLARED** |

> **Corrected 2026-11-01.** The capacities in this table (100, 213, 103, 35 and 25 / 32 / 103)
> came from one load ceiling, which a registered test showed is not invariant (F50, 2026-10-06).
> Capacities are now simulated per configuration: 35 → 124 drones at 5 % frame loss and
> 27.6 → 97.3 at 3 % (`results/raw/design_ladder.csv`, `results/raw/capacity_97.csv`). The
> 58.68 % saving is now 70.3 % in the frame-linked format. The decisions themselves stand.

#### 3. Model scope — what is deliberately not modelled

| # | Decision | Bought | Gave up | Status |
|---|---|---|---|---|
| **No DCF channel-access delay in D(b)** | tractable closed form | **measured negligible**: +0.046 ms at the reference point, +2.2 ms even at 6.7× saturation load, against 250 ms. Broadcast has no ARQ so it cannot queue — overload degrades *delivery*, not latency | **MEASURED** (C1/D3) |
| **Saturation channel models at a non-saturated point** | Bianchi / Ma & Chen are validated and closed-form | measured to understate usable capacity by **≈2.8×**; U<1 is *sufficient, not necessary*, so every N_max computed that way is a **lower bound**. Comparative ratios unaffected | **MEASURED** (C2/D3) |
| **Single collision domain; no mobility, spatial reuse or hidden terminals** | one clean, validated regime | a real formation gets spatial reuse (helps) and hidden terminals (hurts); bounded by a sweep showing the idealised model is conservative to ≈300–400 m and optimistic by 15.7 % at 500 m | **DECLARED** (C3) |
| **i.i.d. per-frame loss** | closed-form V | real FANET loss is bursty. F11 proved V_D ≤ V_B under *any* correlation, so the **T3 ordering survives**; absolute V still assumes independence | **PARTLY OPEN** (C4) |
| **No sender-side CPU throughput constraint** | simpler optimizer | verified never to bind (worst case 13.9 % of one core; binds at ~360 rec/s vs our 20) | **DECLARED** (C5) |
| **K = 16 delta keyframe interval, unoptimized** | bounded scope | K is a real design variable left on the table; delta's 45 B depends on it | **DECLARED** (B5) |

#### 4. Wire format and cryptography

| # | Decision | Bought | Gave up | Status |
|---|---|---|---|---|
| **H_f = 44 B** | measured from `wire.py` | replaced an unreferenced 40 B assumption | it is *placement-dependent* in reality (A 45→51, D 81); the flat value understates A by 1 B and D by 37 B — **both conservative** | **MEASURED** (B1) |
| **CBOR text keys in the frame header** | readable, standard, deterministic, and self-describing on the wire | ⚠️ **QUANTIFIED 2026-08-28 (F44), and it costs a headline.** 29 of the 44 header bytes are key *names*; the same seven keys as small integers cost 7 B, so an integer-keyed profile gives **H_f = 22 B** and **B/record 94 → 76.5** (→ 66.5 with `src`/`seq` elided). Because T6's bound is `s_max = M − H_f − g_a`, that halving **makes EU868 DR3 feasible** and takes the exclusion from *four* of seven data rates to **three**. The readable format is bought at the price of one excluded data rate | **DECLARED — cost now measured, not asserted** (`placement/wire_profile.py`) |
| **Keeping the frozen text-keyed wire despite F44** | every frozen artifact stays bit-identical; D6 is not reopened; the reported byte cost becomes an **upper bound on an untuned design**, which is the conservative direction | the paper reports a boundary it could move itself, and must say so rather than imply the fourth exclusion is arithmetic | **DECLARED** (D6) |
| **Per-record `src` and `seq`** | independent, self-contained records | ⚠️ **10 B/record — ~14 % of the 72.0 B headline — is redundant** in placement B: the frame already carries `src` and `base_seq`, and every record in a self-batch shares a sender with consecutive sequence numbers. Cancels in the ratios, not in the absolute byte figure, and it inflates `s_min`, one of the three constants deciding DR3 | **ACCEPTED** (M5, D6 freezes the wire) |
| **32 B `prev_hash` per record (802.11)** | independent per-record tamper evidence | ~71 % of a delta record is incompressible hash; its CPU cost (2×2745.5 ns/record) is now charged too (D7) | **DECLARED** (F5) |
| **Per-frame chaining on LoRa only** | b 2→7 at DR5, **3.03×** the sustainable rate | two framings of one ledger; within a LoRa frame tamper-evidence rests on the frame signature rather than independent hashes — equivalent in strength, no longer independent | **DECLARED** (F5) |
| **BLS = 96 B (blspy min-pubkey)** | timings and size are coherent | the 48 B min-sig variant was specified originally; 96 B makes BLS lose the byte game outside multi-signer aggregation | **DECLARED** |
| **Ed25519 over ECDSA** | wins on ARM (259 vs 327 µs verify), the thesis platform | order **flips on x86**; the choice is platform-specific and the auth-byte result is identical either way (both 64 B) | **MEASURED** (D8/F6) |

#### 5. Measurement and reproducibility

| # | Decision | Bought | Gave up | Status |
|---|---|---|---|---|
| **Energy composed from measured parts** | per-op timings and powers are all measured; **validated end-to-end** on four configurations | was ~32 % low; both causes found and fixed (D7 chain hash, D6 composed-pipeline power). **Residual +7.5…+14.3 %, all frame assembly.** Absolute energy is a **lower bound by ~10–14 %** | **MEASURED** (D1/F14) |
| **One `p_cpu_w` for all configurations** | keeps the model **predictive** — a per-config power would mean metering a design before you could model it | measured spread across four configurations is only **3.8 %**, so this holds. The old 0.634 W was wrong for a different reason: it came from *isolated primitives* and understated composed pipelines by 18.2 %. Now **0.749 W** | **MEASURED** (D6) |
| **LoRa arm is analysis-only** | the result is derivable from primary specs alone | **no hardware, no energy column, no measured validation** — must be stated in-chapter | **DECLARED** |
| **NS-3 validates throughput only** | the airtime/contention model is grounded | latency, energy and loss behaviour are **not** validated by simulation; "NS-3-validated" must not imply more | **OPEN** (D3) |
| **10 s NS-3 runs, not 30 s** | ~5000 busy periods/run × 10 seeds; tight CIs | a documented deviation from docs/04 §3 | **DECLARED** |
| **Frozen artifacts + staleness gate** | staleness cannot be committed unnoticed | every deliberate change costs a re-freeze | **DECLARED** |
| **Contiguous batch grids** | no quantized optima | larger sweeps. *Sparse grids caused F3 **and** understated F5 as 2.75× when the true value is 3.03×* | **FORCED** by F3/F5 |

#### 6. The 2026-10-06 revision — the design as one frame

*Numbers here are read from `results/raw/design_ladder.csv`, `e3_codec_loss.csv`,
`exclusion_matrix.csv` and `stream_baselines.csv`; capacities are deliberately not repeated —
quote them from the ladder, with their intervals.*

| # | Decision | Bought | Gave up | Status |
|---|---|---|---|---|
| **A keyframe in every frame (r = 1)** | every frame decodes alone, so V = 1 − p as T3 assumed | **3.0 B/record** in the first format (71.99 → 74.96), 3.5 B/record against r = 16 in the lean one. The saving quoted since July (−58.68 %) becomes −56.98 % for the first format | **FORCED** at ε ≤ p (T3′, F46) |
| **A second, lean frame format beside the frozen first** | the design exists as an object with a sender and a receiver; 43.25 B/record against 74.96 | two formats to explain; the first format's delta rows remain a byte model and say so (`sized_from`) | **DECLARED** (R2) |
| **One chain link per frame in the lean format** | 32 B per record becomes 35 B per frame | inside a frame, continuity rests on the frame signature, not on an independent hash per record — on 802.11 as well as LoRa | ⚠️ **OPEN — Mohamed** (`OPEN_ITEMS` G5) *(Corrected 2026-11-01: G5 was closed on 2026-10-08, Mohamed confirmed it.)* |
| **Batching four records** | fewer bytes and a quarter of the frames | a lost frame takes four records; a record waits up to 80 ms; and **a longer frame is lost more often at one bit error rate** — V = 0.943 where the one-record frame loses 5 % | **DECLARED** — the last cost was not stated before E10's `ber` rows |
| **Capacity simulated per configuration** | a V ≥ 0.95 capacity with a bootstrap interval, instead of one load ceiling that was off by up to 23 % | hours of simulation per change; a rung that was not simulated has **no** such capacity | **MEASURED** (R7, F50) |
| **The airtime line stated as a closed form** | a rule that predicted seven unseen configurations within 3.4 %, and says why a utilisation ceiling could not work | it is a fit: one loss level, one PHY rate, 5–50 frames/s, a simulator; its residuals are ordered by frame rate. It is never quoted as a capacity | **MEASURED** — held-out, pre-registered (F54) |
| **Send time redrawn within every period** | a run samples the channel, not one frozen phase configuration; per-run sd 0.034 → 0.0016 | not the published scenario's default; a real autopilot's jitter is unmeasured (G7). Mean delivery differs by 0.003 between the sources, and the strictly periodic crossings are 1–9 % lower — within the tolerance registered, not zero, and not yet explained *(Corrected 2026-11-01: the 1–9 % difference was withdrawn; it did not replicate on 1 260 fresh runs, F61, and the means agree, 0.0004 ± 0.0009.)* | **DECLARED** — by the rule registered before the runs (F51) |
| **N_max on the mean, at the grid** | the estimator registered in advance, and the LoRa arm's | coarse where the grid is; a per-run reading is stricter | **DECLARED** |
| **A graded exclusion verdict** | "excluded" means a content-independent floor exceeds the limit — arithmetic, not telemetry | the count *eight of twelve* joins five rates excluded by the signature alone with three excluded by header + link + signature + one record (124 B > 115 B); the second kind is conditional on carrying the link on air | **DECLARED** (R4, F47) |
| **Certificates as a second column** | both accountings visible | explicit certificates only; not in any simulated frame | **DECLARED** (R13) |
| **Stream-signing schemes modelled, not implemented** | five classical schemes in one table at this operating point | a saturation bound only, with our primitives in place of the papers' | **DECLARED** (R5) |
| **No typed results** | prose cannot drift from the artifacts, and a sentence that states a verdict is checked against them | LaTeX source is harder to read | **DECLARED** |
| **A shorter paper** | a results paper: the frame, the ladder, the exclusion | the LoRa capacity work and the audit history — the most distinctive material — are in the thesis and the methods paper, not the paper | **DECLARED** (R11, R12) |
| **Real telemetry from public logs** | a check chosen by a rule fixed in advance | nothing below 0.2 s spacing; the mean flatters a fast swarm (fixed wings need up to 13.2 B per delta) | **MEASURED**, limited (F52) |

---

#### The rows an examiner will press hardest

1. ~~**The 250 ms deviation**~~ — **resolved 2026-07-30**: the compliant (50 Hz, 100 ms) point is now
   primary and gives identical bytes. Kept in the list only as the historical entry. It was the only place a
   headline number depended on a choice looser than
   the applicable standard. Answer with the region: the mechanism is deadline-independent, only b
   depends on Λ·D_max, and the compliant point is reported.
2. **`1 − 1/b`** (§2) — answered by refusing to lead with that metric at all.
3. **D(b) has no channel-access delay** (§3) — the freshness constraint that *sets b* omits the
   dominant delay term at high load. Mitigated by reporting U, not by fixing the model.
4. **Energy is 10–14 % low** (§5) — was 32 %, root-caused and fixed; the residual is uncharged
   prototype framing overhead, measured and stated. Absolute values are lower bounds.
5. **A withdrawn theorem** (docs/02, ~~T7~~) — capacity was claimed to exclude at U ≥ 1; the
   validation experiment refuted it the same day. Kept visible, with the lesson recorded.
6. **"Was this design ever built?"** (§6) — until October 2026, no: it was a sum of sizes, and as
   published it missed its own verifiability target. Answer with the lean format, its receiver,
   and E10, which measures V with the codec in the loop.
7. **A batch is a longer frame** (§6) — at one bit error rate the design verifies 0.943 where a
   one-record frame loses 5 %. Stated in the paper; the comparisons are at equal *frame* loss.
8. **Contention is simulated, and the simulated source matters** (§6) — the capacities come from
   ns-3, and strictly periodic senders freeze their phases in it. Answered by the registered
   source study (the mean moves by 0.003, inside the tolerance set in advance) and by saying
   plainly that no radio has measured a capacity. ⚠️ Since 2026-10-09 two radios *have* been
   measured (item 9).
9. **Two radios, and which of their numbers to quote** (F73–F76, 2026-10-09). Three choices
   were made and each costs something.
   * *Quote the pooled 36 windows (1.13 / 0.79 / 0.56 of the model), not the registered session
     alone (1.00 / 0.80 / 0.46).* The registered session is the one that was predicted, and its
     verdict — held, held, failed — is reported as registered. But its top-load figure is the
     lowest of three sessions that should be the same, and quoting it alone overstates the miss.
     Cost: the pooled figure mixes frame burst on and off, on the evidence that it makes no
     difference there — which is an absence of evidence at this sample size, not a proof.
   * *Lead with the saturated result (12.4 % against 11.8 %).* It is the one place where the
     contention is isolated and the one prediction that held cleanly. Cost: it is the regime
     furthest from the operating point, and a reader may take "the rule holds" for more than
     two saturated stations show. The paper says "no capacity was measured" in the same
     paragraph for that reason.
   * *Say the cause of the shortfall has not been shown.* The radio's handling of its own
     queued frames is measurably non-standard and is the candidate the saturated test leaves
     standing. Naming it as the cause would read better and is not established.

   > **Corrected 2026-11-03 (F115, G27).** The saturated test does not isolate the contention:
   > every saturated station holds a queue, so the radio's own-queue rule acts there too. It
   > constrains that rule. Five rules for it, each set from the single sender's spacing, were
   > tested. With frame burst on none fits the saturated result; with it off, the one that does
   > misses the loss below saturation. "The candidate the saturated test leaves standing" is
   > therefore withdrawn. The choice itself, *say the cause has not been shown*, stands and is
   > now better founded.
10. **The prototype's receiver does not keep up with 124 nodes on one core** (F77) — 57. The
    capacity is the channel's; the ceiling in the table is cryptography's. Answered by giving
    the number beside the ceiling, not by quoting only the ceiling.


# Task: next phase of the unified-model work — decisions, the sending-pattern model, capture, LoRa, and the hardware-matched 802.11b arm

You are working in the `fanet-authbc` repository. `CLAUDE.md` is in force: read it first and
follow its read-first order and its Eight Laws. This prompt replaces `CAPTURE_PROMPT.md` and the
open items of `docs/revision/2026-11-18_unified_model_validation.md`; work package D of
`CAPTURE_PROMPT.md` (C5) is done and is not repeated. Where this prompt and `CLAUDE.md` disagree,
stop and ask Mohamed.

Your first reply is a plan only (Law 1): objective, risks, the work packages below with their
acceptance criteria, the order you propose, expected compute and board time, and your questions.
Do not run a simulation, start a hardware session or edit a file before Mohamed approves it.

---

## 0. Mohamed's decisions on the validation report (record these first)

Write each into `docs/OPEN_ITEMS.md` and the report's open-questions section, dated, attributed:

1. **U1 (finite-station, periodic-source loss expression): go ahead**, redefined as work
   packages B and C below.
2. **D4 (hardware-matched 802.11b): no guessed values.** Use the measured contention window
   (F116) and the sessions recorded with frame bursting off. Run the capture margin as a
   bracket: no capture, and ns-3's frame-capture model; report the range. D4 is done after
   work packages D and G (capture), as work package H.
3. **Fragmented units: spread fragments are the design rule,** with the verification wait
   (n − 1)/n of a unit period counted in the freshness budget. Burst sending stays a stated
   limitation. State in the report that a real implementation bursts by default, so pacing is
   an explicit requirement. No further burst modelling in this task.
4. **C7 (LoRa duty cycle): run it** (work package E). **C6 (hidden stations): leave it** as a
   stated, untested limitation.
5. **Branch.** Mohamed merges `p12-unified-model` once CI passes. Start from `main` if it is
   merged, otherwise from `p12-unified-model`. Do not merge anything yourself.

## 1. Hard limits

- Do not edit `paper/`, `thesis/`, frozen result files, or the scenarios that produced them. Add
  options whose default path is bit-identical, or twins, as before.
- **Nothing is fitted.** No prediction may be scored on data seen before it was written. Every
  prediction is committed and tagged before its runs; tolerances are not widened afterwards.
- Hardware sessions only after Mohamed approves a written session plan and is at the boards.
- Commit at green checkpoints. Machine limits from `ns3/README.md` apply.

## 2. Read first

1. `CLAUDE.md`, `docs/OPEN_ITEMS.md` §1, and `docs/revision/2026-11-18_unified_model_validation.md`.
2. The model document, tab "Unified closed-form model", Sections 8 (capture), 9 (scorecard) and
   10 (sending pattern). The equations you need are repeated below.
3. `periodic_model.py` and `capture_check.py`, which Mohamed places in `analysis/`. If either is
   absent, implement from this prompt.
4. In ns-3.48: `phy-entity.cc` (preamble detection, `DropPreambleEvent`, a new arrival during a
   reception), `wifi-phy.cc`, `threshold-preamble-detection-model.cc`,
   `simple-frame-capture-model.cc`, `interference-helper.cc`, the error-rate model the scenario
   uses, `NakagamiPropagationLossModel`.
5. `hw/channel/README.md`, `results/hw/channel/CONTENTION_RESULTS.md`, findings F116 and
   F119–F122, F132, F133, and every record of the observation that "the louder frame often
   survived" on the four radios. If that observation is not written down, say so and ask.

## 3. The model additions under test

**Why.** Both failures of the validation report have one cause: the loss expression (G5) assumes
Poisson frame starts. Telemetry timers are periodic (less clustered than Poisson: the model was
pessimistic, 5–9 % at 802.11b); fragments sent back to back are batched (more clustered: the
model was optimistic). The sending pattern is now an explicit input.

**(G25) — periodic sources with random phase, about 8 or more other stations.** In (G4), scale
the number of co-waiting frames by the mean-backlog ratio of the N·D/D/1 queue to the M/D/1
queue, from the Brownian-bridge tail P(Q > x) ≈ exp(−2x(x/n + 1 − ρ)):

    c = (1 − ρ)·sqrt(n/2)
    R(n, ρ) = 2(1 − ρ)·sqrt(π n / 8)·exp(c²)·erfc(c)
    K_per = R(N − 1, a + γ) · K          (K, a, γ as in G4; G5 otherwise unchanged)

For large c evaluate exp(c²)·erfc(c) by its asymptotic series to avoid overflow.

Test vectors (must be reproduced to the digits shown):

| Quantity | Value |
| --- | --- |
| R(8, 0.678) / R(28, 0.743) / R(120, 0.536) | 0.6263 / 0.7470 / 0.9651 |
| Loss, 802.11b, N = 29, f = 12.5, T_f = 1864 µs: periodic / Poisson | 0.04093 / 0.04752 |
| N_max, 802.11b, 173 B at 12.5 frames/s, ε = 0.05: periodic / Poisson | 30.84 / 29.43 |
| N_max, 802.11b, 146 B at 50 frames/s, ε = 0.05: periodic | 9.89 |
| N_max, 802.11a, 173 B at 12.5 frames/s, ε = 0.05: periodic / Poisson | 121.43 / 120.64 |

802.11b constants: slot 20 µs, DIFS 50 µs, W = 32, δ = 4 µs, T_f = 192 µs + 8(ℓ + 36)/R.

Known limit, stated before any test: against a queue simulation, R is good for 8 or more other
stations and wrong for 1–4 (R 0.30–0.75 against simulated 0.07–0.62). (G25) was checked by its
author against stored ns-3 capacities (802.11b within −1.3 to +1.7 % except −4.0 % at 32 records),
which is not a validation because those values were known.

**(G22)–(G24) — capture.** With q_ij the probability that receiver i decodes sender j's frame
given a collision, and ℓ_ij the link loss with no other sender:

    p_ij = p_c(ν)·(1 − q_ij) + ℓ_ij
    average criterion:      p_c(ν) = ε′,  ε′ = (ε − mean ℓ)/(1 − mean q)
    every-sender criterion: ε_w = min over senders j of (ε − ℓ_j)/(1 − q_j)

The laws are then used with ε′ or ε_w in place of ε. Closed forms for q with one interferer
(threshold θ, path-loss exponent α): Rayleigh, equal mean power 1/(1 + θ) and (1 + θ)^(−(k−1))
for k frames; Rayleigh with path loss, the mean over interferers of 1/(1 + θ(d_ij/d_im)^α);
no fading, the share of interferers with d_im > θ^(1/α)·d_ij. These assume the receiver decodes
whichever frame is stronger by θ; they must be rewritten for ns-3's actual rule (work package D).
Test vectors (event simulation, Rayleigh, equal mean power, ε = 0.05, 802.11a): law with ε′ =
141.0 and 39.6 at θ = 4 dB, 127.9 and 35.9 at θ = 10 dB, for 304 µs at 12.5 frames/s and 268 µs
at 50 frames/s.

## 4. Work packages, in the order to run them

### A — Bookkeeping (no runs)
Section 0 above; then place the two scripts in `analysis/`, add unit tests for every test vector
of Section 3, and confirm they pass.

### B — Register and test (G25) on new cells (ns-3)
1. Cells never simulated before: 802.11b 1 Mb/s and 802.11a 6 Mb/s; at least two frame sizes and
   two frame rates per PHY not used before; crossings expected at 10–40 stations; ε = 0.05 and
   one other target.
2. Register for each cell the (G25) capacity and the Poisson capacity, both from the root of the
   loss expression, ±5 % tolerance for (G25). The Poisson value is reported, not scored.
3. Run with the designated source (jitter of one period), 30 seeds, seven node counts around
   each registered crossing.
4. Report also the measured co-waiting count against R·K, per load, from the instrumented twin.

### C — Finite-station form for 1–4 other stations (derivation, then event simulation)
1. Derive a loss expression for N = 2–5 stations with periodic random-phase sources: count the
   other stations whose frame falls in the same busy period as a binomial, sum over that count,
   keep the three terms of (G5). It must reduce to (G5) as N grows. Write the derivation down.
2. Test it against an event simulation of the access rule with periodic sources (extend the
   author's simulator or write your own), N = 2–5, loads up to the hardware's.
3. **Stop and propose it to Mohamed** with the derivation and the simulation comparison. Do not
   register it against ns-3 or hardware until he agrees.

### D — ns-3's receiver rule and capture curve (no capacity runs)
1. From the source, write down what the PHY does when a second frame arrives during the first
   frame's preamble-detection window, header, and payload, with and without a frame-capture
   model; thresholds and defaults with file and line; which are active in the scenario.
2. Capture curve: two senders, one receiver, signal-to-interference ratio −2 to 20 dB in 1 dB
   steps; both frames starting in the same slot, and the weaker first by 2, 20, 200 µs; with and
   without `SimpleFrameCaptureModel`; at 802.11a 6 Mb/s and 802.11b 1 Mb/s. Register the
   expected shape first.
3. Rewrite the q closed forms for ns-3's rule. Confirm q = 0 in the existing equal-power
   scenario; if not, stop.

### E — C7, LoRa duty cycle (ns-3 LoRaWAN module)
Duty cycle 0.1 %, 1 %, 10 % × 1, 3, 8 channels, two frame lengths each, every node at its
duty-cycle limit. Registered prediction: N_max = 1 + floor(C·ln(1/(1 − ε))/(2d)), independent of
frame length, batch and data rate. If the module's channel model has capture or
spreading-factor orthogonality that the formula omits, state it in the registration and predict
with capture off where the module allows; report both if it does not.

### F — Capacity with capture and geometry (ns-3)
1. Cells C and D at 802.11a 6 Mb/s and 802.11b 1 Mb/s; nodes uniform in a disc; path-loss
   exponent 2 and 3; with and without Nakagami m = 1 fading; the receiver rule of D.
2. Choose the radius so that every pair is within carrier sense and ℓ_ij < 0.1 %; verify both
   before any capacity run. If no radius satisfies both, stop.
3. Log delivery per (sender, receiver) pair. Register q_ij, ℓ_ij, ε′, ε_w and the capacities from
   (G23) and (G24), with (G25) applied, from the placement seeds that the runs will use. Then run.
4. One configuration with a deliberate outlier at the edge of carrier sense; report its own
   verifiability against (G24).

### G — Capture on the hardware
1. From existing logs only: what each receiver recorded (per-sender sequence numbers,
   timestamps, RSSI). Estimate capture events from frames lost at some receivers but not others,
   beyond what single-sender link loss explains. This is a lower bound needing no model.
2. Write a controlled-power session plan: two senders saturated, one sender's transmit power
   stepped 0, 3, 6, 10, 15 dB down (check the chip honours fixed tx power), positions fixed and
   recorded, RSSI of each sender alone. Predictions from the ns-3 curve of D. **Stop for
   approval.** After the session, report q against power difference and θ, per pair.
3. Keep 2.4 GHz 802.11b and 5 GHz channel 36 results apart.

### H — D4, the hardware-matched 802.11b configuration
1. Document from live objects every parameter, each with its source (finding, file) or marked
   unknown. Contention window from F116; frame bursting off; capture margin as the bracket of
   decision 2, refined by G if G has run.
2. Reproduce every hardware contention session at the same station count, frame size and
   per-station rate. One table per session: hardware, ns-3, Poisson model, (G25), and the
   finite-station form of C if Mohamed has accepted it.
3. Where hardware and ns-3 disagree, identify which parameter accounts for it, with evidence.

## 5. Method

- Register, then run; §Validate-Results before any number is recorded; raw per-run CSVs with
  config hash and environment headers; summaries by script, nothing typed.
- Every new number is reported beside its Poisson-model and capture-free value.
- Report each failure with its side (safe or unsafe), its evidence, and what it means for the model.

## 6. Deliverables

1. Unit tests and scripts (A); prediction files, runs and summaries (B, E, F, H); the derivation
   and simulation comparison (C); the receiver-rule audit and capture curve (D); the hardware
   analysis and session plan (G).
2. One report, `docs/revision/<date>_sending_pattern_and_capture.md`, leading with:
   (a) a scorecard of every registered claim, held or failed, with its side;
   (b) (G25) against ns-3 on the new cells, beside the Poisson model;
   (c) q from closed form, ns-3 and hardware, side by side;
   (d) one table per hardware session: hardware, ns-3, Poisson, (G25), finite-station form.
   Then failures, then open questions. Written for a reader who has not seen this prompt.
3. A §Handoff and the status board in `CLAUDE.md`.

## 7. Stop and ask Mohamed when

- a registered prediction fails and the cause is not a bug you can show;
- the finite-station form (C) is ready, before any registration;
- ns-3's receiver behaves differently from its source as you read it, or the equal-power
  scenario shows capture;
- no radius gives one collision domain with negligible link loss;
- a hardware session is needed, or a hardware parameter is unmeasured and unknown;
- the LoRa module cannot run the duty-cycle limit as specified;
- anything requires editing a frozen file, the paper or the thesis.

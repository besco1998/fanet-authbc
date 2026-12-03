# Task: measure capture in ns-3 and on the hardware, and test the capture extension of the model

You are working in the `fanet-authbc` repository. `CLAUDE.md` is in force: read it first and
follow its read-first order and its Eight Laws. This prompt adds a task; it removes none of those
rules. Where this prompt and `CLAUDE.md` disagree, stop and ask Mohamed.

Your first reply is a plan only (Law 1): objective, risks, steps with acceptance criteria,
expected compute and board time, and your questions. Do not run a simulation, start a hardware
session or edit a file before Mohamed approves the plan.

This task follows `NS3_VALIDATION_PROMPT.md`. Finish or park its open items first, and do not
reopen its registered results.

---

## 1. Objective

Until now the model and the ns-3 scenario assume that when two frames overlap, both are lost.
On the four hardware radios the stronger frame often survived. This task:

1. finds out exactly when ns-3's receiver decodes a frame that overlapped another;
2. measures the capture probability q on the hardware, per sender–receiver pair;
3. tests the capture extension of the model (below) against ns-3 runs with geometry, under two
   criteria: average delivery, and every sender meeting the target;
4. reports worst-sender verifiability next to every capacity claim that capture changes;
5. resolves C5 of the previous task (best batch under bit errors), which cannot run as specified
   (work package D).

The capture-free results stay as they are. They become the stated lower bound (q = 0), not a
mistake to correct.

## 2. Hard limits

- Do not edit `paper/`, `thesis/`, frozen result files, or the scenarios that produced them. Add
  options whose default path is bit-identical, or twins, as before.
- Nothing is fitted. q comes from a stated receiver rule and a stated geometry, or from a
  measurement made before the capacity runs it is used to predict.
- Hardware sessions only after Mohamed approves a written session plan and is at the boards.
- Work on a new branch from the branch the previous task ended on. Commit at green checkpoints.

## 3. Read first

1. `CLAUDE.md`, `docs/OPEN_ITEMS.md` §1, and the report of the previous task.
2. The model document, tab "Unified closed-form model", Section 8 (capture). Its equations are
   repeated in Section 4 of this prompt.
3. In ns-3.48: `src/wifi/model/phy-entity.cc` (`StartReceivePreamble`,
   `StartPreambleDetectionPeriod`, `EndPreambleDetectionPeriod`, `DropPreambleEvent`, and the
   handling of a new arrival while a reception is in progress), `wifi-phy.cc`,
   `threshold-preamble-detection-model.cc`, `simple-frame-capture-model.cc`,
   `interference-helper.cc`, `nist-error-rate-model.cc` or whichever error model the scenario
   uses, and `NakagamiPropagationLossModel`.
4. `ns3/authbc-links.cc` (options `radiusM`, `pathLossExp`, `perNode`, `traceLinks`).
5. `hw/channel/README.md`, `results/hw/channel/CONTENTION_RESULTS.md`, and every record where
   the observation "the louder frame often survived" was made. Find it and cite it; if it is not
   written down anywhere, say so and ask Mohamed where it came from.

## 4. The model under test

Collision probability p_c(ν) is the existing loss expression (G5). With q_ij the probability
that receiver i decodes sender j's frame given that it collided, and ℓ_ij the loss on that link
with no other sender:

    p_ij = p_c(ν)·(1 − q_ij) + ℓ_ij                                   (G22)

Average criterion: capacity where p_c(ν) = ε′ with ε′ = (ε − mean ℓ)/(1 − mean q).   (G23)
Every-sender criterion: ε_w = min over senders j of (ε − ℓ_j)/(1 − q_j), with q_j and ℓ_j
averaged over sender j's receivers.                                    (G24)
The two-constant law (G6)–(G9) is then used with ε′ or ε_w in place of ε.

Closed forms for q with one interferer (threshold θ, path-loss exponent α):
- Rayleigh, equal mean power: q = 1/(1 + θ); k overlapping frames: (1 + θ)^(−(k−1)).
- Rayleigh with path loss: q_ij = mean over interferers m of 1/(1 + θ·(d_ij/d_im)^α).
- No fading: q_ij = fraction of interferers m with d_im > θ^(1/α)·d_ij.

These assume the receiver decodes whichever frame is stronger by θ. A receiver that cannot
re-synchronise decodes only a stronger frame that arrived first. Section 5 establishes which
rule ns-3 follows; the closed forms must be rewritten for that rule before they are used.

**Test vectors** (from the author's event simulation, rule A of the previous prompt, Rayleigh,
equal mean power, ε = 0.05, 802.11a constants):

| θ (dB) | q | Frame airtime, rate | Simulated N_max | Law with ε′ |
| --- | --- | --- | --- | --- |
| 4 | 0.285 | 304 µs, 12.5 frames/s | 142.5 | 141.0 |
| 4 | 0.285 | 268 µs, 50 frames/s | 40.8 | 39.6 |
| 10 | 0.091 | 304 µs, 12.5 frames/s | 129.6 | 127.9 |
| 10 | 0.091 | 268 µs, 50 frames/s | 37.0 | 35.9 |

Your implementation must reproduce the "Law with ε′" column to one decimal. The author's
simulator is `analysis/closed_form_model.py` plus `capture_check.py` if Mohamed has added them;
otherwise implement from the description above.

## 5. Work package A — ns-3's receiver rule (no capacity runs yet)

1. From the source, write down step by step what the PHY does when a second frame arrives:
   (a) during the first frame's preamble-detection window, (b) during its header, (c) during
   its payload; for each, with and without a frame-capture model installed. State the
   thresholds and their defaults (preamble detection minimum SNR and SINR, the frame-capture
   margin, the CCA thresholds) with file and line.
2. State which of these are active in the existing scenario, from the live objects. If no
   frame-capture model is installed, say so.
3. **Capture curve.** A minimal scenario: two senders and one receiver, sender powers set so
   that the signal-to-interference ratio at the receiver is fixed, from −2 to 20 dB in 1 dB
   steps. Make both frames start (i) in the same slot and (ii) with the weaker one first by
   a set offset (2 µs, 20 µs, 200 µs). Measure the probability that each frame is decoded.
   Run with and without `SimpleFrameCaptureModel`, at 802.11a 6 Mb/s and 802.11b 1 Mb/s, at
   the scenario's frame sizes. Register the expected shape (a step near the threshold for
   same-start frames; arrival order deciding the late-stronger case) before running.
4. From the curve, write ns-3's q as a function of the power ratio and the arrival order,
   and the closed forms of Section 4 rewritten for it. That is the receiver rule every later
   prediction uses.
5. Check the existing equal-power scenario under this rule: q must be 0 there, consistent with
   the retracted capture explanation (0 % capture in the PHY trace). If it is not 0, stop.

## 6. Work package B — capacity with geometry in ns-3

1. Configurations: cells C (146 B, 50 frames/s) and D (173 B, 12.5 frames/s), at 802.11a 6 Mb/s
   and 802.11b 1 Mb/s. Nodes uniform in a disc (`radiusM`), path-loss exponent 2 and 3, with
   and without Nakagami m = 1 fading. One frame-capture setting per run, chosen in A.
2. Choose the radius so that every pair is inside carrier-sense range (one collision domain:
   no hidden stations) and link loss ℓ_ij is below 0.1 %. Verify both with single-sender runs
   and a carrier-sense check before any capacity run. If no radius satisfies both, report it.
3. Log delivery per (sender, receiver) pair. Add this as an option if the scenario lacks it.
4. **Register before running:** for each configuration, q_ij, ℓ_ij, ε′, ε_w, and the capacities
   from (G23) and (G24), computed from the node positions and the receiver rule of A. Use the
   same placement seeds in prediction and run.
5. Run: 30 seeds, seven node counts around each registered crossing, 20 s, the designated
   traffic source. Score both criteria. Report the ratio between cells D and C as well.
6. Repeat one configuration with a deliberate outlier: one node placed at the edge of carrier
   sense. Report its own verifiability against (G24).

Tolerances as in the previous prompt: ±5 % on capacity for the law where T_f ≥ 2τ0.

## 7. Work package C — capture on the hardware

1. **Existing data first.** For every contention session on file, check what was logged per
   receiver: per-sender sequence numbers, timestamps, RSSI. Without a monitor-mode capture of
   the air, overlaps cannot be observed directly; say which inferences the logs allow.
2. **Inference from receiver sets.** Without capture, a collided frame is lost at every
   receiver; with capture, at some. From sessions with three or more receivers, estimate how
   many frames were lost at some receivers but not others, beyond what independent link loss
   (measured with one sender) explains. This gives a lower bound on capture events without
   using the model.
3. **Controlled-power session (proposal for Mohamed).** Two senders saturated, one or more
   receivers, transmit power of one sender stepped (for example 0, 3, 6, 10, 15 dB below the
   other, via the driver's fixed tx-power setting; check that the chip honours it), positions
   fixed and recorded. Measure each sender's delivery at each receiver and the RSSI of each
   sender alone. Derive q against power difference, and the threshold θ. Compare with the
   ns-3 curve of A. Write the session plan with predictions, and stop for approval.
4. Report q per sender–receiver pair where the data allow, with the method that produced each
   value, and mark every value that depends on the collision model as model-dependent.
5. Note the hardware's channel band and PHY (2.4 GHz, 802.11b 1 Mb/s for the recent campaign;
   5 GHz channel 36 for the earlier one) next to each value. Do not mix them.

## 8. Work package D — C5 (best batch under bit errors), respecified

This replaces the specification of C5 in `NS3_VALIDATION_PROMPT.md`. Do it before work
packages B and C, since it needs no capture.

### 8.1 What the probe found, recorded as a finding

`results/raw/c5_noise_probe.csv` shows that in the published configuration (802.11a 6 Mb/s,
preamble detection 4 dB / −82 dBm, constant received power, no fading) there is no bit-error
region: at −81.9 dBm and above a 173 B or 425 B frame has zero bit errors, and at −82.0 dBm and
below every frame is lost to failed preamble detection. Write this up as its own finding, with
the probe, the thresholds from the source, and the reason: at 6 Mb/s the decoding threshold sits
below the detection floor, so with constant power a frame is either perfect or never received.

Consequence for the model, to be stated in the report: rule R5 (an interior best batch) needs a
range of received power in which loss grows with frame length. With constant power at 6 Mb/s,
ns-3 has no such range. The batch is then bounded only by the deadline and the payload, and R5
does not apply. This is a statement about the conditions of R5, not a failure of it.

### 8.2 Run C5 in two settings

Both are needed: D1 tests R5 in the simplest channel ns-3 offers; D2 is the setting that
resembles the hardware, where the W3a campaign measured loss that depends on frame length at
802.11b 1 Mb/s.

**D1 — 48 Mb/s, constant power.**
- Keep ns-3's published detection model. Set the rate to 48 Mb/s for every frame, and the
  received power by a pilot so that the 173 B frame loses about 3 % to noise alone.
- 200 records per second, so that swarms stay below about 250 stations. Batch sizes
  b = 1, 2, 4, 8, 16, 32.
- At 48 Mb/s the frames are 56–100 µs on air, below 2τ0 (196 µs). Predict with the root of
  (G5), not the two-constant law.

**D2 — 6 Mb/s, per-frame fading.**
- Keep the published PHY and detection model unchanged. Add Nakagami m = 1 fading (one draw
  per frame per link), and set the mean received power by a pilot so that the 173 B frame
  loses about 3 % in total.
- The loss then has two parts: frames whose preamble is not detected (independent of length),
  and detected frames lost to bit errors (growing with length). Measure both separately.
- Fading also makes capture possible in collisions. Use the receiver rule established in work
  package A, and report how many collided frames were captured. If A is not finished, run D2
  with capture disabled, if ns-3 allows it, and say so.
- Same record rate and batch sizes as D1, unless the pilot shows swarms above about 250
  stations; then lower the record rate and state why.

### 8.3 Registration (before any D1 or D2 capacity run)

1. From ns-3's own error-rate model (the one the scenario uses; name it with file and line),
   compute the frame loss to noise, PER(ℓ), at the pilot's power for every frame length in the
   sweep. For D2, average over the fading distribution, and split the result into detection
   failure and bit-error loss.
2. Per batch size, the collision budget is ε_c(b) = 1 − (1 − ε)/(1 − PER(ℓ(b))). The
   predicted capacity is the root of p_c(ν) = ε_c(b), with ν = (N − 1)·Λ/b.
3. Register the capacity for each b, the predicted best batch, and the capacity there. As a
   cross-check, also register the closed form (G19), defined below, and state how far it is
   from the numerical optimum before any run.

   (G19) comes from writing capacity as N − 1 = Β(b)·b / (Λ(Φ + Ψb)) with a budget that falls
   linearly in the batch, Β(b) = Β₀ − e₁·b. Setting the derivative to zero:

       b_opt = β·[ sqrt(1 + Β₀/(e₁·β)) − 1 ],   β = Φ/Ψ                (G19)

   Its inputs, all computed, none fitted:
   - Φ = Φ_T + τ̂ and Ψ = Ψ_T, where T_f(b) = Φ_T + Ψ_T·b is the secant of the frame airtime
     between b = 1 and b = 32 (airtime is a staircase in OFDM symbols), and τ̂ = τ0/κ − δ at ε.
   - Β(ε) = ρ*(ε)/κ(ε), κ = 1 − ε/2, from (G6).
   - s = per-record slope of the loss to noise, [PER(ℓ(2)) − PER(ℓ(1))]·1, from step 1.
   - Β₀ = Β(ε_c(0)), with ε_c(0) = 1 − (1 − ε)/(1 − PER₀) and PER₀ = PER(ℓ(1)) − s.
   - e₁ = (1 − ε)·s·dΒ/dε, with dΒ/dε evaluated at ε by a central difference (step 10⁻⁴).
   Λ cancels and does not enter b_opt. (G19) holds τ̂ fixed at its value at ε and linearises
   the budget; both are approximations, which is why it is a cross-check, not the prediction.
4. State what counts as failure: the measured best batch differs from the registered one by
   more than one step of the sweep, or capacity at the best batch differs by more than 5 %.

### 8.4 Hardware link

At 802.11b 1 Mb/s the W3a campaign measured loss growing with frame length (a ratio of 2.0
against the bit-error model). After D2, compute the best batch the model predicts for the
hardware's measured loss against length, and report it as a prediction for a future hardware
session. Do not schedule the session.

## 9. Method

- Register, then run. Prediction files committed and tagged before their runs; tolerances not
  widened afterwards. A failed prediction is reported with its evidence.
- §Validate-Results before any number is recorded; raw per-run CSVs with config hash and
  environment headers; summaries produced by scripts.
- Keep the capture-free arm as it is and report every new number beside its capture-free value.

## 10. Deliverables

1. `docs/audits/<date>_ns3_receiver_rule.md`: the receiver rule with source lines, and the
   capture curve.
2. Prediction files, runs and summaries for B; the hardware analysis and session plan for C.
3. One report, `docs/revision/<date>_capture_validation.md`, leading with three tables:
   (a) q from closed form, ns-3 and hardware, side by side, with method; (b) capacity under
   (G23) and (G24) against ns-3, with the capture-free value beside each; (c) worst-sender
   verifiability per configuration. Then failures and open questions.
   The C5 results (D1, D2, the probe finding) go in their own section of the previous task's
   validation report, not in this one.
4. A §Handoff and the status board in `CLAUDE.md`.

## 11. Stop and ask Mohamed when

- ns-3's receiver behaves differently from its source as you read it;
- the equal-power scenario shows any capture;
- no radius gives one collision domain with negligible link loss;
- a hardware session is needed, or the source of the hardware capture observation cannot be found;
- a registered prediction fails and the cause is not a bug you can show;
- the C5 pilot cannot reach about 3 % noise loss for the 173 B frame in D1 or D2;
- ns-3's error-rate model gives no length dependence at the pilot's power in D2 either;
- anything requires editing a frozen file, the paper or the thesis.
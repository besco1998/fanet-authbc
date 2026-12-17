# Review of every equation and proof in the paper and the thesis (2026-12-17)

Mohamed asked: check every law and every proof, say what is missing or wrong, and start
correcting the paper and the thesis. Sources read: `paper/main.tex` (Section 3.3 constraints,
Section 6 the capacity model, Appendix B "The capacity model in full") and the thesis
(ch. 4 T1–T6, freshness, window, margin, design map; ch. 8 `sec:line`, `sec:why`,
`sec:closed-form`; ch. 3 header; ch. 7 bit-error loss; ch. 10 exclusion; ch. 12 RQ2).

**Method.** Every derivation was redone by hand; the algebra was checked symbolically (sympy) and
the model was re-implemented from the paper's text alone, without the repository's code, and
solved for the four capacities the paper prints.

## 1. What was verified and holds

| Item | Check | Result |
|---|---|---|
| Eq. (bytes), (fresh), (cpu), (excl) | by hand | correct |
| Eq. (v) `V(r,p)` | by hand; T3′ bursty form (simple Gilbert channel, a = p̄/(B(1−p̄))) | correct |
| T1, T2 (amplification A = M/(M−H_f−g_a)), worked examples (1392/45, 48.6 B, 1.078, 232.0, 278.4, 22.3) | by hand | correct |
| T3c (correlated loss: joint ≤ marginal) | by hand | correct |
| T6 and its four tiers; floor 16 + 35 + 64 + 9 = 124 B | by hand | correct |
| Peak age under loss `P/(1−p) + T_air + W_q` | geometric number of periods | correct |
| Lemma 1 (fresh uniform counter equals any independent counter in {0..W−1} w.p. 1/W) | by hand | correct |
| Lemma 2: `ρ/(2(1−ρ))` waiting + as many arriving, `K = ρ/(1−ρ)` | M/D/1 conditioned on busy (sympy) | correct |
| `K̄ = a(1+γ+2η)/(1−γ−a)` from `E[J] = 1+η+γE[J]+K̄/2`, `K̄ = a(2E[J]−1)` | sympy | correct |
| Geometric average of `1−(1−1/W)^k` = `K̄/(W+K̄)` | sympy | exact |
| `R(n,ρ)`: mean of the Brownian-bridge tail `exp(−2x²/n − 2x(1−ρ))` × `2(1−ρ)` | numerical integral, n = 10, 40, 120 | equal to 6 digits; R → 1 as n → ∞ |
| Corollary 1 slope `ρ/(W(1−ρ))` at ρ = 0.53 | by hand | 0.0705 ≈ 0.071 |
| Capacities of Eq. (loss)+(periodic) | independent re-implementation | 34.3 / 121.4 / 83.5 / 300.9, **identical** to the paper |
| Fixed cost of one frame, 173 µs | 20 + 34 + 67.5 + 48 + 3.7 | correct |
| Clock drift 144 ms/h, 75 min hold, 66 ms margin, 4.7 SD | by hand | consistent |

No printed number was found wrong.

## 2. What was wrong (corrected on this branch)

1. **Corollary 1 called the airtime law a tangent. It is a secant.** With the slope frozen at the
   crossing's occupancy, Eq. (line) is the line through the origin and the 5 % crossing of the
   closed form. At the 18 crossings the closed form rises 2.3–3.0 times as steeply as the line
   (`tangentRatio`, generated). Corrected in paper §6.6 and App. B, thesis ch. 8.
2. **"ε ≤ p admits r = 1 only" and "n_max = 1 if ε ≤ p" are wrong for ε < p** (then nothing is
   admitted, n_max = 0). They are right only at p = ε. Paper §3.3, thesis T3, T3′'s corollary,
   ch. 10, ch. 12 corrected.
3. **The window equation of the thesis (eq:window) contained b/Λ**, but the rule is applied to a
   frame's *newest* record (paper App. "Delayed frames"; honest age 3.75 ms), which has not waited
   for the batch to fill. Removed; σ_clk renamed e_clk (σ is the slot time) and defined.
4. **T2a's boundary**: "<" should be "≤" (at equality the two bounds are equal), and the derivative
   A holds for the relaxed (continuous) batch only. Corrected; the low-rate boundary with the
   design's b = 4 (26.8 B) added.
5. **T4's "radio side ≈ P_r·75 µs"** did not match the worked example (53 µs at b = 4). Now
   "53 µs at b = 4, towards 85 µs as b grows".
6. **A4 said W = 16** while the model is also scored at 802.11b (W = 32). Now W = CW_min + 1.

## 3. What was missing (added on this branch)

1. **Proposition 1 had no proof line.** Added: the tie and window events are disjoint to first
   order (Lemma 3 now says why: two counters that expire in the same slot start together and
   are ties; the uniform-rate window term counts the others).
2. **Lemma 2 assumed Poisson arrivals (M/D/1) while A5 says periodic.** Added assumption A8
   (Poisson approximation of the other stations' starts), referenced by Lemma 2, Proposition 1
   and Eq. (loss); Eq. (periodic) is the correction for it.
3. **Two of the three terms of Eq. (loss) were not derived** although the text said the appendix
   derives it: the inter-frame-space term γ(2a/W + γ) and the factor (1 + a) of the window term.
   Both derivations (from `docs/revision/unified_closed_form_model.md`) are now in App. B and
   ch. 8, with the statement that the (1 + a) half was identified beside one simulated
   configuration.
4. **The geometric law of the number of co-waiting frames** was used silently; it is now stated
   as an assumption of the expression, not a result.
5. **The double reading of `a`** (probability the medium is busy; mean arrivals per busy period)
   is now stated (equal to the order kept).
6. **Eq. (periodic) had no source.** Roberts & Virtamo, IEEE Trans. Commun. 39(2), 1991
   (n·D/D/1 queue) is now cited (checked against Crossref by `verify_citations.py`); what R is
   the ratio *to* (its many-sender limit, the M/D/1 busy-conditioned wait) is now stated.
7. **DSSS δ.** A7 now says that at 802.11b δ = 4 µs is the simulator's value; the standard allows
   up to 15 µs. Sensitivity (model, 802.11b 1 Mb/s, 50 rec/s, 100 ms): δ = 4 / 10 / 15 µs gives
   9.89 / 9.42 / 9.02 and 30.84 / 29.60 / 28.55 nodes, ratio 3.117 / 3.143 / 3.165. The capacities
   move up to −9 %, the ratio +1.5 %. (Desk computation, not registered.)
8. **Notation clashes**, each fixed: `L` was both the chain link (bytes) and the loss probability
   (loss now `p`, as in the notation table); `a` was both the busy probability and the fitted
   slope (slope now `α`); `c` was both the law's constant and the erfc argument (now `z`); `M`
   was both the maximum payload and a count of busy periods (now `J`).

## 4. Consequences that need Mohamed

* **Recommendation (5) (ε ≥ p + 0.02) conflicts with the claim that r = 1 is forced.** At p = 3 %,
  ε = 5 %, a key record every second frame meets V ≥ 0.95 (r = 2 admitted to p ≤ 3.37 %), and
  two-frame signed units are admitted at p ≤ 2.53 %. The paper now says so where the constraint
  is stated. Whether recommendation (1) should then offer r = 2, and how the LoRa exclusion's
  condition (iv) is framed for a link with margin, are his decisions.
* **The airtime law** is now described honestly as a secant; whether to keep the name "rule of
  thumb / airtime capacity law" in the title-level framing is his.
* **DSSS δ: decided by Mohamed (2026-12-17): report it as a sensitivity at 4, 10 and 15 µs**;
  registered results stay as scored. Done: paper Appendix B "The Detection Time at 802.11b" and
  table `tab:dsss-delta`; thesis ch. 8, same table. Macros `ds*` from `dsss_detection_sensitivity()`.

## 5. Items from the full synthesis of 2026-12-17 (Mohamed's VS Code session), checked and applied

Each was checked against the repository before it was applied.

1. **The closed form "failed on three radios, 43–46 % below" named the wrong form.** The macro is
   from V1a's `finite` column: the finite-station form, the one registered. Eqs. (6)–(7), recorded
   beside it, were 21–27 % below; ns-3 with the standard's rule 35–39 % below (V1a CSV, recomputed).
   Fixed in paper §1, §7 "The Closed Form on Radios" and thesis §9; new macros `vaEqBelow*`,
   `vaNsBelow*`. The finite-station form is now printed (paper Appendix B `eq:finite`, thesis ch. 8).
2. **R is the heavy-traffic bridge, not the full one.** Checked: R_printed(8, 0.678) = 0.6263 =
   the full bridge (drift (1 − ρ)/ρ) at ρ²n senders; the full bridge gives 0.744; the exact queue's
   arrival-seen wait ratio 0.517 (my Lindley simulation, 20 000 phase draws; the synthesis 0.512).
   My first wording (this morning) printed the heavy-traffic tail as if it were the bridge's; both
   documents now say which form is used and that R lies between the exact backlog and arrival-wait
   ratios, a modelling choice fixed before its registration.
3. **Four boards are not N nodes.** W1b's ns-3 ratio with N stations is 3.195 against the
   four-board model's 3.304 (`results/raw/w1b.csv`). Stated in paper §8.1 and thesis §9 (macros
   `hwNstaRatio`, `hwEmulGapPct`), with what the hardware therefore tests. The synthesis's claim that
   both designs cross at the same occupancy was not checked and is not printed.
4. **HS2's 13 points** are 9 from HS2's two runs and 4 from session 5's own windows, band 0.3–1.4×,
   which cannot separate the measured shortfall from none (`predictions/HS2.md`). Stated in both
   (macros `hsTwoOwn`, `hsTwoFromFive`, `hsTwoBandLo/Hi`).
5. **Decision table, Λ·D_max ≤ 1:** now "per record; no batch; on peak age, none", with the footnote
   giving the 10 Hz / 100 ms V2X reading.

## 6. Not changed

No result, registration or artifact. `numbers.tex` gains generated macros only; every existing
macro is unchanged.

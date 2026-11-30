# U-CMP — the unified model against published broadcast-DCF models, on the same stored ns-3 cells

*Registered 2026-11-30, before any error against ns-3 was computed for a comparator; the time is
the commit's. Work package A of Mohamed's brief `MODEL_IMPROVEMENTS_PROMPT.md` (plan approved
2026-11-30). Tag `prereg-UCMP`.*

## Why

To test, on the same ns-3 capacities, whether the unified model is more accurate and simpler
than published broadcast-DCF models. Mohamed (2026-11-30): the claim is worded "on these cells,
compared with HVS", not as a claim about the literature in general.

## The comparators and what was reproduced (`analysis/comparators/`, `results/raw/ucmp_reproduction.csv`)

Each comparator had to reproduce at least one published number within the paper's precision or
2 % before it may be scored. Read-offs from figures were written into the modules before any
value was computed.

| model | published point | result | scored |
|---|---|---|---|
| Ma & Chen 2008 (TVT 57(6)) | Table IV, Model I, 8 rows | **reproduced**, all within 0.12 % | **no**: saturated, no frame-rate input, so no loss-target capacity |
| HVS: Hassan, Vu & Sakurai 2011 (TVT 60(8)) | Fig. 5, analysis curves, 8 read-offs | **reproduced**, \|ΔPDR\| ≤ 0.0015 (criterion 0.002) | **yes** |
| MCR: Ma, Chen & Refai 2009 (EURASIP JWCN) | Fig. 4, theory curves, 12 read-offs | **not reproduced**: −35 … +12 % with Step 5 as printed; −6 … +13 % with Step 5 read as each class's own M/G/1 queue (an interpretation, not the paper) | **no** (Mohamed, 2026-11-30) |
| SEP: Sepulcre et al. 2022 (TVT 71(1)) | Tables IV–V, CBR column, 10 rows | **not reproduced**: with inputs fixed from its cited sources, 0.5–0.6 of the printed values; with the authors' own published code (github.com/msepulcre/IEEE802.11p-model), −0.1 … +23.9 %, 2 of 10 rows within 2 % | **no** (Mohamed's rule: the authors' inputs are taken only if their code reproduces their table) |

* **Inputs the papers omit.** HVS: the MAC header (28 B assumed) and DIFS (SIFS + 2σ assumed) —
  they affect only the reproduction check; scoring uses our scenario's 36 B overhead, airtimes
  and DIFS. MCR: the MAC part of L_H (28 B assumed) and the carrier-sense range l_cs (R assumed).
* **Two apparent misprints in Ma & Chen 2008**, found by reproducing Table IV: the closed form on
  the last line of eq. (19) does not equal the series above it (the table is the series), and the
  rows labelled W0 = 64 are W0 = 128. No erratum was found (web search; IEEE Xplore was not
  reachable from the cloud container).

## Adaptations to our scenario (every one, with its reason; nothing tuned)

One collision domain of N stations at one point, equal power, broadcast with no retry, a constant
window, our PHY constants and airtimes (36 B of LLC + MAC header + FCS), propagation delay 0.
Capacity is the real N at which the model's loss equals ε (`comparators/common.capacity`), the
crossing rule of the unified model's root.

**HVS**

| item | published | ours | reason |
|---|---|---|---|
| stations in range | N_tr = 1 + 2βR (Poisson highway) | N (all at one point) | our scenario is one collision domain of N stations |
| hidden terminals | N_ph = 2βR, eqs. (7)–(10) | N_ph = 0 | every station senses every other; no hidden station exists |
| T | t_data + DIFS at 802.11p 10 MHz | our airtime T_f + our DIFS | our PHY (802.11a 6 Mb/s or 802.11b 1 Mb/s) and our frames |
| σ, W | 16 µs, 16 | our slot and window (9 µs/16 or 20 µs/32) | our PHY constants |
| arrivals | Poisson at λ | Poisson at f (unchanged) | kept as published; our senders are periodic, and that gap is part of the result |

**MCR (reported, not scored)**

| item | published | ours | reason |
|---|---|---|---|
| classes | emergency (W0) + routine (W0..Wm−1) | one class, K ~ U[0, W − 1] | our stations send one kind of frame with a constant window W |
| stations sensed | Poisson count, mean N_cs = 2βl_cs: 1 − e^(−N_cs τ) | exactly N − 1 others: 1 − (1 − τ)^(N−1) | a fixed N in one collision domain; the binomial is the same event, fixed count |
| hidden terminals | N_ph = 2βR, T_vuln | none | every station senses every other |
| bit errors, link breaking | p_e from p_ber, p_lb from mobility | 0, 0 | ns-3 cells at one point, static, error-free below the detection floor |
| T_b, T' | (L_H + E[P])/R_d; T_b + DIFS + σ + δ | our airtime T_f; T_f + DIFS + σ | our PHY and frames; propagation delay 0 (all nodes at one point) |
| arrivals | Poisson | Poisson at f (unchanged) | kept as published; our senders are periodic, and that gap is part of the result |

**SEP (reported, not scored)**

| item | published | ours | reason |
|---|---|---|---|
| propagation | Winner+ B1 + log-normal shadowing, PSR(d) | PSR = 1, R_PSR = 1 | all stations at one point with equal power: every one senses every other |
| hidden-terminal terms | eqs. (18), (28) | 0 | PSR = 1 makes 1 − PSR = 0 |
| concurrent transmission at the receiver | lost only if the interferer is nearer (RXB) or its SINR suffices (COL) | always lost | equal power: no capture (our A2; ns-3 needs 4 dB, F135) |
| PRO, SEN errors | FER(SNR), sensing | 0 | ns-3 cells are error-free above the detection floor |
| CBR_u | λT Σ PSR(j/β) | (N − 1)·f·T_f | N − 1 others, each sensed; T_f our airtime |
| τ | aSlotTime = 13 µs (802.11p) | our slot (9 µs or 20 µs) | our PHY constants |
| CBR regression (35) | fitted by the authors to their Veins runs | used as published | the paper recommends it for high load; not refitted (nothing is tuned) |
| domain of (35) | fitted on CBR_u up to about 1 (Fig. 3) | loss = 1 past the parabola's vertex CBR_u = −p2/(2p1) = 1.84 | beyond it (35) falls with load; the crossings found all lie well below it |


## What each model needs (the brief's second table)

| model | form | inputs | periodic senders |
|---|---|---|---|
| ours_root_g25 | root of (G5) with (G25); a fixed point in p, bisection in N | N, f, T_f, ε, W, σ, DIFS, δ (8) | yes, (G25) |
| ours_g9 | explicit closed form, (G9) | N_max from f, T_f, ε, W, σ, DIFS, δ (7) | no (Poisson); the periodic gain enters only through the root |
| ours_root_poisson | root of (G5); a fixed point in p, bisection in N | N, f, T_f, ε, W, σ, DIFS, δ (8) | no |
| hvs | fixed point in ρ, p_b, p_dc (eqs. 3, 4, 6, 15); bisection in N | N, λ, T = T_f + DIFS, σ, W (5) | no (Poisson, assumption A.3) |
| mcr | fixed point in p0 (Steps 1–6); bisection in N | N, λ, T_f, DIFS, σ, W (6) | no (Poisson) |
| sep | closed form in N given the CBR regression; bisection in N | N, λ, T_f, σ + three fitted regression constants (4 + 3) | no |


## The cells (40, all stored; no new ns-3 run)

* **stored18:** the direct capacity search's 18 configurations, 802.11a 6 Mb/s, ε = 5 %,
  designated source (`unified_model_vs_ns3.csv`, `ns3_nmax_direct`);
* **window_eps:** 6 cells, W = 32 or ε = 2 % / 10 % (`ns3_rule_cw31`, `ns3_rule_levels`);
* **ug25:** U-G25's 16 cells, 802.11b and 802.11a (`ug25_scored.csv`).

## The predictions (`results/raw/ucmp_predictions.csv`, from `python analysis/ucmp.py --predict`)

† not scored (not reproduced); listed so a reader sees how the model behaves on our cells.
| cell | group | PHY | W | ε | bytes | frames/s | T_f µs | root (G5)+(G25) | (G9) | root (G5) Poisson | HVS | MCR† | SEP† |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| A | stored18 | 80211a | 16 | 0.05 | 174 | 50.0 | 304.0 | 31.59 | 31.46 | 30.91 | 31.10 | 18.35 | 51.40 |
| B | stored18 | 80211a | 16 | 0.05 | 300 | 12.5 | 472.0 | 87.12 | 86.85 | 86.15 | 82.85 | 48.31 | 161.91 |
| C | stored18 | 80211a | 16 | 0.05 | 146 | 50.0 | 268.0 | 34.35 | 34.47 | 33.71 | 34.63 | 20.26 | 54.47 |
| D | stored18 | 80211a | 16 | 0.05 | 173 | 12.5 | 304.0 | 121.43 | 122.85 | 120.64 | 122.64 | 70.49 | 202.63 |
| E | stored18 | 80211a | 16 | 0.05 | 565 | 12.5 | 828.0 | 54.76 | 53.79 | 53.65 | 49.26 | 29.58 | 117.58 |
| F | stored18 | 80211a | 16 | 0.05 | 372 | 12.5 | 568.0 | 75.06 | 74.45 | 74.03 | 69.94 | 41.08 | 146.22 |
| G | stored18 | 80211a | 16 | 0.05 | 373 | 12.5 | 572.0 | 74.63 | 74.01 | 73.59 | 69.49 | 40.93 | 145.64 |
| H | stored18 | 80211a | 16 | 0.05 | 218 | 12.5 | 364.0 | 106.46 | 106.98 | 105.58 | 104.65 | 60.26 | 185.46 |
| I | stored18 | 80211a | 16 | 0.05 | 288 | 12.5 | 456.0 | 89.53 | 89.33 | 88.57 | 85.48 | 49.95 | 164.94 |
| RA | stored18 | 80211a | 16 | 0.05 | 174 | 20.0 | 304.0 | 76.54 | 77.16 | 75.77 | 76.87 | 44.42 | 127.01 |
| RB | stored18 | 80211a | 16 | 0.05 | 300 | 5.0 | 472.0 | 214.90 | 215.62 | 213.87 | 206.20 | 119.31 | 403.30 |
| RC | stored18 | 80211a | 16 | 0.05 | 146 | 20.0 | 268.0 | 83.49 | 84.68 | 82.78 | 85.70 | 49.18 | 134.70 |
| RD | stored18 | 80211a | 16 | 0.05 | 173 | 5.0 | 304.0 | 300.91 | 305.64 | 300.09 | 305.71 | 174.76 | 505.09 |
| SM | stored18 | 80211a | 16 | 0.05 | 94 | 50.0 | 200.0 | 41.14 | 42.15 | 40.63 | 44.15 | 25.05 | 61.74 |
| ST | stored18 | 80211a | 16 | 0.05 | 106 | 50.0 | 216.0 | 39.32 | 40.04 | 38.77 | 41.46 | 24.04 | 59.82 |
| SG | stored18 | 80211a | 16 | 0.05 | 114 | 50.0 | 224.0 | 38.46 | 39.07 | 37.90 | 40.24 | 23.31 | 58.92 |
| SE | stored18 | 80211a | 16 | 0.05 | 146 | 50.5 | 268.0 | 34.02 | 34.14 | 33.39 | 34.29 | 20.06 | 53.94 |
| SW | stored18 | 80211a | 16 | 0.05 | 211 | 50.0 | 356.0 | 28.32 | 27.96 | 27.59 | 27.14 | 16.11 | 47.63 |
| C-W32-e0.05 | window_eps | 80211a | 32 | 0.05 | 146 | 50.0 | 268.0 | 38.45 | 38.66 | 37.76 | 41.17 | 27.15 | 54.47 |
| D-W32-e0.05 | window_eps | 80211a | 32 | 0.05 | 173 | 12.5 | 304.0 | 137.06 | 138.77 | 136.17 | 146.51 | 96.26 | 202.63 |
| C-W16-e0.1 | window_eps | 80211a | 16 | 0.1 | 146 | 50.0 | 268.0 | 46.09 | 45.38 | 44.98 | 44.61 | 32.54 | 76.88 |
| D-W16-e0.1 | window_eps | 80211a | 16 | 0.1 | 173 | 12.5 | 304.0 | 161.88 | 161.61 | 160.51 | 158.35 | 114.67 | 283.60 |
| C-W16-e0.02 | window_eps | 80211a | 16 | 0.02 | 146 | 50.0 | 268.0 | 21.76 | 22.51 | 21.43 | 24.06 | 9.95 | 31.02 |
| D-W16-e0.02 | window_eps | 80211a | 16 | 0.02 | 173 | 12.5 | 304.0 | 77.21 | 80.09 | 76.78 | 84.78 | 33.33 | 116.50 |
| GB120F15-e0.05 | ug25 | 80211b | 32 | 0.05 | 120 | 15.0 | 1440.0 | 32.25 | 30.78 | 30.91 | 28.90 | 20.35 | 51.50 |
| GB120F15-e0.02 | ug25 | 80211b | 32 | 0.02 | 120 | 15.0 | 1440.0 | 23.63 | 22.79 | 22.83 | 21.05 | 11.02 | 33.31 |
| GB120F20-e0.05 | ug25 | 80211b | 32 | 0.05 | 120 | 20.0 | 1440.0 | 24.69 | 23.33 | 23.43 | 21.83 | 15.50 | 38.87 |
| GB120F20-e0.02 | ug25 | 80211b | 32 | 0.02 | 120 | 20.0 | 1440.0 | 18.13 | 17.34 | 17.37 | 15.94 | 8.51 | 25.23 |
| GB240F15-e0.05 | ug25 | 80211b | 32 | 0.05 | 240 | 15.0 | 2400.0 | 21.09 | 19.73 | 19.76 | 18.02 | 13.20 | 38.25 |
| GB240F15-e0.02 | ug25 | 80211b | 32 | 0.02 | 240 | 15.0 | 2400.0 | 15.74 | 14.91 | 14.92 | 13.18 | 7.39 | 26.13 |
| GB240F20-e0.05 | ug25 | 80211b | 32 | 0.05 | 240 | 20.0 | 2400.0 | 16.30 | 15.04 | 15.07 | 13.68 | 10.14 | 28.93 |
| GB240F20-e0.02 | ug25 | 80211b | 32 | 0.02 | 240 | 20.0 | 2400.0 | 12.20 | 11.43 | 11.44 | 10.04 | 5.79 | 19.84 |
| GA640F20-e0.05 | ug25 | 80211a | 16 | 0.05 | 640 | 20.0 | 928.0 | 31.76 | 30.77 | 30.71 | 27.89 | 16.95 | 69.04 |
| GA640F20-e0.02 | ug25 | 80211a | 16 | 0.02 | 640 | 20.0 | 928.0 | 22.09 | 21.57 | 21.44 | 19.37 | 8.47 | 46.31 |
| GA640F30-e0.05 | ug25 | 80211a | 16 | 0.05 | 640 | 30.0 | 928.0 | 21.77 | 20.85 | 20.81 | 18.81 | 11.62 | 46.36 |
| GA640F30-e0.02 | ug25 | 80211a | 16 | 0.02 | 640 | 30.0 | 928.0 | 15.23 | 14.71 | 14.63 | 13.11 | 5.98 | 31.21 |
| GA900F20-e0.05 | ug25 | 80211a | 16 | 0.05 | 900 | 20.0 | 1272.0 | 24.32 | 23.29 | 23.26 | 20.77 | 12.83 | 57.28 |
| GA900F20-e0.02 | ug25 | 80211a | 16 | 0.02 | 900 | 20.0 | 1272.0 | 17.18 | 16.56 | 16.51 | 14.46 | 6.56 | 39.34 |
| GA900F30-e0.05 | ug25 | 80211a | 16 | 0.05 | 900 | 30.0 | 1272.0 | 16.80 | 15.86 | 15.84 | 14.06 | 8.88 | 38.51 |
| GA900F30-e0.02 | ug25 | 80211a | 16 | 0.02 | 900 | 30.0 | 1272.0 | 11.95 | 11.37 | 11.34 | 9.84 | 4.70 | 26.56 |

The predictions were recomputed by `analysis/independent/ucmp_recompute.py`, which imports
none of the project's code: 0 mismatches over 40 cells × 3 scored models.

## How it is scored (`python analysis/ucmp.py --score`, after this tag)

For each scored model (root of (G5) with (G25); (G9); HVS) and each cell: the error
100·(model/ns-3 − 1), its side (below ns-3 = conservative), and per model the median and worst
absolute error and the number within ±5 %. The root of (G5) without (G25) and MCR, SEP are
reported beside them, not scored. No tolerance is set for a "win": the table is the result, and
what the report may say is what it shows on these 40 cells. The independent recompute is re-run
on the scored file and must show 0 mismatches.

## Outcome — added 2026-11-30, after scoring; nothing above this line was changed

* **Tag.** `prereg-UCMP` was made on commit `7ef6a02f`, which was pushed to
  `p14-model-improvements` before `--score` ran. Pushing the tag itself was refused by the cloud
  session's git proxy (HTTP 403); the tag exists locally and the commit is on the remote.
* **Scored** (`results/raw/ucmp_scored.csv`; error = 100·(model/ns-3 − 1); negative = conservative):

| model | cells within ±5 % | median abs. error | worst | conservative / optimistic |
|---|---|---|---|---|
| root of (G5) with (G25) | **40 / 40** | 1.99 % | −3.45 % | 39 / 1 (+0.31 %) |
| (G9) | 26 / 40 | 3.10 % | −7.85 % | 38 / 2 |
| HVS, adapted | 12 / 40 | 7.86 % | −19.04 % | 32 / 8 (up to +8.32 %) |
| root of (G5), Poisson (reported) | 25 / 40 | 4.34 % | −7.76 % | 40 / 0 |
| MCR† (reported, not reproduced) | 0 / 40 | 45.0 % | −63.0 % | 40 / 0 |
| SEP† (reported, not reproduced) | 0 / 40 | 63.4 % | +131.9 % | 0 / 40 |

* **By group** (within ±5 %; range):
  * 18 stored 802.11a cells: root 18/18 (−2.78…−1.94 %); (G9) 18/18 (−4.42…−0.01 %); HVS 11/18
    (−12.47…+4.75 %). HVS is nearer to ns-3 than our root on 8 of these 18 (C, D, RA, RC, RD, ST,
    SG, SE), where the root sits about 2 % low.
  * 6 window/ε cells: root 6/6; (G9) 6/6; HVS 1/6 (optimistic at W = 32 and at ε = 2 %, up to
    +8.32 %).
  * 16 U-G25 cells (8 802.11a, 8 802.11b, small and mid N): root 16/16 (−3.45…+0.31 %); (G9)
    2/16; HVS 0/16 (−19.04…−11.15 %). Every Poisson-source model is low here, ours included
    (2/16): this is the periodic-source effect (G25) corrects.
* **Independent recompute** (`python3 -I analysis/independent/ucmp_recompute.py`, no project
  imports) on the scored file: 40 cells, 3 models, **0 mismatches**.
* **What may be said:** on these 40 cells, compared with HVS, the root of (G5) with (G25) is within
  ±5 % of ns-3 on all 40 and HVS on 12; HVS is the nearer on 8 of the 18 stored 802.11a cells. Not
  a claim about the literature in general; MCR and SEP were not reproduced and are not compared.

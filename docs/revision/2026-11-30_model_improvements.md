# Model improvements: head-to-head, mixed swarm, error bars (2026-11-30)

Mohamed's brief `MODEL_IMPROVEMENTS_PROMPT.md` (uploaded 2026-11-30), branch
`p14-model-improvements`. No hardware. Nothing in `paper/`, `thesis/`, the frozen results or
their scenarios was edited. Registrations: `predictions/UCMP.md` (tag `prereg-UCMP`, commit
`7ef6a02f`), `predictions/UMIX.md` (tag `prereg-UMIX`, commit `38df3bbe`). ⚠️ The cloud
session's git proxy refused to push tags (HTTP 403); both tags exist locally, both commits were on
the remote before their scored runs.

## Summary

* **A, head-to-head (40 stored ns-3 cells).** The root of (G5) with (G25) is within ±5 % of ns-3 on
  **40 of 40** cells (median 1.99 %, worst −3.45 %, 39 conservative). (G9) 26 of 40; HVS, the one
  published non-saturated broadcast model that reproduced its own figure, **12 of 40** (median
  7.86 %, worst −19.04 %, optimistic on 8). HVS is nearer to ns-3 than our root on 8 of the 18
  stored 802.11a cells. MCR and SEP were not reproduced (SEP not even by its authors' code) and are
  not compared (Mohamed, 2026-11-30).
* **B, mixed swarm (8 cells, 30 seeds).** The mixed root of (G5)+(G25) is within ±5 % of ns-3 on
  **8 of 8** cells (U-MIX-1 held): −1.2 … −3.2 % at 802.11a (conservative), +0.6 … +1.7 % at
  802.11b (optimistic). ns-3 confirms that the light station binds (8 of 8). The generalised (G9)
  holds at 802.11a only (10.7–16.3 % low at 802.11b).
* **C, error bars.** The elasticities of (G9) are exact (finite differences agree to 10⁻⁶, sympy
  to 5 decimals). ⚠️ **They do not meet the brief's 1 % test against the root of (G5) with (G25):** 64 of 70
  checked values differ by more than 1 % relative (at most 0.077 absolute). (G9) is the tangent of
  the root at ρ*, and (G25) adds a dependence on N; neither is a bug. The bands are therefore taken
  from the root itself. In the standard's setting the band is narrow (≤ 4.7 % without δ; up to
  +8 % if δ can be half of ns-3's 4 µs, an assumption). In the hardware-like 802.11b setting the
  **contention window dominates**: W over W1p's range 4–18 moves N_max by a factor of about 1.6,
  the slot/DIFS family by under 2 %.

## A. Head-to-head on stored ns-3 crossings (U-CMP)

### Reproduction first (`results/raw/ucmp_reproduction.csv`)

| model | what was reproduced | result | used |
|---|---|---|---|
| Ma & Chen 2008 | Table IV, Model I, 8 rows | 8 / 8 to 4 decimals | not scored: saturated, no frame-rate input |
| HVS (Hassan, Vu, Sakurai 2011) | Fig. 5, 8 read-off points | 8 / 8 within 0.002 | **scored** |
| MCR (Ma, Chen, Refai 2009) | Fig. 4, 12 delays | 2 / 12 as printed (4–35 % off); 2 / 12 with Step 5 read per class (1–13 %) | reported, not scored |
| SEP (Sepulcre et al. 2022) | Tables IV–V, CBR column, 10 rows | 1 / 10 (our inputs); 2 / 10 within 2 % with the authors' code (−0.1 … +23.9 %) | reported, not scored |

* **Ma & Chen 2008, two apparent misprints.** The closed form printed as the last line of eq. (19)
  does not equal the series above it (0.7720 against the table's 0.7793 at W0 = 32, n = 5); the
  rows labelled W0 = 64 are W0 = 128. No erratum was found by web search; IEEE Xplore could not be
  reached from this container. Recorded as apparent.
* **HVS:** the 28 B MAC header it assumes (the paper does not state one) affects only the
  reproduction check. Scoring uses our scenario's 36 B overhead and airtimes.
* **MCR:** the paper omits the header length and the carrier-sense range. Reading Step 5 per class
  is our interpretation, not the paper.
* **SEP:** the authors' published code (github.com/msepulcre/IEEE802.11p-model; held locally, see
  `docs/revision/HELD_LOCALLY.csv`) did not reproduce the printed CBR column within 2 %, so by
  Mohamed's rule its inputs were not taken and SEP was not scored.

### Scores (`results/raw/ucmp_scored.csv`; error = model / ns-3 − 1)

| model | within ±5 % | median abs. | worst | conservative / optimistic |
|---|---|---|---|---|
| root of (G5) with (G25) | **40 / 40** | 1.99 % | −3.45 % | 39 / 1 |
| (G9) | 26 / 40 | 3.10 % | −7.85 % | 38 / 2 |
| HVS, adapted | 12 / 40 | 7.86 % | −19.04 % | 32 / 8 |
| root of (G5), Poisson† | 25 / 40 | 4.34 % | −7.76 % | 40 / 0 |
| MCR† | 0 / 40 | 45.0 % | −63.0 % | 40 / 0 |
| SEP† | 0 / 40 | 63.4 % | +131.9 % | 0 / 40 |

† reported, not scored.

By group: stored 802.11a (18): root 18/18, (G9) 18/18, HVS 11/18; window/ε (6): 6/6, 6/6, 1/6;
U-G25 (16, small and mid N, both PHYs): 16/16, 2/16, 0/16. Every Poisson-source model is low on the
U-G25 cells, ours without (G25) included.

### What each model needs

| model | form | inputs | periodic senders |
|---|---|---|---|
| root of (G5) with (G25) | fixed point in p, bisection in N | N, f, T_f, ε, W, σ, DIFS, δ (8) | yes, (G25) |
| (G9) | explicit | f, T_f, ε, W, σ, DIFS, δ (7) | no |
| HVS | fixed point in ρ, p_b, p_dc; bisection in N | N, λ, T_f + DIFS, σ, W (5) | no (Poisson) |
| MCR | fixed point in p0; bisection in N | N, λ, T_f, DIFS, σ, W (6) | no |
| SEP | closed form given a fitted CBR regression | N, λ, T_f, σ + 3 fitted constants | no |

### Every cell

| cell | group | PHY | ns-3 | root (G5)+(G25) | (G9) | HVS | Poisson root† | MCR† | SEP† |
|---|---|---|---|---|---|---|---|---|---|
| A | stored18 | 80211a | 32.3 | 31.6 (-2.3 %) | 31.5 (-2.6 %) | 31.1 (-3.8 %) | 30.9 (-4.4 %) | 18.4 (-43.2 %) | 51.4 (+59.0 %) |
| B | stored18 | 80211a | 88.8 | 87.1 (-1.9 %) | 86.8 (-2.3 %) | 82.8 (-6.8 %) | 86.1 (-3.0 %) | 48.3 (-45.6 %) | 161.9 (+82.2 %) |
| C | stored18 | 80211a | 35.3 | 34.3 (-2.6 %) | 34.5 (-2.2 %) | 34.6 (-1.8 %) | 33.7 (-4.4 %) | 20.3 (-42.6 %) | 54.5 (+54.5 %) |
| D | stored18 | 80211a | 124.5 | 121.4 (-2.5 %) | 122.9 (-1.4 %) | 122.6 (-1.5 %) | 120.6 (-3.1 %) | 70.5 (-43.4 %) | 202.6 (+62.7 %) |
| E | stored18 | 80211a | 56.3 | 54.8 (-2.7 %) | 53.8 (-4.4 %) | 49.3 (-12.5 %) | 53.6 (-4.7 %) | 29.6 (-47.4 %) | 117.6 (+108.9 %) |
| F | stored18 | 80211a | 76.8 | 75.1 (-2.3 %) | 74.4 (-3.1 %) | 69.9 (-9.0 %) | 74.0 (-3.7 %) | 41.1 (-46.5 %) | 146.2 (+90.3 %) |
| G | stored18 | 80211a | 76.3 | 74.6 (-2.1 %) | 74.0 (-3.0 %) | 69.5 (-8.9 %) | 73.6 (-3.5 %) | 40.9 (-46.3 %) | 145.6 (+91.0 %) |
| H | stored18 | 80211a | 108.9 | 106.5 (-2.3 %) | 107.0 (-1.8 %) | 104.7 (-3.9 %) | 105.6 (-3.1 %) | 60.3 (-44.7 %) | 185.5 (+70.3 %) |
| I | stored18 | 80211a | 91.3 | 89.5 (-2.0 %) | 89.3 (-2.2 %) | 85.5 (-6.4 %) | 88.6 (-3.0 %) | 50.0 (-45.3 %) | 164.9 (+80.6 %) |
| RA | stored18 | 80211a | 78.3 | 76.5 (-2.3 %) | 77.2 (-1.5 %) | 76.9 (-1.9 %) | 75.8 (-3.3 %) | 44.4 (-43.3 %) | 127.0 (+62.1 %) |
| RB | stored18 | 80211a | 219.2 | 214.9 (-2.0 %) | 215.6 (-1.6 %) | 206.2 (-5.9 %) | 213.9 (-2.4 %) | 119.3 (-45.6 %) | 403.3 (+84.0 %) |
| RC | stored18 | 80211a | 85.6 | 83.5 (-2.4 %) | 84.7 (-1.1 %) | 85.7 (+0.1 %) | 82.8 (-3.3 %) | 49.2 (-42.5 %) | 134.7 (+57.4 %) |
| RD | stored18 | 80211a | 307.9 | 300.9 (-2.3 %) | 305.6 (-0.8 %) | 305.7 (-0.7 %) | 300.1 (-2.6 %) | 174.8 (-43.2 %) | 505.1 (+64.0 %) |
| SM | stored18 | 80211a | 42.1 | 41.1 (-2.4 %) | 42.1 (-0.0 %) | 44.2 (+4.8 %) | 40.6 (-3.6 %) | 25.0 (-40.6 %) | 61.7 (+46.5 %) |
| ST | stored18 | 80211a | 40.4 | 39.3 (-2.8 %) | 40.0 (-1.0 %) | 41.5 (+2.5 %) | 38.8 (-4.1 %) | 24.0 (-40.5 %) | 59.8 (+47.9 %) |
| SG | stored18 | 80211a | 39.4 | 38.5 (-2.5 %) | 39.1 (-0.9 %) | 40.2 (+2.0 %) | 37.9 (-3.9 %) | 23.3 (-40.9 %) | 58.9 (+49.4 %) |
| SE | stored18 | 80211a | 34.8 | 34.0 (-2.3 %) | 34.1 (-1.9 %) | 34.3 (-1.5 %) | 33.4 (-4.1 %) | 20.1 (-42.4 %) | 53.9 (+55.0 %) |
| SW | stored18 | 80211a | 29.0 | 28.3 (-2.3 %) | 28.0 (-3.6 %) | 27.1 (-6.4 %) | 27.6 (-4.8 %) | 16.1 (-44.4 %) | 47.6 (+64.2 %) |
| C-W32-e0.05 | window_eps | 80211a | 39.2 | 38.4 (-1.9 %) | 38.7 (-1.3 %) | 41.2 (+5.1 %) | 37.8 (-3.6 %) | 27.2 (-30.7 %) | 54.5 (+39.0 %) |
| D-W32-e0.05 | window_eps | 80211a | 139.6 | 137.1 (-1.8 %) | 138.8 (-0.6 %) | 146.5 (+4.9 %) | 136.2 (-2.5 %) | 96.3 (-31.0 %) | 202.6 (+45.1 %) |
| C-W16-e0.1 | window_eps | 80211a | 47.4 | 46.1 (-2.7 %) | 45.4 (-4.2 %) | 44.6 (-5.8 %) | 45.0 (-5.0 %) | 32.5 (-31.3 %) | 76.9 (+62.3 %) |
| D-W16-e0.1 | window_eps | 80211a | 166.8 | 161.9 (-2.9 %) | 161.6 (-3.1 %) | 158.3 (-5.1 %) | 160.5 (-3.8 %) | 114.7 (-31.2 %) | 283.6 (+70.0 %) |
| C-W16-e0.02 | window_eps | 80211a | 22.4 | 21.8 (-2.8 %) | 22.5 (+0.5 %) | 24.1 (+7.4 %) | 21.4 (-4.3 %) | 9.9 (-55.6 %) | 31.0 (+38.5 %) |
| D-W16-e0.02 | window_eps | 80211a | 78.3 | 77.2 (-1.4 %) | 80.1 (+2.3 %) | 84.8 (+8.3 %) | 76.8 (-1.9 %) | 33.3 (-57.4 %) | 116.5 (+48.8 %) |
| GB120F15-e0.05 | ug25 | 80211b | 32.6 | 32.3 (-1.1 %) | 30.8 (-5.6 %) | 28.9 (-11.4 %) | 30.9 (-5.2 %) | 20.3 (-37.6 %) | 51.5 (+57.9 %) |
| GB120F15-e0.02 | ug25 | 80211b | 23.7 | 23.6 (-0.2 %) | 22.8 (-3.8 %) | 21.1 (-11.1 %) | 22.8 (-3.6 %) | 11.0 (-53.5 %) | 33.3 (+40.6 %) |
| GB120F20-e0.05 | ug25 | 80211b | 25.0 | 24.7 (-1.1 %) | 23.3 (-6.5 %) | 21.8 (-12.5 %) | 23.4 (-6.1 %) | 15.5 (-37.9 %) | 38.9 (+55.8 %) |
| GB120F20-e0.02 | ug25 | 80211b | 18.4 | 18.1 (-1.6 %) | 17.3 (-5.9 %) | 15.9 (-13.5 %) | 17.4 (-5.7 %) | 8.5 (-53.8 %) | 25.2 (+36.9 %) |
| GB240F15-e0.05 | ug25 | 80211b | 21.2 | 21.1 (-0.4 %) | 19.7 (-6.9 %) | 18.0 (-14.9 %) | 19.8 (-6.7 %) | 13.2 (-37.7 %) | 38.2 (+80.6 %) |
| GB240F15-e0.02 | ug25 | 80211b | 16.1 | 15.7 (-1.9 %) | 14.9 (-7.1 %) | 13.2 (-17.9 %) | 14.9 (-7.0 %) | 7.4 (-54.0 %) | 26.1 (+62.8 %) |
| GB240F20-e0.05 | ug25 | 80211b | 16.2 | 16.3 (+0.3 %) | 15.0 (-7.4 %) | 13.7 (-15.8 %) | 15.1 (-7.2 %) | 10.1 (-37.6 %) | 28.9 (+78.1 %) |
| GB240F20-e0.02 | ug25 | 80211b | 12.4 | 12.2 (-1.6 %) | 11.4 (-7.8 %) | 10.0 (-19.0 %) | 11.4 (-7.8 %) | 5.8 (-53.3 %) | 19.8 (+60.0 %) |
| GA640F20-e0.05 | ug25 | 80211a | 32.3 | 31.8 (-1.7 %) | 30.8 (-4.7 %) | 27.9 (-13.7 %) | 30.7 (-4.9 %) | 16.9 (-47.5 %) | 69.0 (+113.7 %) |
| GA640F20-e0.02 | ug25 | 80211a | 22.9 | 22.1 (-3.4 %) | 21.6 (-5.7 %) | 19.4 (-15.4 %) | 21.4 (-6.3 %) | 8.5 (-63.0 %) | 46.3 (+102.4 %) |
| GA640F30-e0.05 | ug25 | 80211a | 22.2 | 21.8 (-1.7 %) | 20.8 (-5.9 %) | 18.8 (-15.1 %) | 20.8 (-6.1 %) | 11.6 (-47.5 %) | 46.4 (+109.2 %) |
| GA640F30-e0.02 | ug25 | 80211a | 15.5 | 15.2 (-2.0 %) | 14.7 (-5.3 %) | 13.1 (-15.6 %) | 14.6 (-5.9 %) | 6.0 (-61.5 %) | 31.2 (+100.8 %) |
| GA900F20-e0.05 | ug25 | 80211a | 24.7 | 24.3 (-1.5 %) | 23.3 (-5.7 %) | 20.8 (-15.9 %) | 23.3 (-5.8 %) | 12.8 (-48.0 %) | 57.3 (+131.9 %) |
| GA900F20-e0.02 | ug25 | 80211a | 17.5 | 17.2 (-1.8 %) | 16.6 (-5.3 %) | 14.5 (-17.4 %) | 16.5 (-5.7 %) | 6.6 (-62.5 %) | 39.3 (+124.9 %) |
| GA900F30-e0.05 | ug25 | 80211a | 17.1 | 16.8 (-1.8 %) | 15.9 (-7.3 %) | 14.1 (-17.8 %) | 15.8 (-7.4 %) | 8.9 (-48.1 %) | 38.5 (+125.1 %) |
| GA900F30-e0.02 | ug25 | 80211a | 12.0 | 12.0 (-0.5 %) | 11.4 (-5.3 %) | 9.8 (-18.1 %) | 11.3 (-5.6 %) | 4.7 (-60.9 %) | 26.6 (+121.2 %) |

### What the thesis and paper may state

* "On these 40 ns-3 cells, compared with HVS (Hassan, Vu & Sakurai 2011, adapted to equal power
  and no capture), the root of (G5) with (G25) is within 5 % on all 40 and HVS on 12; HVS is the
  nearer on 8 of the 18 stored 802.11a cells." Not a claim about the literature in general.
* MCR and SEP: "not reproduced from the paper; not compared".
* Not: "our model outperforms published models".

## B. Mixed swarm (U-MIX)

### Derivation

Stations of classes k, n_k of each, frame rate f_k, airtime T_k. For a tagged frame of a station of
class i, the three mechanisms of (G5) are events among the *other* stations' starts and busy
periods, so every sum runs over them, n'_k = n_k − [k = i]:

* the start rate ν_i = Σ_k n'_k f_k, and with it γ = ν_i·DIFS, η = ν_i·σ(W − 1)/2 and the detection
  term 2δν_i(1 + a);
* the busy share a_i = Σ_k n'_k f_k (T_k − δ)(1 − p/2): a sum of each class's airtime share;
* the tie term keeps its form a·K/(W + K), K from (G4) with these a, γ, η. The loss of a frame does
  not depend on its own length: all three events are other starts.

**(G25) when periods differ.** The Brownian-bridge tail P(Q > x) ≈ exp(−2x(x/n + 1 − ρ)) comes from
the variance of n periodic streams' work over a window t: each contributes u²t²·(…) less than a
Poisson stream of the same load. With streams of different loads u_j = f_j T_j the deficit is
Σ_j u_j² t², against ρ²t²/n for n equal ones, so the bridge applies with
**n_eff = (Σ_j u_j)² / Σ_j u_j²**, the participation number of the others' work (n − 1 for equal
stations). R(n_eff, a + γ) multiplies K.

**The linear constraint, (G9) generalised.** Linearising as (G6)–(G9) do, a station i stays below ε
while Σ_{k≠i} c_k ≤ ρ*, c_k = f_k[κ(T_k − δ) + τ0] (the per-station cost in channel time). Its
left side is largest for the station with the smallest own cost: **the light station binds.**
With a share h of heavy stations: N·(h c_H + (1 − h)c_L) − c_L = ρ*, so

  N_max = (ρ* + c_L) / (h c_H + (1 − h) c_L),

which is 1 + ρ*/c when the classes are equal, (G9). The scored quantity is the frame-weighted
total, as ns-3's delivered fraction is; the per-class losses are reported.

**Checks.** With one class, or two equal ones, the mixed root equals the root of (G5) with (G25) to
10⁻⁹ and the mixed law equals (G9) (`tests/test_mixed_capacity.py`). Rule A's event simulation with
a rate and airtime per station (`analysis/mixed_event.py`, Mohamed's loop extended; with one class
it returns his loss exactly) gave the root −2.62 … −0.98 % at 802.11a and +0.75 … +4.46 % at
802.11b — development evidence, seen before registering, not validation.

### The scenario

`ns3/authbc-links-mixed.cc`: the audit twin plus a heavy class (nodes 0 … n_H − 1, own size, rate
and jitter). Gate `ns3/verify_mixed_twin.py`: with the class off, and with a heavy class equal to
the light one, the output file equals the audit twin's, 9 of 9 cell-seeds each.

### Predictions (registered)

| cell | PHY | heavy share | ε | T_f heavy / light µs | root (G5)+(G25), mixed | (G9) mixed (reported) | Poisson root (reported) | heavy / light loss at the root |
|---|---|---|---|---|---|---|---|---|
| MIXAH25E2 | 80211a | 0.25 | 0.02 | 268 / 304 | **47.23** | 47.98 | 46.70 | 0.0195 / 0.0207 |
| MIXAH25E5 | 80211a | 0.25 | 0.05 | 268 / 304 | **74.40** | 74.00 | 73.39 | 0.0490 / 0.0514 |
| MIXAH75E2 | 80211a | 0.75 | 0.02 | 268 / 304 | **26.54** | 26.63 | 26.15 | 0.0199 / 0.0212 |
| MIXAH75E5 | 80211a | 0.75 | 0.05 | 268 / 304 | **41.86** | 41.22 | 41.13 | 0.0498 / 0.0523 |
| MIXBH25E2 | 80211b | 0.25 | 0.02 | 1648 / 1864 | **15.13** | 13.30 | 14.16 | 0.0175 / 0.0234 |
| MIXBH25E5 | 80211b | 0.25 | 0.05 | 1648 / 1864 | **20.31** | 17.84 | 18.72 | 0.0443 / 0.0576 |
| MIXBH75E2 | 80211b | 0.75 | 0.02 | 1648 / 1864 | **8.94** | 7.44 | 8.26 | 0.0195 / 0.0260 |
| MIXBH75E5 | 80211b | 0.75 | 0.05 | 1648 / 1864 | **11.94** | 10.00 | 10.83 | 0.0489 / 0.0634 |

### Result (`results/raw/umix_scored.csv`; independent recompute 64/64)

**U-MIX-1 held on 8 of 8 cells.** Error = root / ns-3 − 1; ns-3's crossing with its 95 % bootstrap
interval.

| cell | ns-3 crossing [95 %] | root (G5)+(G25) | error | (G9) mixed | Poisson root |
|---|---|---|---|---|---|
| MIXAH25E2 | 47.80 [47.38, 48.35] | 47.23 | **−1.18 %** | +0.39 % | −2.29 % |
| MIXAH25E5 | 76.27 [76.01, 76.48] | 74.40 | **−2.44 %** | −2.97 % | −3.77 % |
| MIXAH75E2 | 27.41 [27.16, 27.66] | 26.54 | **−3.18 %** | −2.84 % | −4.59 % |
| MIXAH75E5 | 43.01 [42.76, 43.14] | 41.86 | **−2.66 %** | −4.16 % | −4.38 % |
| MIXBH25E2 | 14.88 [14.64, 15.18] | 15.13 | **+1.67 %** | −10.65 % | −4.87 % |
| MIXBH25E5 | 20.10 [19.96, 20.21] | 20.31 | **+1.06 %** | −11.22 % | −6.83 % |
| MIXBH75E2 | 8.89 [8.78, 9.02] | 8.94 | **+0.60 %** | −16.27 % | −7.11 % |
| MIXBH75E5 | 11.75 [11.71, 11.80] | 11.94 | **+1.58 %** | −14.90 % | −7.82 % |

* The root is **conservative at 802.11a** (−1.2 … −3.2 %) and **optimistic at 802.11b**
  (+0.6 … +1.7 %), as the development run against the event simulator showed before registering.
  The optimistic side at 802.11b sits at 9–20 stations, near (G25)'s stated limit.
* **Reported, not scored.** The generalised (G9) is within 5 % at 802.11a (4 of 4) and 10.7–16.3 %
  low at 802.11b (0 of 4): the tangent is poor where the crossings are small, as for one class. The
  Poisson root is 2.3–7.8 % low everywhere (5 of 8 within 5 %).
* **Which class loses more.** ns-3 agrees with the model: at the node count nearest the root the
  light stations lose more in **8 of 8** cells (802.11a: heavy 1.9–4.8 %, light 2.0–5.0 %;
  802.11b: heavy 1.8–5.4 %, light 2.3–6.5 %). Per class, the model is within 0.0042 of ns-3's
  loss in every cell (it takes h·N as real, ns-3 a rounded heavy count).
* Cost: 8 × (35 pilot + 210) = 1 960 ns-3 runs.

## C. Error bars from the inputs

### Elasticities of N_max − 1, (G9), in closed form

e_x = x·∂ln(N_max − 1)/∂x, written out in `analysis/sensitivity_closed_form.py` (docstring). They
equal finite differences of (G9) to 10⁻⁶ at all ten configurations
(`tests/test_sensitivity_closed_form.py`), and sympy's symbolic derivative to 5 decimals at six
(C, D, E at both PHYs; run once in a scratch environment because sympy is not a project
dependency), and obey the scaling identity
e_T + e_δ + e_σ + e_DIFS = e_f = −1 (every time scaled by λ and f by 1/λ leaves N_max unchanged).

Each cell: (G9)'s elasticity, and in brackets the finite difference of the root of (G5) with (G25)
(`results/raw/sensitivity_elasticities.csv`). τ0 is a construct of (G9) and has no counterpart in
the root.

⚠️ **The brief's 1 % agreement with the root does not hold** (64 of 70 beyond 1 % relative; the
largest absolute gap 0.077, for T_f at 802.11b configuration E). Two causes, both from the model,
not from code: (G9) linearises the loss at ρ* (its σ, DIFS and δ elasticities differ most, up to
40 % relative on values below 0.12), and (G25) makes the loss depend on N itself, so the root's
frame-rate elasticity is −0.93 to −0.98, not −1. The bands below use the root directly, so they do
not depend on the elasticities. Which to quote is for Mohamed.

### The bands (`results/raw/sensitivity_bands.csv`)

Sources of the ranges:
* **access rules A–D, S:** the readings of the standard in unified_closed_form_model.md §6, simulated
  with Mohamed's event loop (A–D as flags) and variant S added (`simulate_s`; it reproduces that
  section's table within 1.2 %), 20 seeds per node count; the simulated spread is carried onto the
  root;
* **airtime rounding:** an OFDM PPDU is rounded up to a whole 4 µs symbol, so up to one symbol of the
  airtime is rounding; DSSS at 1 Mb/s has none;
* **δ:** ns-3's 4 µs; the standard's CCA bound (under 4 µs OFDM, at most 15 µs DSSS, quoted, not
  re-read: the standard could not be reached from here). The lower end, 2 µs, is an **assumption**,
  so the table gives the band with and without it;
* **hardware-like (802.11b):** U-H's two timing families (σ 20 µs / DIFS 50 µs; σ 9 µs / DIFS 28 µs)
  and the window range W1p left unidentified (W 4 and 12–13 by the families, 18.4 by the
  2/(W + 1) reading it did not adopt), so W 4–18.

| config | PHY | T_f µs | frames/s | nominal N_max (root) | (G9) | access rules A–D, S | airtime rounding | δ (assumed range) | band, all | dominant | band without δ | dominant without δ |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| C | 80211a | 268.0 | 50.0 | **34.4** | 34.5 | 34.3–35.9 | 34.3–34.7 | 34.3–37.1 | 34.3–37.1 | delta | 34.3–35.9 | access rule |
| D | 80211a | 304.0 | 12.5 | **121.4** | 122.8 | 120.9–126.6 | 121.4–122.6 | 121.4–130.0 | 120.9–130.0 | delta | 120.9–126.6 | access rule |
| H | 80211a | 364.0 | 12.5 | **106.5** | 107.0 | 106.1–110.3 | 106.5–107.3 | 106.5–112.8 | 106.1–112.8 | delta | 106.1–110.3 | access rule |
| B | 80211a | 472.0 | 12.5 | **87.1** | 86.8 | 86.8–89.4 | 87.1–87.7 | 87.1–91.2 | 86.8–91.2 | delta | 86.8–89.4 | access rule |
| E | 80211a | 828.0 | 12.5 | **54.8** | 53.8 | 54.5–55.8 | 54.8–55.0 | 54.8–56.2 | 54.5–56.2 | delta | 54.5–55.8 | access rule |
| C | 80211b | 1648.0 | 50.0 | **9.9** | 8.9 | 9.8–10.0 | 9.9–9.9 | 9.0–10.0 | 9.0–10.0 | delta | 9.8–10.0 | access rule |
| D | 80211b | 1864.0 | 12.5 | **30.8** | 29.3 | 30.4–31.2 | 30.8–30.8 | 28.6–31.2 | 28.6–31.2 | delta | 30.4–31.2 | access rule |
| H | 80211b | 2224.0 | 12.5 | **26.6** | 25.1 | 26.5–26.8 | 26.6–26.6 | 24.9–26.9 | 24.9–26.9 | delta | 26.5–26.8 | access rule |
| B | 80211b | 2880.0 | 12.5 | **21.4** | 19.9 | 21.3–21.5 | 21.4–21.4 | 20.3–21.5 | 20.3–21.5 | delta | 21.3–21.5 | access rule |
| E | 80211b | 5000.0 | 12.5 | **13.5** | 12.2 | 13.5–13.5 | 13.5–13.5 | 13.1–13.5 | 13.1–13.5 | delta | 13.5–13.5 | access rule |

| config (802.11b) | nominal (W 32, σ 20, DIFS 50) | W 4–18, σ 20 / DIFS 50 | W 4–18, σ 9 / DIFS 28 | family at W = 12 | hardware-like band | dominant |
|---|---|---|---|---|---|---|
| C | 9.9 | 5.9–8.8 | 6.0–9.1 | 8.0–8.2 | 5.9–9.1 | the window W |
| D | 30.8 | 17.6–27.2 | 17.8–27.9 | 24.6–25.0 | 17.6–27.9 | the window W |
| H | 26.6 | 15.1–23.4 | 15.2–23.9 | 21.1–21.4 | 15.1–23.9 | the window W |
| B | 21.4 | 12.1–18.8 | 12.2–19.1 | 16.9–17.1 | 12.1–19.1 | the window W |
| E | 13.5 | 7.7–11.8 | 7.7–11.9 | 10.6–10.7 | 7.7–11.9 | the window W |

| config | PHY | T_f | f | delta | tau0 | eps | W | sigma | DIFS |
|---|---|---|---|---|---|---|---|---|---|
| C | 80211a | -0.735 (-0.671) | -1.000 (-0.984) | -0.120 (-0.162) | -0.276 | +0.438 (+0.468) | +0.205 (+0.198) | -0.063 (-0.037) | -0.081 (-0.114) |
| D | 80211a | -0.759 (-0.717) | -1.000 (-0.994) | -0.109 (-0.141) | -0.251 | +0.429 (+0.451) | +0.212 (+0.207) | -0.058 (-0.036) | -0.074 (-0.100) |
| H | 80211a | -0.790 (-0.756) | -1.000 (-0.992) | -0.095 (-0.120) | -0.218 | +0.416 (+0.434) | +0.221 (+0.218) | -0.050 (-0.034) | -0.064 (-0.083) |
| B | 80211a | -0.830 (-0.802) | -1.000 (-0.990) | -0.077 (-0.094) | -0.177 | +0.400 (+0.413) | +0.232 (+0.231) | -0.041 (-0.030) | -0.052 (-0.064) |
| E | 80211a | -0.896 (-0.869) | -1.000 (-0.982) | -0.047 (-0.055) | -0.109 | +0.374 (+0.382) | +0.251 (+0.253) | -0.025 (-0.022) | -0.032 (-0.036) |
| C | 80211b | -0.898 (-0.821) | -1.000 (-0.933) | -0.024 (-0.035) | -0.104 | +0.300 (+0.326) | +0.178 (+0.196) | -0.054 (-0.052) | -0.024 (-0.025) |
| D | 80211b | -0.909 (-0.871) | -1.000 (-0.963) | -0.021 (-0.027) | -0.093 | +0.297 (+0.311) | +0.183 (+0.196) | -0.049 (-0.044) | -0.021 (-0.022) |
| H | 80211b | -0.923 (-0.878) | -1.000 (-0.959) | -0.018 (-0.023) | -0.079 | +0.292 (+0.308) | +0.189 (+0.202) | -0.041 (-0.039) | -0.018 (-0.019) |
| B | 80211b | -0.939 (-0.886) | -1.000 (-0.951) | -0.014 (-0.018) | -0.062 | +0.286 (+0.304) | +0.196 (+0.211) | -0.033 (-0.033) | -0.014 (-0.014) |
| E | 80211b | -0.964 (-0.892) | -1.000 (-0.934) | -0.008 (-0.011) | -0.037 | +0.277 (+0.302) | +0.206 (+0.227) | -0.019 (-0.022) | -0.008 (-0.008) |

**For the hardware campaign, in one sentence:** the measurement that would narrow the band most is
the radios' contention window — over W1p's range it moves the predicted capacity by a factor of
about 1.6, while the choice between the two slot/DIFS families moves it by under 2 %.

## Failures and open points, as found

1. **C:** the elasticities of (G9) fail the 1 % test against the root (above). Not a code error;
   **Mohamed decided 2026-12-01: quote (G9)'s closed-form elasticities, with the root's finite
   differences beside them** (as in the table above). The 1 % test stays recorded as failed.
2. **A:** HVS is nearer than our root on 8 stored 802.11a cells; stated in the table.
3. **Tags** `prereg-UCMP`, `prereg-UMIX` could not be pushed from the cloud session (HTTP 403 from
   its proxy); the commits are on the remote.
4. **δ's lower end** is an assumption, not a source.

## §Handoff

* **State.** All three work packages done on `p14-model-improvements`. A: `prereg-UCMP` scored
  (root 40/40, (G9) 26/40, HVS 12/40; MCR, SEP not reproduced). B: `prereg-UMIX` scored, 8/8
  held. C: elasticities and bands computed; the 1 % test against the root failed as explained.
  Every scored number has an independent recompute (`analysis/independent/ucmp_recompute.py`,
  `umix_recompute.py`; `make ucmp`, `make umix`).
* **Decided.** C's wording (Mohamed, 2026-12-01): (G9)'s closed-form elasticities with the
  root's finite differences beside them.
* **Waiting on Mohamed.** (1) Push the tags `prereg-UCMP` and
  `prereg-UMIX` from his machine (`git push origin prereg-UCMP prereg-UMIX`); the cloud proxy
  refused them. (2) Whether and where to bring A–C into the thesis (U8 chapter) and paper:
  proposals in `docs/revision/proposed_model_document_changes.md`; nothing in `paper/` or
  `thesis/` was edited.
* **Do not.** Quote HVS's comparison beyond "on these cells, compared with HVS"; quote MCR or SEP
  numbers as scores; quote (G9) at 802.11b mixed cells as validated.
* **Rebuild.** The mixed scenario `ns3/authbc-links-mixed.cc` must be copied into
  `ns3/ns-3.48/scratch/` and built in a fresh container; `ns3/verify_mixed_twin.py` gates it.

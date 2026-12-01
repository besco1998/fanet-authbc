# U-MIX — the unified model on a mixed swarm (two classes of station)

*Registered 2026-11-30, before any ns-3 run of the mixed scenario. Work package B of Mohamed's
brief `docs/prompts/MODEL_IMPROVEMENTS_PROMPT.md` (copy of the upload; plan approved 2026-11-30,
"for the simulations start i agree but don't make a time limit of 12 hours"). Code:
`src/authbc/models/mixed_capacity.py`, `analysis/umix.py`, `analysis/mixed_event.py`; scenario
`ns3/authbc-links-mixed.cc`, driver `ns3/run_umix.py`; tests `tests/test_mixed_capacity.py`.*

## Why

Every capacity so far assumes one kind of station. A real swarm mixes them: some send one record
per frame at 50 frames/s, others batch four records at 12.5 frames/s. The model's inputs are sums
over the other stations, so it should carry over with the sums taken class by class. This tests
that, and (G25) for streams of different periods, on new ns-3 runs.

## The model (derivation: `docs/revision/2026-11-30_model_improvements.md` §B)

For a frame of a station of class i, every sum over the others (one station of class i left out):

* ν_i = Σ_k n'_k f_k; a_i = Σ_k n'_k f_k (T_k − δ)(1 − p/2), p = ε; γ = ν_i·DIFS;
  η = ν_i·σ(W − 1)/2; the detection term 2δν_i(1 + a_i);
* (G25) with R(n_eff, a + γ), n_eff = (Σ_j u_j)² / Σ_j u_j², u_j = f_j T_j over the others (the
  participation number of the others' work: n − 1 for equal stations);
* the total loss is frame-weighted, as ns-3's delivered fraction is. Capacity: the real N where
  it reaches ε, with h·N heavy stations as a real number.

With one class it is the root of (G5) with (G25) exactly (tests). (G9) generalised, reported only:
N_max = (ρ* + c_L)/(h c_H + (1 − h) c_L), c_k = f_k[κ(T_k − δ) + τ0]; the light station binds.

## The cells

Heavy = configuration C (146 B, 50 frames/s); light = configuration D (173 B, 12.5 frames/s).
802.11a 6 Mb/s (W 16) and 802.11b 1 Mb/s (W 32), the standard's constants and 36 B of overhead;
25 % or 75 % heavy; ε = 2 % or 5 %. Each class uses the designated source (a fresh instant in each
of its own periods). At N the heavy count is round(h·N), nodes 0 … n_H − 1.

## The scenario gate (`ns3/verify_mixed_twin.py`, run before this registration)

`authbc-links-mixed.cc` is the audit twin plus the heavy class. With the class off it gives the
audit twin's output file byte for byte; with every node in a heavy class equal to the light one
it gives it again (apart from the lines naming the heavy class). 9 of 9 cell-seeds identical both
ways (C, D, Pb1D × seeds 1–3; `results/raw/links_mixed_identity.csv`).

## Development evidence, seen before registering (not validation)

Rule A's event simulation with a rate and airtime per station (`analysis/mixed_event.py`, 10 seeds,
20 s): the root was −2.62 … −0.98 % against it at 802.11a and +0.75 … +4.46 % at 802.11b. The
802.11b crossings lie at N ≈ 9–20, where (G25) is near its stated limit (about 8 or more other
stations). Nothing was changed after seeing this.

## The predictions (`results/raw/umix_predictions.csv`)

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

## The registered test

* **U-MIX-1 (scored, 8 cells):** the total delivery crossing of 1 − ε in ns-3 (30 seeds per node
  count, seven node counts by U-G25H's rule around a 5-seed pilot crossing, UG25's straight-line
  crossing of the mean) lies within **±5 %** of the root above. Held per cell.
* **Reported, not scored:** per-class delivery at every node count run; the error of the mixed
  (G9) and of the Poisson root; which class loses more (the model: the light class).
* No tolerance is changed after a run. A failure is reported as registered.
* Seeds 1–30; 20 s per run; nothing in the frozen scenario or its results is touched.

## Outcome (2026-12-01; written after the runs, the registration above unchanged)

**U-MIX-1 held on 8 of 8 cells** (`results/raw/umix_scored.csv`; independent recompute
`analysis/independent/umix_recompute.py`, 64/64). Root − ns-3: MIXAH25E2 −1.18 %, MIXAH25E5
−2.44 %, MIXAH75E2 −3.18 %, MIXAH75E5 −2.66 %, MIXBH25E2 +1.67 %, MIXBH25E5 +1.06 %, MIXBH75E2
+0.60 %, MIXBH75E5 +1.58 %. Conservative at 802.11a, optimistic at 802.11b, as the development
evidence showed. Reported: (G9) mixed −10.7 … −16.3 % at 802.11b, within 5 % at 802.11a; Poisson
root −2.3 … −7.8 %; the light class loses more in ns-3 in 8 of 8 cells, as the model says.

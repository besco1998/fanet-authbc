# HS2 — the four-radio delivery curve below the crossing, at W1ad's setup

*Drafted 2026-12-10, from Mohamed's plan `docs/revision/2026-12-09_W1ad_HS2_plan.md` §5. Not tagged;
nothing runs before Mohamed approves it. **HS2 runs only after W1ad (`predictions/W1ad.md`) gives
a valid session**, at that session's powers. Main open item W1.*

* **Why.**
  * The four-radio hardware has been measured only near the crossings: A29–A32 and P9–P9.75, in
    W1h, W1j, W1k, W1n and W1ac.
  * On 2026-12-04 Mohamed asked for hardware delivery curves across the node range, as ns-3 gives in
    Fig. 5. HS1 (`predictions/V1b.md`) gave one, but with **three** radios and N/3 nodes per board,
    so it cannot be drawn through the four-radio diamonds.
* **What HS2 measures:** the four-radio curve from low N up to the crossing, **under W1f's
  mapping**, so that it passes through the diamonds.
* **The mapping is W1f's** (`dsss_w1f.board_rate`): each board contends with the load of N − 1
  nodes, so it sends (N − 1)/3 × the per-node rate (per-record 50 frames/s, AUTHBC 12.5). It is
  **not** N/4: that was HS1's style, and the plan's first prompt said so in error.
* **Mohamed's decisions (2026-12-10):**
  * the plan's §5, approved with this Stage 0;
  * **another evening's preflight** is one W1ac-style step at W1ad's session powers, GO on the
    preflight's checks at 1.5×, with no power change;
  * HS2 follows W1ad the same evening if time allows.

**Code at this commit.**
* `analysis/dsss_hs2.py` (sha256 `9165a483ee98…`), tested by `tests/test_hs2.py` (71 tests).
* It reuses, unchanged:
  * `dsss_w1f`'s mapping, model and reducer;
  * `dsss_w1aa`'s checks, preflight and readings;
  * `dsss_w1t`'s gate and bracket;
  * `dsss_w1ab`'s timing row;
  * `dsss_w1ac`'s departure rule;
  * `dsss_w1ad`'s score, for W1ad's four points.
* **Known answers** (`tests/test_hs2.py`):
  * W1ac's run 1 read as an HS2 run: gate GO 1.268×, valid without V5, HS2-1 held at A29, A30, P9
    and P9.25;
  * HS2-1's estimator equals an independent recount from the committed window CSV;
  * W1ab's run 1 is STOPPED;
  * W1ac's step 4 reads as preflight GO and its step 1 as NO-GO (1.571×).

## The points

**The model is W1f's, unchanged:** `oq.run(4, …)`, four identical standard-DCF stations, no
capture, 30 seeds. The column was recomputed through the module and agrees with the plan's §5.1 at
13/13 points within 0.02 SE. Predictions: `results/raw/hs2_predictions.csv`
(`c1bd84497319f9d1708e6cf7e39f9010d3c5a8c1aefb41d22f32992f70e68ed9`).

| point | run | frames/s per board | u | model delivery (SE) | model loss | HS2-1 band (loss) | scored |
|---|---|---|---|---|---|---|---|
| A10 | L | 37.5 | 0.2871 | 0.99768 (0.00019) | 0.2316 % |  | reported |
| P3 | L | 33.333 | 0.2264 | 0.99850 (0.00019) | 0.1502 % |  | reported |
| A13 | L | 50 | 0.3828 | 0.99670 (0.00025) | 0.3298 % |  | reported |
| P4 | L | 50 | 0.3396 | 0.99709 (0.00024) | 0.2912 % |  | reported |
| A16 | L | 62.5 | 0.4785 | 0.99425 (0.00029) | 0.5754 % | 0.1726–0.8056 % | yes |
| P5 | L | 66.667 | 0.4528 | 0.99447 (0.00027) | 0.5534 % | 0.166–0.7748 % | yes |
| A19 | M | 75 | 0.5742 | 0.99095 (0.00031) | 0.9046 % | 0.2714–1.2664 % | yes |
| P6 | M | 83.333 | 0.566 | 0.99140 (0.00027) | 0.8598 % | 0.2579–1.2037 % | yes |
| A22 | M | 87.5 | 0.6699 | 0.98650 (0.00037) | 1.3498 % | 0.4049–1.8897 % | yes |
| P7 | M | 100 | 0.6792 | 0.98564 (0.00034) | 1.4363 % | 0.4309–2.0108 % | yes |
| A25 | M | 100 | 0.7656 | 0.97937 (0.00037) | 2.0626 % | 0.6188–2.8876 % | yes |
| P8 | M | 116.667 | 0.7924 | 0.97601 (0.00040) | 2.3986 % | 0.7196–3.358 % | yes |
| A28 | M | 112.5 | 0.8613 | 0.96551 (0.00038) | 3.4487 % | 1.0346–4.8282 % | yes |
| A29 | W1ad | 116.667 | 0.8932 | 0.95693 (0.00050) | 4.3068 % | 1.292–6.0295 % | yes |
| A30 | W1ad | 120.833 | 0.9251 | 0.94313 (0.00049) | 5.6871 % | 1.7061–7.9619 % | yes |
| P9 | W1ad | 133.333 | 0.9056 | 0.94737 (0.00046) | 5.2626 % | 1.5788–7.3676 % | yes |
| P9.25 | W1ad | 137.5 | 0.9339 | 0.93309 (0.00047) | 6.6912 % | 2.0074–9.3677 % | yes |

* **The scored set** is every point with model loss ≥ 0.5 % and u < 0.95: nine HS2 points plus W1ad's
  A29, A30, P9 and P9.25.
  * Below 0.5 % the background (about 0.09 %, W1ac 0.0909 %) is a fifth of the signal or more.
  * At u ≥ 0.95 (A31 0.957, P9.5 0.962) the boards' queues start to grow.
  * The low points are run and reported; they draw the top of the curve.
* **The limit past the crossing.** The offered load reaches 1.0 at AUTHBC N = 32.35 and per-record
  N = 9.83, and 0.95 at 30.78 and 9.39. Beyond that the four boards are in overload: their queues
  grow and the senders fall short of their rate, as HS1's P12 and P13 had 0/4 usable windows.
  **Past the crossing the four-radio curve cannot be measured. This is a stated limit, not a gap
  to fill.**

## Setup

* **W1ad's setup, unchanged:**
  * the four boards, the layout, channel 11, 802.11b at 1 Mb/s, frame burst 0;
  * node 4 (the TP-Link on the Pi 3 B+) at **T70 in every window**;
  * the live stop and the departure rule (`# watch: 4`);
  * launch order 2, 1, 3, 4.
* **The powers are W1ad's session powers** (the P of W1ad's valid long run), with **no tuning.**
* **No board is moved or rebooted** between W1ad and HS2.
* **The same evening:** HS2-L starts after W1ad's session is scored. No preflight: the boards have
  just completed a valid session at these powers.
* **Another evening** (Mohamed): first one W1ac-style step at W1ad's session powers:
  * plan `experiments/channel24/plan_hs2_preflight.txt` at the tracked powers
    (`361d67a9223407151c1dad1830e33f5d4de4ddd1d14cb957653d93cf3d5b63be`), generated at P;
  * read by `dsss_hs2.py --preflight <dir> --powers P`;
  * **GO** on the preflight's seven checks with the spread at **1.5×**, plus T70 read back;
  * **RETRY** once (F129's 6 Mb/s, or a departure); a second is NO-GO;
  * **NO-GO** (the spread above 1.5× included): HS2 does not run that evening. I ask Mohamed;
    there is no power change.
  * Before it, Mohamed confirms that no board has moved; the boards are read as at W1ad's tag.

## The runs

Two runs, **each a fresh join**, so that every join stays inside what has been seen to hold
(W1ab's departure came 13.7 minutes after its join; W1ac's run held 25.7).

| run | points (in order) | windows | about |
|---|---|---|---|
| HS2-L | A10, P3, A13, P4, A16, P5 | 42 | 21 min |
| HS2-M | A19, P6, A22, P7, A25, P8, A28 | 47 | 23.5 min |

* **Each run, in order:**
  1. rate checks R1–R4;
  2. the gate's four G31 windows;
  3. the points in W1f's order (the designs alternate, each ascending), four windows of 30 s
     each, then a control (B1–B4 in turn);
  4. rate checks R1–R4.
* Node 4 at T70 in every window.
* **The plans** are generated by `dsss_hs2.py --plan L|M --powers P` at W1ad's session powers. The
  tracked copies are at W1ad's P₀:
  * `plan_hs2_l.txt` (`5ad5b9370a02516e0e635cfe5a8b88e833c8de4541ae2009b04028715313f55a`);
  * `plan_hs2_m.txt` (`c5f9f2d7bed2ffb4fe10e242914cb17b6bd058f21a923729e46181e56625b098`).

  The scorer refuses a plan copy that is not the plan generated for its powers.
* **Read by** `dsss_hs2.py --score <dir> --part L|M --powers P`, as W1ac reads a run:
  * **STOPPED** (exit 7): node 4 left the cell; void, the next run of the same part;
  * **gate ABORT** (exit 6): the run's own four G31 windows not usable or not within **1.5×**;
    void, the next run of the same part;
  * **gate GO** (exit 0): the run's points, scored once.
* **K = 2 runs per part,** departures and ABORTs counted together.
* **A void after GO** (a validity row failing) ends that part. Its points are never quoted as
  measured, and HS2-2 is then not determined. The plan does not say what such a run means; this
  is my rule, the conservative one, stated for Mohamed.

## Validity (each HS2 run)

W1ac's rows, **without V5** (an HS2 run has no A31). The run is valid only if all of these hold:
* the bracket: R1–R4 before and after, in 1 900–2 600 µs, with no under-voltage and node 4's rules
  held;
* the background ≤ 1 %;
* no throttle bit;
* one cell (each Pi reached the other two; node 4 the Pis' cell and all three Pis at 1 Mb/s fixed);
* frame burst 0;
* each Pi's power at P, then the restore;
* **T70 read back in every window.**

The per-sender spread at each point is reported instead of V5.

## Scored

* **HS2-1, at each of the 13 scored points:** the measured contention loss lies within **0.3–1.4×
  the model's loss.**
  * The measured loss is the mean loss of the usable windows minus the background b, with b from
    the same session's controls. This is **W1f-3's estimator and W1f-3's band for N = 4
    contention, unchanged** (W1e and W1f used it before); neither is fitted to anything here.
  * Held if the point estimate lies in the band. The 95 % t interval over the windows is reported.
  * A point needs **three usable windows.** With fewer it is not scored, and it is a **miss** for
    HS2-2, so a short run cannot raise the count.
  * **W1ad's A29, A30, P9 and P9.25** are read from W1ad's session and its own b
    (`dsss_hs2.py --summary`). They are registered here, before W1ad runs.
* **HS2-2:** HS2-1 holds at **at least 11 of the 13 scored points.**
  * It is determined only if W1ad's session and both HS2 runs used are valid; otherwise it is "not
    determined".

### HS2-2's power (Law 6), estimated before registering the count

`dsss_hs2.py --power` → `results/raw/hs2_power.csv`
(`95fc75353277e0fdf741122b0cd9cda03537d61489ce749c3a66b667fb6b24d3`). It is a seeded simulation of
the 13 estimates:
* **the windows' scatter** from W1j's and W1ac's 16 point-sessions: overdispersion over binomial
  φ = 4.5 pooled, 15.2 the largest seen;
* **a session effect and a point effect,** SD 0.05 each (W1j against W1ac);
* **the background's error** from its controls.

| true measured/model ratio | P(≥ 11 of 13), φ 4.5 | φ 15.2 |
|---|---|---|
| **expected:** the trend fitted on W1f-3 and W1j/W1ac (0.85× at u 0.45 → 0.72× at 0.93) | 1.000 | 1.000 |
| the model right (1.0×) | 1.000 | 1.000 |
| W1e's three-radio excess (1.3× at low load → 0.75× at the crossing) | 0.989 | 0.951 |
| near the lower edge (0.4×) | 0.776 | 0.673 |
| near the upper edge (1.25×) | 0.924 | 0.776 |
| the hardware loses far less (0.25×) | 0.003 | 0.002 |
| the hardware loses far more (1.6×) | 0.000 | 0.000 |

* **The count of 11 is resolvable,** so it is kept as the plan set it. It holds with probability
  ≥ 0.95 under every central reading, and fails with probability ≥ 0.996 when the hardware is
  outside the band by a clear margin.
* **What it can and cannot tell, stated plainly.** HS2-2 rejects gross disagreement: the hardware
  losing a quarter of the model's loss or less, or 1.6× or more. **It cannot tell a hardware loss
  0.7× of the model's from one equal to it,** because W1f-3's band is that wide. The shape of the
  curve, the measured/model ratio at each point, is reported, not scored.

## Reported, never scored

* The four low points (P3, P4, A10, A13), with the same estimator.
* **The measured/model ratio at every point,** and its 95 % t interval.
* **The per-sender losses and spread at each point;** each sender's signal at each Pi, from its
  rate checks (the standing rule). The TP-Link's reads are not signal levels (F148).
* W1ac's readings (c), the TP-Link's rate checks, and (d), each run's departure.

## The figure

The four-radio curve (HS2's points and W1ad's, each labelled by its run) goes into Fig. 5. It is
**drawn through the W1j–W1ad diamonds and never joined to ns-3's or the model's curve of N real
stations:** four boards emulating N nodes are not N stations. A void run's points are not drawn as
measured.

## My expectations `[agent]`

* **HS2-2 holds: about 90 %.** The power table gives ≥ 0.95 under every central reading. I lower it
  for what the simulation leaves out: a join-state shift of the TP-Link (F148), or a low-load
  effect not seen with four radios.
* **The measured/model ratio falls with load,** from about 0.85× at the lowest scored points to
  about 0.72× at W1ad's points, as W1f-3 (0.86×, 0.75×, 0.65× at u 0.50, 0.70, 0.85) and W1j/W1ac
  (0.66–0.81×) suggest.
  * **It is below 1 at ≥ 11 of the 13 scored points: about 70 %** (reported, not scored).
  * The plan's §5.5 put the risk at the lowest scored points, from W1e's three-radio excess.
    **W1f-3 found that excess did not recur with four radios** (0.86× at u 0.50), so I do not expect
    it. If it comes, it is most likely at P5 and A16.
* **A departure in a given HS2 run: about 25 %.** The runs are shorter than a long run (21 and 23.5
  minutes against W1ab's departure at 13.7).
* **Both parts give a valid run within K = 2: about 65 %.**

## Disclosure

* **Known before this registration:** everything up to W1ac's outcome, including W1ac's A29–P9.75
  at 0.66–0.76× of the model, W1j's at 0.71–0.81×, and W1f-3's 0.65–0.86×. The expected ratios
  above come from them. The band and the count do not: they are W1f-3's band and the plan's count,
  checked here for power.
* **W1ad's four crossing-region points are scored twice:** for W1ad's crossings, and here for
  HS2-1. Both readings are registered before W1ad runs.
* **HS2's powers are selected by W1ad's tuning** (its session's P), not fixed here. The tuning
  selects a join as well as a P (W1ac). Each HS2 run is a fresh join, and its own gate decides.
* **Mohamed's plan, checked at Stage 0 (2026-12-10).** None of these changes a band or a count:
  1. its §2 put u = 1 at AUTHBC N ≈ 30.5; the module gives 32.35 (u = 0.95 at 30.78);
  2. its §3 named `analysis/hw_preflight.py`, which has no T70 lines and no live stop. Mohamed
     decided the preflight rule above;
  3. its §5.3 gave 44–48 windows per run; the runs are 42 and 47;
  4. its §5.5 drew the low-load risk from W1e's three radios; W1f-3's four-radio result is used
     here.
* **Not in the plan, added here and flagged:**
  * a void HS2 run after GO leaves HS2-2 not determined;
  * the preflight's spread failure is NO-GO, not a tuning step;
  * HS2-M runs whatever HS2-L's outcome (each part has its own K = 2), so its points are measured
    even when HS2-2 cannot be determined; `--summary` runs only when both parts reached a gate GO.
* **The run script** (private, `~/.authbc_hw_tools/run_hs2.sh`, never committed):
  * HS2-L then HS2-M, each a fresh join at W1ad's session powers, K = 2 each;
  * it refuses to start without W1ad's valid outcome, or if the code, kit or plans differ from
    `prereg-HS2`;
  * its stub test covers the refusals, the preflight's exits and K counting per part;
  * it holds no credentials.

---

## Outcome (appended 2026-12-10, after both runs and the summary were scored)

**Verdict: HS2-2 held, 13 of 13.**
* HS2 ran the same morning as W1ad's valid session, at its powers `1:800,2:auto,3:auto,4:auto`,
  with no preflight, as registered.
* **HS2-L and HS2-M were each valid at their first run:** gate GO, no departure, every validity row
  held. K was not used.
* HS2-1 held at all 13 scored points.

| run | launched | windows | join (BSSID) | gate | background | node 4 in the cell | verdict |
|---|---|---|---|---|---|---|---|
| HS2-L `hs2_2026-12-10_L_run1` | 09:20:37 | 09:22:35–09:43:35 | 09:22:24 (`06:50:dd:7d:eb:ea`) | **GO 1.347×** | 0.101 % (6 controls) | 42/42, 20.7 min | **valid** |
| HS2-M `hs2_2026-12-10_M_run1` | 09:44:40 | 09:46:37–10:10:07 | 09:46:26 (`4e:27:71:3b:89:db`) | **GO 1.299×** | 0.0736 % (7 controls) | 47/47, 23.2 min | **valid** |

* **Plans:** `5ad5b9370a02` and `c5f9f2d7bed2`, the tracked plans, since P = P₀.
* **Gate losses** (G31, pi-A / pi-B / Pi 3 B / TP-Link):
  * L: 5.25 / 6.64 / 4.93 / 5.00 %;
  * M: 5.14 / 6.29 / 5.15 / 4.85 %.
* **Validity, both runs:**
  * every rate check in band. L before 2 019.7 / 2 024.8 / 2 226.6 / 2 115.1 µs, after
    2 021.7 / 2 031.0 / 2 230.5 / 2 113.8. M before 2 019.5 / 2 031.3 / 2 235.5 / 2 115.8, after
    2 017.2 / 2 025.9 / 2 212.8 / 2 116.3;
  * `0x0` in every window;
  * one cell at 1 Mb/s fixed, with each Pi reaching the other two;
  * frame burst 0;
  * powers at P, then the restore;
  * **T70 read back 42/42 and 47/47.**
* **Boots:** as registered, with node 4 on `9aca5c12` in every window.
* **Scored once:**
  * `results/raw/hs2_hs2_2026-12-10_{L,M}_run1.csv`;
  * per window, `results/hw/channel24/hs2_2026-12-10_{L,M}_run1_windows.csv`;
  * the summary, `results/raw/hs2_summary_w1ad_2026-12-10_run1.csv`.

**HS2-1 at the 13 scored points** (contention loss = mean loss of the usable windows − that
session's b; 4/4 windows usable everywhere):

| point | run | u | measured loss | model loss | measured/model | 95 % t interval | band | HS2-1 |
|---|---|---|---|---|---|---|---|---|
| P5 | L | 0.4528 | 0.4959 % | 0.5534 % | 0.896 | 0.199–0.793 % | 0.166–0.775 % | held |
| A16 | L | 0.4785 | 0.5748 % | 0.5754 % | 0.999 | 0.441–0.709 % | 0.173–0.806 % | held |
| P6 | M | 0.5660 | 0.8288 % | 0.8598 % | 0.964 | 0.685–0.973 % | 0.258–1.204 % | held |
| A19 | M | 0.5742 | 0.8140 % | 0.9046 % | 0.900 | 0.705–0.923 % | 0.271–1.266 % | held |
| A22 | M | 0.6699 | 1.1472 % | 1.3498 % | 0.850 | 1.078–1.217 % | 0.405–1.890 % | held |
| P7 | M | 0.6792 | 1.2058 % | 1.4363 % | 0.839 | 1.137–1.274 % | 0.431–2.011 % | held |
| A25 | M | 0.7656 | 1.6669 % | 2.0626 % | 0.808 | 1.419–1.915 % | 0.619–2.888 % | held |
| P8 | M | 0.7924 | 2.0284 % | 2.3986 % | 0.846 | 1.725–2.332 % | 0.720–3.358 % | held |
| A28 | M | 0.8613 | 2.5123 % | 3.4487 % | 0.728 | 2.279–2.746 % | 1.035–4.828 % | held |
| A29 | W1ad | 0.8932 | 3.2105 % | 4.3068 % | 0.745 | 2.950–3.471 % | 1.292–6.030 % | held |
| P9 | W1ad | 0.9056 | 3.7239 % | 5.2626 % | 0.708 | 3.218–4.230 % | 1.579–7.368 % | held |
| A30 | W1ad | 0.9251 | 4.1998 % | 5.6871 % | 0.738 | 3.750–4.649 % | 1.706–7.962 % | held |
| P9.25 | W1ad | 0.9339 | 4.7035 % | 6.6912 % | 0.703 | 4.386–5.021 % | 2.007–9.368 % | held |

**HS2-2: 13 of 13, held** (≥ 11 needed; all three sessions valid, so it is determined).

**Reported, never scored.**
* **The four low points (HS2-L):**

  | point | u | measured loss | model loss | measured/model | 95 % t interval |
  |---|---|---|---|---|---|
  | P3 | 0.2264 | 0.1662 % | 0.1502 % | 1.106 | 0.096–0.236 % |
  | A10 | 0.2871 | 0.2601 % | 0.2316 % | 1.123 | 0.081–0.439 % |
  | P4 | 0.3396 | 0.2418 % | 0.2912 % | 0.830 | 0.043–0.441 % |
  | A13 | 0.3828 | 0.4407 % | 0.3298 % | **1.336** | 0.332–0.549 % |

  At these points the signal is two to four times the background (about 0.1 %). Three of the four
  lie above the model. A13's interval only just reaches down to the model's value. **A mild
  low-load excess, like W1e's three-radio one, may be present.** W1f-3 had not seen it with four
  radios. It is not scored, and four points with intervals this wide cannot settle it.
* **The shape of the curve** (a fit made after the fact, over the 13 scored points): measured/model
  = 1.209 − 0.526·u.
  * At u 0.45 it gives 0.97, against the registered trend's 0.85.
  * At u 0.93 it gives 0.72, the same as the trend.
  * So the hardware loses about what the model says at light load, and progressively less as
    collisions become frequent.
  * That is consistent with capture, to which the crossings' shift was attributed (F132). **HS2
    does not test that cause.**
* **The per-sender spread at each of HS2's 13 points:** 1.30–3.00× at the four low points, and
  1.57–2.81× at the nine scored ones. The TP-Link loses least at all 13. pi-B loses most at 11; at
  P4 it is the Pi 3 B, and at P5 the two tie at the printed precision.
* **Signal at each Pi** (from the rate checks; L | M):

  | receiver | from pi-A | from pi-B | from Pi 3 B |
  |---|---|---|---|
  | pi-A | | −49.5 / −48.5 | −53.5 / −54.0 |
  | pi-B | −42.5 / −43.0 | | −57.0 / −57.5 |
  | Pi 3 B | −46.5 / −47.0 | −56.5 / −58.0 | |

  The TP-Link's reads are not signal levels (F148).
* **Reading (c), the TP-Link's rate checks:** L 2 115.1 / 2 113.8 µs, M 2 115.8 / 2 116.3 µs, all
  inside 2 097–2 137.
* **Reading (d), departures: none.** The live stop was armed (`# watch: 4` in both plan copies)
  and never fired, and no "no count" line was logged. The fewest frames a Pi received from node 4
  in a window it sent in were:
  * L: 730, at pi-A in window 13_P3, where node 4 sends 33 frames/s;
  * M: 1 098, at pi-B in window 27_B4.

  The trigger is 0.

**Registered expectations against the result:**

| expectation | stated | result |
|---|---|---|
| HS2-2 holds | about 90 % | held, 13/13 |
| the ratio below 1 at ≥ 11 of 13 scored points | about 70 % | 13/13 (A16 at 0.999, effectively 1) |
| the ratio falls with load, about 0.85× → 0.72× | expected | it falls, from 0.90–1.00 to 0.70–0.75; it starts higher than expected |
| low-load excess not expected; if any, at P5/A16 | expected | none at P5/A16 (0.90, 1.00); possibly at the unscored A13 (1.34) |
| a departure in a given HS2 run | about 25 % | none, in 2 runs |
| both parts valid within K = 2 | about 65 % | both at run 1 |

**Checks on the result (Validate-Results).**
* **Stated before each score** (to Mohamed, during the runs):
  * HS2-L: A16 about 0.84× and P5 about 0.85×. **Measured 0.999 and 0.896:** inside the bands,
    but A16 above my estimate.
  * HS2-M: 0.8–0.95× at its seven points. **Measured 0.73–0.96:** P6 (0.964) was above that
    range and A28 (0.728) below it. Both were inside their bands.
* **An independent recount** from the raw `tx_`/`rx_` files (a separate script that imports no
  project code) gave every scored and reported point and all three backgrounds to the printed
  digit. A16 and A30 differ by 1e-6, because the scorer reads the windows CSV's six-digit fractions.
* **Re-scores** of both runs and a re-run of the summary gave byte-identical files.
* **Coverage:** the count is 13 = 4 (W1ad) + 2 (L) + 7 (M), plus 4 reported points. Each run's
  validity was read from its own score.
* Code, kit and plans are unchanged since `prereg-HS2`.

**What HS2 shows, and its limits.**
* **The four-radio hardware follows the model within W1f-3's band at every scored point** from
  u 0.45 to the crossing. That is 13 of 13, in three valid sessions on one morning.
* **What HS2-2 cannot tell** (registered): a hardware loss of 0.7× the model's from one equal to
  it. The measured/model ratios, 0.70–1.00, show where in the band the hardware sits.
* **Past the crossing, the curve cannot be measured** (u ≥ 0.95, registered). Below u 0.45 the
  signal is too close to the background to be scored.
* **One layout, one morning, four boards emulating N nodes:** 802.11b at 1 Mb/s. The curve is drawn
  through the four-radio diamonds and never joined to the curves of N real stations.

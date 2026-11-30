<!-- Snapshot of the Claude Doc 'Closed-form model: derivations, sources and validation against simulation', rev 16, exported 2026-11-30. The chart in Section 10.3 is not exported; its data are the UG25 table of docs/revision/2026-11-21_sending_pattern_and_capture.md. Read-only copy for the repository. -->

# Closed-form model: derivations, sources and validation against simulation

Nov 30, 2026 · @Mohamed Ashraf

## 1. Scope, notation and assumptions

The model predicts the largest swarm N\_max whose authenticated telemetry frames meet a loss target ε, as a closed-form function of the frame design, the link and the access rule. This document gives every equation (G1–G25) with its derivation and source, then scores each against simulation. No result of the seminar or the journal draft enters a derivation; the simulation results are used only to test.

**System.** N drones in one collision domain, each sending records at Λ records/s, packed b per frame, so each sends f = Λ/b frames/s by broadcast (no ACK, no retry). Every drone is a receiver. A frame of b records is self-verifying: it carries its own authenticator.

| Symbol | Meaning | Unit |
| --- | --- | --- |
| N, f, ν = (N − 1)f | stations, frames/s per station, start rate of the other stations | –, 1/s, 1/s |
| Λ, b, D′ | records/s per station, records per frame, deadline net of delays | 1/s, –, s |
| ℓ, T\_f | frame length (payload), frame airtime | B, µs |
| W, σ, DIFS, δ | contention window, slot, DIFS, detection (vulnerable) time | –, µs, µs, µs |
| ε, p | loss target, loss probability of a frame | – |
| Φ, Ψ, Β | cost per frame, cost per record, budget of a resource | resource units |
| a, γ, η, K̄ | busy-medium share, DIFS-gap share, immediate starts per countdown, mean co-waiting frames | – |
| q, ℓ\_ij | capture probability, loss on a link with no other sender | – |

**Constants used.** 802.11a OFDM 6 Mb/s: σ = 9 µs, DIFS = 34 µs, W = 16, δ = 4 µs. 802.11b DSSS 1 Mb/s: σ = 20 µs, DIFS = 50 µs, W = 32. Lower-layer overhead 36 B (LLC + MAC header + FCS, packet socket, no IP/UDP).

**Assumptions of the base model, each lifted later where marked.**

1. One collision domain: every station senses every other (hidden stations: Section 11).
2. Broadcast DCF with a constant window, rule set A (Section 4).
3. Poisson starts from the other stations (lifted for periodic senders by G25, Section 8; for 2–5 stations by the finite-station form, Section 9).
4. No capture: overlapping frames are both lost (lifted by G22–G24a, Section 7).
5. Loss is the same for every receiver (lifted per sender by G24).

## 2. Where each equation comes from

Every equation extends a published model family; the new part is that the authentication design sets the frame length and rate that the contention model takes as given. The survey groups the literature into nine families (A–I); five supply the equations below. Reference keys point to Section 12.

| Equation | What it gives | Builds on | What is new here |
| --- | --- | --- | --- |
| G2, airtime | cost per record, T\_f = Φ\_T + Ψ\_T b | frame aggregation and overhead accounting \[A1\] \[A2\] \[A3\]; 802.11 PHY timing \[S1\] | the authenticator moved between the per-frame and per-record columns |
| G3 | channel budget for any access protocol | ALOHA \[E1\], CSMA with a vulnerable period \[D1\] | one form, ν\* = Β/(Φ + Ψb), for ALOHA, CSMA, scheduled access and DCF |
| G4–G5 | broadcast DCF loss | broadcast DCF \[D4\] \[D5\]; unsaturated DCF \[D3\] \[D6\]; busy-medium share \[D8\] Eq. (6); per-cycle tie rule \[D7\] | three mechanisms (tie, DIFS gap, detection window) with immediate access kept, closed form for K̄ |
| G6–G9 | explicit capacity with two constants | first-order expansion of G5 | ρ\* and τ₀ from W, σ, DIFS, δ, ε only; nothing fitted |
| G10–G15 | capacity against batch and deadline | G3 with f = Λ/b; freshness \[B1\] \[B4\] | saturation form N\_∞·b/(b + β); two regimes |
| G16–G21 | design rules | ARQ packet sizing \[A3\]; LoRa airtime and duty cycle \[E2\] \[E12\] | each rule as a consequence of G10 |
| G22–G24 | capture | Rayleigh capture \[S3\]; capture in LoRa and 802.11 \[E3\] \[E7\] \[D13\] | half-duplex factor; every-sender criterion |
| G24a | worst sender in a window | expected maximum of normals \[S4\] | binomial definition plus closed form |
| G25 | periodic senders | N·D/D/1 queue \[S5\]; Brownian-bridge tail \[S6\] | ratio R scaling K̄ |
| Finite-station form | 2–5 stations | binomial co-waiting count; \[D3\] tested and rejected at N = 2 | exact per-count tie probability |

Two gaps in the literature decide the structure. Stream-authentication models (family C) take the loss as given, and contention models (family D) take the frame as given; here the authentication design produces the loss. And the broadcast DCF models \[D4\] \[D5\] assume every frame backs off, while under 802.11 a frame that finds the medium idle is sent at once, so immediate access and the detection window must be modelled together.

## 3. Derivation 1: airtime and the cost of a frame

Every resource costs a fixed amount per frame plus a fixed amount per record, so one record costs Φ/b + Ψ (G2). The airtime is the case that matters most.

**Step 1, frame length.** A frame carries a header H, the authenticator (chain link L and signature g), one full key record s\_k and b − 1 delta-coded records s\_δ:

```latex
\ell(b) = H + L + g + s_k + (b-1)\,s_\delta = \underbrace{\bigl(H + L + g + s_k - s_\delta\bigr)}_{\Phi_B} + \underbrace{s_\delta}_{\Psi_B}\,b
```

**Step 2, airtime on the PHY.** From the IEEE 802.11 PHY clauses \[S1\], with ℓ\_o = 36 B of LLC, MAC header and FCS:

```latex
T_f^{\mathrm{OFDM}} = 20\,\mu\mathrm{s} + 4\,\mu\mathrm{s}\cdot\Bigl\lceil \frac{16 + 8(\ell+\ell_o) + 6}{N_{\mathrm{DBPS}}} \Bigr\rceil, \qquad
T_f^{\mathrm{DSSS}} = 192\,\mu\mathrm{s} + \frac{8(\ell+\ell_o)}{R}
```

At 6 Mb/s N\_DBPS = 24: a 173 B frame takes 20 + 4 × 71 = 304 µs and a 146 B frame 268 µs. At 802.11b 1 Mb/s with the long preamble a 173 B frame takes 192 + 1 672 = 1 864 µs. Ignoring the ceiling, both PHYs give an affine airtime:

```latex
T_f(b) = \Phi_T + \Psi_T\,b, \qquad \Phi_T = T_{\mathrm{pre}} + \frac{8(\ell_o + \Phi_B)}{R}, \qquad \Psi_T = \frac{8\Psi_B}{R}
```

**Step 3, cost per record.** Dividing by b:

```latex
C(b) = \frac{\Phi}{b} + \Psi \tag{G2}
```

| Resource | Per frame, Φ | Per record, Ψ | Budget Β |
| --- | --- | --- | --- |
| Airtime | Φ\_T | Ψ\_T | – |
| Channel | Φ\_X = Φ\_T + τ̂ | Ψ\_T | from the access protocol (G3) |
| Receiver processor | t\_dec,0 + t\_verify | t\_dec,1 + t\_hash | utilisation × cores |
| Duty cycle | Φ\_T | Ψ\_T | d per node |

**Reading.** A design choice only moves a cost between the two columns: one signature per frame moves g from Ψ to Φ; delta coding moves s\_k − s\_δ from Ψ to Φ. The batch size b then decides how much a Φ item costs per record.

**Sources.** Overhead accounting and aggregation: \[A1\] \[A2\] \[A3\]; secure-vehicular overhead: \[A4\] \[A5\]; PHY timing: \[S1\]. The 36 B overhead was a correction: an earlier version assumed 64 B (IP/UDP), which made every 802.11a frame 36 µs too long and produced a false 8 % gap against ns-3.

## 4. Derivation 2: broadcast loss probability (G3–G5)

Under broadcast DCF a frame is lost in three ways: it ties in the same backoff slot with a frame that waited with it, it starts at the end of a DIFS gap together with another, or another start falls inside its detection window. Summing the three gives (G5).

### 4.1 The channel budget for any access protocol

The channel reaches capacity when the loss p(ν) reaches ε. For each protocol that condition has the form

```latex
\nu^{*} = \frac{\mathrm{B}}{\Phi_X + \Psi_X\, b} \tag{G3}
```

| Access protocol | Loss | Β | Φ\_X | Ψ\_X | Source |
| --- | --- | --- | --- | --- | --- |
| Pure ALOHA | 1 − e^(−2νT\_f) | ℓ\_ε/2 | Φ\_T | Ψ\_T | \[E1\] |
| Slotted ALOHA | 1 − e^(−νT\_f) | ℓ\_ε | Φ\_T | Ψ\_T | \[E1\] |
| Ideal CSMA, detection time δ | 1 − e^(−2δν) | ℓ\_ε | 2δ | 0 | \[D1\] |
| Scheduled, guard T\_g | 0 while ν(T\_f + T\_g) ≤ 1 | 1 | Φ\_T + T\_g | Ψ\_T | – |
| 802.11 broadcast DCF | (G5) | ρ\*/κ | Φ\_T + τ̂ | Ψ\_T | this section |

Here ℓ\_ε = ln(1/(1 − ε)). For ALOHA, setting 1 − e^(−2νT\_f) = ε gives ν\* = ℓ\_ε/(2T\_f) directly, and T\_f = Φ\_T + Ψ\_T b. Under ALOHA only airtime matters; under ideal CSMA only the number of frames matters. DCF lies between, and τ̂ measures where.

### 4.2 Access rules (rule set A)

1. A frame that finds the medium idle for DIFS is sent at once (immediate access).
2. A frame that arrives in the DIFS after a busy period is sent at its end, without backoff.
3. A frame that arrives to a busy medium draws a counter uniformly from 0 … W − 1 and counts down idle slots.
4. A start cannot be sensed during its first δ.

These follow the DCF rules of the standard \[S1\]. ns-3.48 uses a variant (an idle-medium arrival waits DIFS from its own arrival); the two give capacities within 1 % (Section 10).

### 4.3 Three loads

```latex
a = \nu\,(T_f-\delta)\Bigl(1-\frac{p}{2}\Bigr), \qquad \gamma = \nu\cdot\mathrm{DIFS}, \qquad \eta = \nu\,\sigma\,\frac{W-1}{2}
```

- **a, the busy-medium share:** the probability that a frame arrives while the medium is busy. Each other start occupies T\_f − δ of sensed airtime; two collided frames share one busy period, so a fraction p/2 of starts adds no new busy time. This has the form of Hassan, Vu and Sakurai \[D8\], Eq. (6), p\_b = (N − 1)λT(1 − p\_dc/2), here with the detection time removed from T.
- **γ, the gap share:** the probability of arriving inside the DIFS that follows a busy period.
- **η:** the mean number of immediate-access frames that start while a deferred frame counts down its own mean backoff, σ(W − 1)/2.

### 4.4 The co-waiting count K̄ (G4)

Let M be the number of busy periods between a deferred frame's arrival and its own transmission, counting the one it arrived in. Each busy period brings a new deferred frames on average. By symmetry the tagged frame meets as many deferred frames that arrived before it as after it, so

```latex
\bar K = a\,(2\,\mathbb{E}[M] - 1)
```

The tagged frame is pushed back by immediate-access frames during its own countdown (η), by gap frames (γ per busy period) and by the half of its co-waiters that hold the smaller counter (K̄/2):

```latex
\mathbb{E}[M] = 1 + \eta + \gamma\,\mathbb{E}[M] + \tfrac{1}{2}\bar K
```

Substituting K̄ and solving:

```latex
\mathbb{E}[M]\,(1-\gamma-a) = 1+\eta-\frac{a}{2} \;\Longrightarrow\; \mathbb{E}[M] = \frac{1+\eta-a/2}{1-\gamma-a}
```

```latex
\bar K = a\Bigl(\frac{2+2\eta-a}{1-\gamma-a} - 1\Bigr) = \frac{a\,(1+\gamma+2\eta)}{1-\gamma-a} \tag{G4}
```

Check: with γ = η = 0, K̄ = a/(1 − a), the mean M/D/1 backlog. It is now derived, not assumed.

### 4.5 The tie term: exact per count, then averaged

**Lemma 1.** A deferred frame and k co-waiting frames each hold a counter uniform on 0 … W − 1, independently. The tagged frame survives the round only if none of the k drew its counter, so

```latex
P(\text{tie} \mid k) = 1 - \Bigl(1-\frac{1}{W}\Bigr)^{k}
```

This is the per-cycle rule of Tinnirello, Bianchi and Xiao \[D7\]. K is over-dispersed: a backlog behind a busy period is geometric, not Poisson. For K geometric on 0, 1, 2, … with mean K̄, write r = K̄/(1 + K̄) and x = 1 − 1/W; then E\[x^K\] = (1 − r)/(1 − rx), and

```latex
\mathbb{E}\bigl[P(\text{tie}\mid K)\bigr] = 1-\frac{1-r}{1-r+r/W} = \frac{\bar K / W}{1+\bar K/W} = \frac{\bar K}{W+\bar K}
```

exactly. A Poisson K would give 1 − e^(−K̄/W) instead. The tie term is the busy-medium share times this.

### 4.6 The gap and detection-window terms

- **Gap term.** A gap frame starts exactly at the end of DIFS. It collides with a newly deferred frame that drew counter 0 (probability a/W) or with another gap frame (γ). Counting the same pairs from the deferred frame's side doubles the first: γ(2a/W + γ).
- **Window term.** Any start followed within δ by another start costs both frames: 2δν. An immediate start that falls within δ before a backoff expiry is not sensed by the expiring station: a further 2δν·a.

### 4.7 The result

```latex
p(\nu) = \underbrace{\frac{a\,\bar K}{W+\bar K}}_{\text{same-slot tie}}
\;+\; \underbrace{\gamma\Bigl(\frac{2a}{W}+\gamma\Bigr)}_{\text{DIFS-gap start}}
\;+\; \underbrace{2\,\delta\,\nu\,(1+a)}_{\text{detection window}} \tag{G5}
```

a depends on p, so (G5) is solved by a short fixed-point iteration (two or three steps). The gap and window terms are first order; they overestimate above about 15 % loss, outside any useful target.

**Sources.** Broadcast DCF with a constant window: \[D4\] \[D5\] \[D6\]; unsaturated stations: \[D3\]; busy-medium share: \[D8\] Eq. (6); tie per cycle and freezing: \[D7\]; vulnerable period: \[D1\]; commercial backoff deviations: \[D16\].

## 5. Derivation 3: the two-constant law and the capacity law (G6–G10, G1)

Expanding (G5) to first order around its long-frame limit gives capacity explicitly, with two constants that depend only on W, σ, DIFS, δ and ε: N\_max − 1 = ρ\*/(f\[κ(T\_f − δ) + τ₀\]).

### 5.1 The long-frame limit and ρ\* (G6)

For frames long beside the protocol times, γ and η vanish beside a, so K̄ = a/(1 − a) and the tie term alone remains:

```latex
p_0(a) = \frac{a\,\frac{a}{1-a}}{W+\frac{a}{1-a}} = \frac{a^{2}}{W-(W-1)\,a}
```

Setting p₀(a) = ε gives the quadratic a² + ε(W − 1)a − εW = 0, whose positive root is the occupancy ceiling:

```latex
\rho^{*} = \frac{-\varepsilon\,(W-1) + \sqrt{\varepsilon^{2}(W-1)^{2} + 4\,\varepsilon\,W}}{2} \tag{G6}
```

### 5.2 The first-order correction and τ₀ (G7–G8)

The rest of (G5) is linear in ν to first order: p ≈ p₀(a) + c\_eff·ν. Each part of c\_eff is a derivative at γ = η = 0, a = ρ\*, with D = W − (W − 1)ρ\*:

1. **Tie term through γ.** ∂K̄/∂γ = a(2 − a)/(1 − a)² and ∂\[aK̄/(W + K̄)\]/∂K̄ = aW(1 − a)²/D², so the contribution per unit ν is ρ*²W(2 − ρ*)·DIFS/D².
2. **Tie term through η.** ∂K̄/∂η = 2a/(1 − a), which with η = νσ(W − 1)/2 gives ρ*²W(1 − ρ*)σ(W − 1)/D².
3. **Gap term.** First order of γ(2a/W + γ): 2ρ\*·DIFS/W.
4. **Window term.** 2δ(1 + ρ\*).

Adding 1 and 2 and regrouping:

```latex
c_{\mathrm{eff}} = \frac{\rho^{*2}\,W\,\bigl[(\mathrm{DIFS}+\sigma(W-1))(1-\rho^{*}) + \mathrm{DIFS}\bigr]}{\bigl(W-(W-1)\rho^{*}\bigr)^{2}} + \frac{2\rho^{*}\,\mathrm{DIFS}}{W} + 2\delta\,(1+\rho^{*}) \tag{G7}
```

At the loss target, p₀(a) + c\_eff·ν = ε = p₀(ρ\*). Expanding p₀ to first order, p₀′(ρ\*)(a − ρ\*) = −c\_eff·ν, so a = ρ\* − τ₀ν with

```latex
\tau_0 = \frac{c_{\mathrm{eff}}}{p_0'(\rho^{*})}, \qquad
p_0'(\rho^{*}) = \frac{2\rho^{*}\bigl(W-(W-1)\rho^{*}\bigr) + (W-1)\rho^{*2}}{\bigl(W-(W-1)\rho^{*}\bigr)^{2}} \tag{G8}
```

### 5.3 The explicit capacity (G9)

At the target a = νκ(T\_f − δ) with κ = 1 − ε/2. Equating with a = ρ\* − τ₀ν:

```latex
\nu^{*}\bigl[\kappa\,(T_f-\delta) + \tau_0\bigr] = \rho^{*}
\;\Longrightarrow\;
N_{\max} - 1 = \frac{\rho^{*}}{f\,\bigl[\kappa\,(T_f-\delta) + \tau_0\bigr]} \tag{G9}
```

In the notation of (G3), Β = ρ\*/κ and τ̂ = τ₀/κ − δ. τ₀ is the time, beyond its own airtime, that every frame effectively occupies.

| PHY | ε | ρ\* | τ₀ (µs) | Β = ρ\*/κ | τ̂ (µs) |
| --- | --- | --- | --- | --- | --- |
| 802.11a, W = 16 | 0.02 | 0.435 | 143 | 0.440 | 141 |
| 802.11a, W = 16 | 0.05 | 0.595 | 98 | 0.610 | 97 |
| 802.11a, W = 16 | 0.10 | 0.721 | 74 | 0.758 | 74 |
| 802.11b, W = 32 | 0.02 | 0.548 | 255 | 0.553 | 254 |
| 802.11b, W = 32 | 0.05 | 0.708 | 186 | 0.727 | 187 |
| 802.11b, W = 32 | 0.10 | 0.817 | 141 | 0.860 | 144 |

(G9) is first order in τ₀/T\_f. When the airtime is below about twice τ₀, use the root of (G5) instead.

### 5.4 The capacity law (G10, G1)

Substituting f = Λ/b into (G3), with N − 1 = ν\*/f:

```latex
N_{\max}(b) = 1 + \frac{\mathrm{B}\,b}{\Lambda\,(\Phi + \Psi\,b)} \tag{G10}
```

The deadline caps the batch at b ≤ ⌊Λ(D\_max − S\_q)⌋ and the frame size caps it at b\_M. Every shared resource j (channel, receiver processor) gives its own (G10), and the smallest binds:

```latex
N_{\max} = 1 + \min_{j}\ \frac{\mathrm{B}_j\, b^{*}}{\Lambda\,\bigl(\Phi_j + \Psi_j\, b^{*}\bigr)}, \qquad
b^{*} = \min\Bigl\{\bigl\lfloor \Lambda\,(D_{\max}-S_q) \bigr\rfloor,\ b_M\Bigr\} \tag{G1}
```

(G1) holds when b\* ≥ 1 and a self-verifying frame fits the link; otherwise no configuration exists.

**Sources.** The expansion is new here. The airtime-law form, capacity ∝ 1/(f(aT + c)), is that of the beacon-capacity studies \[D9\] \[D12\]; the constants there are fitted, here derived.

## 6. Derivation 4: batching gain and design rules (G11–G21)

Every design rule is one line of algebra on (G10). Batching multiplies capacity by Γ(b) = b(1 + β)/(b + β), where β = Φ/Ψ is the fixed cost of a frame measured in records.

### 6.1 Saturation form and the gain of batching (G11–G12)

Divide the numerator and denominator of (G10) by Ψ:

```latex
N_{\max}(b) - 1 = \frac{\mathrm{B}}{\Lambda\Psi}\cdot\frac{b}{b+\Phi/\Psi} = N_{\infty}\,\frac{b}{b+\beta}, \qquad N_{\infty} = \frac{\mathrm{B}}{\Lambda\,\Psi}, \quad \beta = \frac{\Phi}{\Psi} \tag{G11}
```

```latex
\Gamma(b) = \frac{N_{\max}(b)-1}{N_{\max}(1)-1} = \frac{b/(b+\beta)}{1/(1+\beta)} = \frac{b\,(1+\beta)}{b+\beta}, \qquad 1 \le \Gamma(b) < \min\{b,\ 1+\beta\} \tag{G12}
```

N\_∞ does not depend on anything per frame (header, chain link, per-frame signature). For the channel, β = (Φ\_T + τ̂)/Ψ\_T.

### 6.2 Deadline form, regimes and feasibility (G13–G15)

Freshness caps the batch at b = ΛD′. Substituting into (G10):

```latex
N_{\max} - 1 = \frac{\mathrm{B}\,\Lambda D'}{\Lambda(\Phi + \Psi\Lambda D')} = \frac{\mathrm{B}\,D'}{\Phi + \Psi\,\Lambda\,D'} \tag{G13}
```

```latex
D' = \frac{\Phi\,(N-1)}{\mathrm{B} - \Psi\,\Lambda\,(N-1)} \tag{G14}
```

| Regime | Condition | Capacity | Authenticator cost |
| --- | --- | --- | --- |
| Frame-limited | ΛD′ ≪ β | ΒD′/Φ | paid in full |
| Record-limited | ΛD′ ≫ β | Β/(ΨΛ) | free |

```latex
\Lambda\,D' \ge 1, \quad \Lambda\,D' \ge 2 \ \ (\text{for a batch}), \qquad M \ge \ell_{\min} = H_{\min}+L+g+s_{\min} \tag{G15}
```

### 6.3 The rules

**R1, placement.** Moving x bytes from per record to per frame lowers the cost per record by 8x(1 − 1/b)/R. Signing every record puts g in Ψ and divides N\_∞ by (s\_δ + g)/s\_δ.

**R2, price of the authenticator (G16).** With Φ\_auth = 8(L + g)/R, capacity relative to the same frame without it falls by

```latex
\pi(b) = 1 - \frac{\Phi-\Phi_{\mathrm{auth}}+\Psi b}{\Phi+\Psi b} = \frac{\Phi_{\mathrm{auth}}}{\Phi + \Psi\,b} \tag{G16}
```

**R3, key-record interval (G17).** With one key record in r frames, a dependent frame is usable only if its key frame also arrives. Averaged over the r frames, the per-frame target tightens to ε\_r ≈ 2ε/(r + 1) (exact at ε = 0.05: 0.034, 0.020, 0.011 for r = 2, 4, 8), while Φ falls by 8(1 − 1/r)(s\_k − s\_δ)/R. r > 1 raises capacity if and only if

```latex
\frac{\mathrm{B}(\varepsilon_r)}{\mathrm{B}(\varepsilon)} > \frac{\Phi_r + \Psi\,b}{\Phi + \Psi\,b} \tag{G17}
```

**R4, fragmentation (G18).** A unit split over n frames needs all n: (1 − ε\_n)^n = 1 − ε, so ε\_n = 1 − (1 − ε)^(1/n). For ALOHA, ℓ\_εn = ln(1/(1 − ε\_n)) = ℓ\_ε/n exactly. The per-transmission cost Φ₀ is paid n times:

```latex
N_{\max} - 1 = \frac{\mathrm{B}(\varepsilon_n)\,b}{\Lambda\,\bigl(n\,\Phi_0 + (\Phi-\Phi_0) + \Psi\,b\bigr)} \tag{G18}
```

**R5, best batch under bit errors (G19).** When the budget falls linearly, Β(b) = Β₀ − e₁b, maximise F(b) = (Β₀ − e₁b)b/(Φ + Ψb). Setting F′(b) = 0 and expanding, the b and b² terms from Β₀Ψ cancel:

```latex
\mathrm{B}_0\Phi - 2e_1\Phi\,b - e_1\Psi\,b^{2} = 0 \;\Longrightarrow\; b^{2} + 2\beta b - \frac{\mathrm{B}_0\beta}{e_1} = 0
```

```latex
b_{\mathrm{opt}} = \beta\left[\sqrt{1 + \frac{\mathrm{B}_0}{e_1\,\beta}}\; - 1\right] \tag{G19}
```

The batch to use is min{b\_D, b\_M, b\_opt}. For DCF, search over b with Β(ε\_c(b)), ε\_c(b) = 1 − (1 − ε)/(1 − ε\_b)^(8ℓ(b)).

**R6, duty-cycled links (G20).** A duty cycle d requires Λ(Φ\_T/b + Ψ\_T) ≤ d, a lower bound on b; the deadline gives the upper bound b ≤ ΛD′:

```latex
\frac{\Lambda\,\Phi_T}{d - \Lambda\,\Psi_T} \le b \le \Lambda\,D' \;\Longrightarrow\; D' \ge D_{\min} = \frac{\Phi_T}{d - \Lambda\,\Psi_T}, \quad \Lambda < \frac{d}{\Psi_T} \tag{G20}
```

On a pure-ALOHA LoRa link with C channels, each node occupies a fraction d of airtime, so 1 − e^(−2(N − 1)d/C) = ε gives N\_max = 1 + ⌊Cℓ\_ε/(2d)⌋ (survey model M32).

**R7, the binding resource (G21).** The channel binds before the receiver processor if and only if

```latex
\frac{\mathrm{B}_X}{\Phi_X + \Psi_X\,b} < \frac{\mathrm{B}_C}{\Phi_C + \Psi_C\,b} \tag{G21}
```

**R8, freshness at capacity.** With a key record in every frame the loss at capacity is ε; a peak age above the deadline needs ⌊(D\_max − S)Λ/b⌋ consecutive losses, probability ε to that power for independent losses.

**Sources.** Packet-size optimisation under errors \[A3\]; aggregation \[A1\] \[A2\]; age of information \[B1\] \[B4\]; stream authentication and key-record dependence \[C1\] \[C3\] \[C4\]; LoRa airtime and duty cycle \[E2\] \[E5\] \[E12\].

## 7. Derivation 5: capture and half-duplex (G22–G24a)

Capture enters as one input q: every law above holds with ε replaced by (ε − ℓ̄)/(1 − q̄), and q = 0 gives the capture-free lower bound.

### 7.1 Loss on a link (G22)

Let q\_ij be the probability that receiver i decodes sender j's frame given that it collided, and ℓ\_ij the loss on that link with no other sender. A frame is lost if it collided and was not captured, or if the link lost it alone:

```latex
p_{ij} = p_c(\nu)\,\bigl(1 - q_{ij}\bigr) + \ell_{ij} \tag{G22}
```

p\_c is the collision probability (G5). The two terms are added, not combined as 1 − (1 − ·)(1 − ·), because both are small at the target.

### 7.2 Half-duplex (G22a)

A transmitting station cannot receive. In a collision of k frames, k − 1 of the tagged frame's N − 1 receivers are themselves transmitting and decode nothing, so only N − k of them can capture:

```latex
\bar q_{\mathrm{eff}} = \bar q\,\frac{N-k}{N-1} \;\approx\; \bar q\,\frac{N-2}{N-1} \tag{G22a}
```

The factor is 0.99 at 140 stations, 0.89 at 10 and 2/3 at 4. About 95 % of collisions at capacity involve two frames, hence k ≈ 2. This factor was missing from the first version and was found by ns-3 (finding F138), not by the event check, which shared the omission.

### 7.3 Closed forms for q

With Rayleigh fading and equal mean power, signal S and interference I are exponential with the same mean, so P(S/I > θ) = 1/(1 + θ) \[S3\]. For k − 1 independent interferers the success probabilities multiply:

```latex
q = P\Bigl(S > \theta \sum_{m=1}^{k-1} I_m\Bigr) = \prod_{m=1}^{k-1}\frac{1}{1+\theta} = (1+\theta)^{-(k-1)}
```

| Channel | q for one interferer | Value |
| --- | --- | --- |
| Rayleigh, equal mean power | 1/(1 + θ) | 0.285 at θ = 4 dB; 0.091 at 10 dB |
| Rayleigh with path loss | E\_m\[1/(1 + θ(d\_ij/d\_im)^α)\] | average over interferer positions |
| No fading | P(d\_im > θ^(1/α)·d\_ij) | a step in the distance ratio |
| Rician | between the two; Marcum Q-function | air-to-air links \[G1\] \[G2\] |

The threshold θ and the lock-on rule (whether a later, stronger frame can be captured) belong to the receiver. They are read from ns-3's source or measured on hardware, not assumed.

### 7.4 Capacity with capture (G23, G24)

Average criterion: set the mean of (G22) to ε and solve for p\_c:

```latex
p_c(\nu^{*}) = \varepsilon' , \qquad \varepsilon' = \frac{\varepsilon - \bar\ell}{1 - \bar q_{\mathrm{eff}}} \tag{G23}
```

Every-sender criterion: each sender j must meet ε, so the binding sender sets the target:

```latex
\varepsilon_{w} = \min_{j}\ \frac{\varepsilon - \ell_j}{1 - q_j} \tag{G24}
```

(G6)–(G9) then apply with ε′ or ε\_w in place of ε.

### 7.5 The worst sender in a finite window (G24a)

(G24) is a long-run loss. Over a window τ each sender sends m = fτ frames, and the observed loss is p̂\_j = L\_j/m with L\_j \~ Binomial(m, p\_j). The worst observed sender is the maximum of N such proportions. Writing each as p̄ + Z\_j·√(p̄(1 − p̄)/m) with Z\_j standard normal:

```latex
p_{\mathrm{worst}}(\tau) = \mathbb{E}\Bigl[\max_{j}\ \hat p_j\Bigr] \;\approx\; \bar p + z_N \sqrt{\frac{\bar p\,(1-\bar p)}{f\,\tau}}, \qquad z_N = \mathbb{E}\bigl[\max_{j\le N} Z_j\bigr] \tag{G24a}
```

| N | 2 | 3 | 4 | 5 | 10 | 20 | 50 | 100 | 200 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| z\_N | 0.564 | 0.846 | 1.029 | 1.163 | 1.539 | 1.867 | 2.249 | 2.508 | 2.746 |
| √(2 ln N) | 1.177 | 1.482 | 1.665 | 1.794 | 2.146 | 2.448 | 2.797 | 3.035 | 3.255 |

z\_N is the expected maximum of N standard normals \[S4\], not its asymptote √(2 ln N), which is 60 % too high at N = 4. The approximation needs about 10 or more losses per window, and it treats senders as independent; shared collisions correlate them positively, which makes the true maximum slightly smaller.

**Sources.** Rayleigh capture \[S3\]; capture in LoRa and 802.11 \[E3\] \[E7\] \[D13\]; air-to-air fading \[G1\] \[G2\]; expected maxima of normal samples \[S4\].

## 8. Derivation 6: periodic senders (G25)

Telemetry timers send on a regular clock, which is less clustered than Poisson, so fewer frames wait together and fewer tie. (G25) scales the co-waiting count K̄ by the ratio R of the periodic queue to its Poisson counterpart; nothing else in (G5) changes.

**Step 1, the queue.** n stations each sending once per period at a random phase, served at a constant rate, form the N·D/D/1 queue \[S5\]. A Poisson model of it overestimates the queue, most at high load.

**Step 2, the tail.** The Brownian-bridge approximation of that queue \[S6\] gives, at load ρ,

```latex
P(Q > x) \approx \exp\!\Bigl(-2x\Bigl(\frac{x}{n} + 1 - \rho\Bigr)\Bigr)
```

**Step 3, its mean.** Integrating the tail, with ∫₀^∞ e^(−αx² − βx) dx = ½√(π/α)·e^(β²/4α)·erfc(β/(2√α)), α = 2/n and β = 2(1 − ρ):

```latex
\mathbb{E}[Q] = \int_0^{\infty} e^{-2x^{2}/n - 2(1-\rho)x}\,dx = \sqrt{\frac{\pi n}{8}}\; e^{c^{2}}\,\operatorname{erfc}(c), \qquad c = (1-\rho)\sqrt{\frac{n}{2}}
```

**Step 4, the Poisson limit.** As n → ∞ the tail becomes e^(−2(1 − ρ)x), whose mean is 1/(2(1 − ρ)). Dividing:

```latex
R(n,\rho) = 2(1-\rho)\,\sqrt{\frac{\pi n}{8}}\; e^{c^{2}}\,\operatorname{erfc}(c), \qquad
\bar K_{\mathrm{per}} = R(N-1,\ a+\gamma)\cdot \bar K \tag{G25}
```

R → 1 for many stations and falls as stations become fewer or load rises. Test vectors: R(8, 0.678) = 0.6263, R(28, 0.743) = 0.7470, R(120, 0.536) = 0.9651. The load is a + γ because both busy periods and DIFS gaps hold frames back.

**Why only K̄.** The event simulation shows periodic sending changes mainly the tie term, through K̄, and leaves the gap and window terms nearly as they are.

**Range.** Against a queue simulation R is within about 0.07 for 8 or more other stations, but wrong for 1–4 (R of 0.30–0.75 against simulated 0.07–0.62). Fewer stations need the finite-station form (Section 9).

**Fragments sent back to back** are the opposite case, more clustered than Poisson: each later fragment always contends behind its own station's previous one. A batch-arrival (M^X/D/1-type) form is not derived; the design rule is to pace fragments over the period.

**Sources.** N·D/D/1 queue: Roberts and Virtamo \[S5\]; Brownian-bridge approximation \[S6\]; Gaussian integral: standard.

## 9. Derivation 7: few stations and the measured hardware rule

With 2–5 stations the Poisson count of co-waiting frames is wrong in two ways, and the finite-station form fixes both; it holds for 3–5 stations at occupancy up to 0.5, and no closed form has yet held at 2.

### 9.1 What changes for a few stations

- The station whose transmission makes the busy period cannot also be co-waiting: its next frame is about a period away.
- No station holds more than one frame at a time, so the co-waiting count is at most the number of bystanders.

### 9.2 The finite-station form (FS)

With n = N − 1 others, of whom m = N − 2 are bystanders (neither the tagged station nor the one transmitting):

1. Keep a, γ, η and the window term of (G4)–(G5) for the tagged frame's own exposure.
2. Give the bystanders their share of the load: a′ = (m/n)a, γ′ = (m/n)γ, η′ = (m/n)η, and K\_N = a′(1 + γ′ + 2η′)/(1 − γ′ − a′).
3. Each bystander co-waits independently with probability π = K\_N/m, so the count M \~ Binomial(m, π) and M ≤ m.

```latex
p_{\mathrm{FS}} = a\,\mathbb{E}\!\left[\frac{M}{W+M}\right] + \gamma\Bigl(\frac{2a'}{W}+\gamma'\Bigr) + 2\delta\nu(1+a), \qquad M \sim \mathrm{Binomial}\Bigl(N-2,\ \frac{K_N}{N-2}\Bigr)
```

**Limits.** At N = 2, m = 0 and the first two terms vanish: p = 2δf(1 + a). As N → ∞ the binomial tends to a Poisson count, and the tie term tends to (G5)'s only to first order in K/W (−2.8 % of the tie term at the crossings tested).

### 9.3 The matched form, with the exact tie per count

k/(W + k) in FS is a first-order stand-in. The exact probability for k co-waiters is 1 − (1 − 1/W)^k (Lemma 1, Section 4.5), so the matched form uses

```latex
\text{tie} = a\,\mathbb{E}\Bigl[1-\Bigl(1-\frac{1}{W}\Bigr)^{M}\Bigr], \qquad M \sim \mathrm{Binomial}(m,\pi)
```

It reduces exactly to (G5) when M is geometric (many stations) and to FS to first order. FS's registered results stand as results about FS; the matched form is registered and tested on its own new cells, with its difference from FS reported at the 12 FS cells.

### 9.4 The measured hardware rule

The radios' backoff is in closed firmware, so the hardware model takes each radio's **measured** waiting rule as input instead of the standard's. The hardware showed that 37–46 % of the Pi 4s' frames go out at DIFS with no backoff. Two readings are carried until a sniffer decides:

- **H-post:** the send-at-once habit applies only after the radio's own frame.
- **H-all:** it applies every time, including when a frame finds the channel busy.

**The physical point that fixed it.** A frame that has waited through an earlier busy period holds a counted-down, frozen counter, and a frozen counter is never 0 (at 0 it would already have sent). So a fresh draw of 0 cannot tie with it \[D7\]. Adding this, with no free parameter, took the form from up to 1.29× the simulated loss to within 0.92–1.18 over 45 cases.

**Status, honestly.** The 45 cases were used to find the fix, so they are development evidence, not validation. The fix assumes a frozen counter of 1 cannot send at the end of DIFS; some implementations count one down at the DIFS boundary (early countdown), which brings the ties back. That is a third reading for the sniffer campaign to decide. The full equations of this form are in the agent's derivation report in the repository and are not repeated here.

**Sources.** Unsaturated, heterogeneous DCF \[D3\]; backoff freezing and the slot after a busy period \[D7\]; measured backoff of commercial cards \[D16\].

## 10. Simulation results compared with each model

The capacity laws hold against ns-3 within ±5 % wherever their assumptions hold, and are on the safe side (below ns-3) in almost every case; the misses are confined to burst fragments, high occupancy and very small swarms. Every ns-3 prediction below was registered and tagged before its runs; capacity is the node count at 95 % delivery, 30 seeds per point.

### 10.1 Scorecard of registered tests

| Registration | Model tested | Where | Result | Side of misses |
| --- | --- | --- | --- | --- |
| Stored runs | (G9), root of (G5) | 18 configurations, 802.11a, 5 % | within 4.4 % (mean 2.0 %), (G5) within 4.9 % | all conservative |
| UG25 | (G25) | 16 new cells, 802.11b and 802.11a | 16 of 16 within ±5 % (−3.45 to +0.31 %) | conservative 15 of 16 |
| UG25H | (G25) at occupancy 0.82–0.87 | 802.11b, quantified, no tolerance | +1.2 to +2.4 % | optimistic |
| UF2 (a) | (G23) + (G22a) + (G25) | 8 new configurations, occupancy ≤ 0.78 | 8 of 8 (−0.12 to −0.86 %) | all conservative |
| UF2 (b) | (G24) per sender | 8 configurations | 8 of 8 (−0.15 to −1.41 %) | all conservative |
| UF2 (b) | (G24a) worst sender per 20 s | 8 configurations | 8 of 8 (−1.30 to −4.79 %) | all conservative |
| UF | (G23) + (G25), before (G22a) | 16 configurations | 12 of 16; failed at 802.11b cell C (+5.05 to +7.26 %) | optimistic |
| UCAP2 | ns-3's capture rule as read from its source | 552 fresh points | 552 of 552 | – |
| UFS | finite-station form | N = 3–5, occupancy ≤ 0.5, ±15 % | 12 of 12 (−11.9 to +4.1 %) | both |
| Batching | (G12) | 802.11a to 64 records, 802.11b to 32 | within 1 % and 2 % of ns-3's gain | – |
| Key records | (G17) | r = 2, 4, 802.11a | 4 of 4 (+0.1 %, +2.8 %) | – |
| Spread fragments | (G18) | n = 2, 3, 802.11a | root −2.8 % | conservative |
| Busy share | a | 16 loads, both PHYs | 16 of 16 | – |
| Burst fragments | (G18) | n = 2, 3 | root 35 % and 62 % above ns-3 | **unsafe** |
| UC7 | LoRa duty-cycle law | 18 cells | 12 of 18 | optimistic |

### 10.2 Stored ns-3 capacities, 802.11a 6 Mb/s, ε = 5 %

No constant was changed for this comparison; airtimes use the scenario's 36 B overhead.

| Configuration | Frame (B) | Batch | Frames/s | Airtime (µs) | ns-3 N\_max | (G9) | Error |
| --- | --- | --- | --- | --- | --- | --- | --- |
| C, lean, one record | 146 | 1 | 50 | 268 | 35.3 | 34.5 | −2.2 % |
| A, first format, one record | 174 | 1 | 50 | 304 | 32.3 | 31.5 | −2.6 % |
| D, lean, batch of 4 | 173 | 4 | 12.5 | 304 | 124.5 | 122.9 | −1.4 % |
| H, batch with key records | 218 | 4 | 12.5 | 364 | 108.9 | 107.0 | −1.8 % |
| B, first format, batch of 4 | 300 | 4 | 12.5 | 472 | 88.8 | 86.8 | −2.3 % |
| E, signature per record | 565 | 4 | 12.5 | 828 | 56.3 | 53.8 | −4.4 % |
| RD, 20 records/s | 173 | 4 | 5 | 304 | 307.9 | 305.6 | −0.8 % |
| SM, MAVLink-2-sized | 94 | 1 | 50 | 200 | 42.1 | 42.1 | 0.0 % |
| C, W = 16, ε = 2 % | 146 | 1 | 50 | 268 | 22.4 | 22.5 | +0.5 % |
| C, W = 16, ε = 10 % | 146 | 1 | 50 | 268 | 47.4 | 45.4 | −4.2 % |
| C, W = 32, ε = 5 % | 146 | 1 | 50 | 268 | 39.2 | 38.7 | −1.3 % |
| D, W = 16, ε = 2 % | 173 | 4 | 12.5 | 304 | 78.3 | 80.1 | +2.3 % |
| D, W = 16, ε = 10 % | 173 | 4 | 12.5 | 304 | 166.8 | 161.6 | −3.1 % |
| D, W = 32, ε = 5 % | 173 | 4 | 12.5 | 304 | 139.6 | 138.8 | −0.6 % |

### 10.3 (G25) on 16 new ns-3 cells (UG25)

&#91;embedded content: ns-3 crossings, 30 seeds per point; registration UG25, report 2026-11-21\_sending\_pattern\_and\_capture.md\]

Eight 802.11b and eight 802.11a cells, none used to write (G25). The correction moved every cell inside the tolerance and kept 15 of 16 on the safe side; the Poisson model was 3.6–7.8 % low.

### 10.4 Independent event simulation of rule set A

An event simulation written from the access rules, sharing no code with ns-3, 45 cases (three frame rates × three targets × five airtimes), 802.11a constants:

| Airtime (µs) | Simulated N\_max | Root of (G5) | (G9) |
| --- | --- | --- | --- |
| 100 | 32–854 | −4.4 to −0.4 % | +1.2 to +17.6 % |
| 200 | 26–563 | −4.5 to −1.2 % | −2.9 to +6.7 % |
| 340 | 20–376 | −5.2 to +0.8 % | −4.4 to +4.5 % |
| 600 | 13–234 | −6.5 to −2.7 % | −6.3 to −1.7 % |
| 1200 | 8–126 | −8.8 to −3.3 % | −8.7 to −3.1 % |

(G9) overestimates only at 100 µs and a 2 % target, where τ₀ exceeds the frame. The saturation law (G11) on one illustrative frame (β = 27.4, N\_∞ = 915):

| Batch | Simulated N\_max | (G11) | Error | Simulated gain | Γ(b) (G12) |
| --- | --- | --- | --- | --- | --- |
| 1 | 33.9 | 33.2 | −1.9 % | 1.00 | 1.00 |
| 4 | 119.5 | 117.5 | −1.7 % | 3.61 | 3.62 |
| 8 | 208.5 | 207.7 | −0.4 % | 6.31 | 6.42 |
| 16 | 348.3 | 338.3 | −2.9 % | 10.57 | 10.47 |
| 32 | 504.3 | 493.9 | −2.1 % | 15.32 | 15.30 |

### 10.5 Capture

Event simulation with Rayleigh capture, q = (1 + θ)^(−(k−1)), with (G22a), ε = 5 %:

| θ (dB) | Frame | Simulated N\_max | (G23) law | Error | Capture-free law |
| --- | --- | --- | --- | --- | --- |
| 4 | 304 µs, 12.5 frames/s | 142.4 | 140.8 | −1.1 % | 122.9 |
| 4 | 268 µs, 50 frames/s | 40.7 | 39.4 | −3.2 % | 34.5 |
| 10 | 304 µs, 12.5 frames/s | 129.5 | 127.8 | −1.3 % | 122.9 |
| 10 | 268 µs, 50 frames/s | 36.9 | 35.8 | −3.0 % | 34.5 |

In ns-3, the closed-form q̄ × (N − 2)/(N − 1) agreed with the capture ratio measured on collision events, for example 0.2466 against 0.2454 (802.11a configuration FCAP2N, N ≈ 39) and 0.2258 against 0.2105 (802.11b configuration FCBP2N, N = 10). Capture at 4 dB raises capacity by about 15 %.

### 10.6 Few stations

- **FS, N = 3–5, occupancy ≤ 0.5:** 12 of 12 registered cells within ±15 % (−11.9 to +4.1 %).
- **N = 2:** no closed form holds. The adapted Malone–Duffy–Leith model \[D3\], tested first, gave 0.49–2.96 of the simulated loss at 802.11b and 0.65–1.04 at 802.11a.
- **Higher occupancy (0.7–0.85):** FS predicts 0.37–0.68 of the simulated loss at N = 3 (rule A, development simulations), so its stated range ends at 0.5.

### 10.7 Where a model does not apply in ns-3

- **Best batch under bit errors at 6 Mb/s:** in ns-3 a frame is either error-free or not detected, at every length from 146 to 425 B, with fixed power or per-frame fading. At 48 Mb/s the best batch was 8 records, as (G19) predicted, with capacity 2.0 % above prediction.
- **LoRa, UC7:** 12 of 18. The 1 % duty-cycle misses lie inside their bootstrap intervals; three 10 % cells did not run at their limit because of the Class A receive windows.

## 11. Failures, limits and open items

One result is on the unsafe side (fragments sent back to back), and the design forbids it; every other failure is either conservative, outside the stated range, or a registration error kept on record.

| Failure or limit | Result | Side | Cause | What the model now says |
| --- | --- | --- | --- | --- |
| Poisson model at 802.11b, 15–37 stations | 5–6 % below ns-3 | safe | ns-3's sources are periodic | fixed by (G25): 16 of 16 new cells |
| (G25) at occupancy 0.82–0.87 | +1.2 to +2.4 % | optimistic | many-station approximation at high load | range stated to 0.78 |
| Burst fragments | 35–62 % above ns-3 | unsafe | later fragments always contend behind their own | design rule: pace fragments |
| The three loss terms one by one | 17 and 18 of 48 | none for capacity | ns-3 counts backoff per station, moving ties into the window term | (G5) valid as a total only |
| Mean access delay as registered | 2 of 9 | – | registered T = T\_f; the model means T\_f + DIFS | 7 of 9 with the intended reading, not adopted after the fact |
| (G24) as first registered | 2 of 16 | optimistic | a sample minimum was registered (F139) | redefined as (G24) and (G24a); UF2 8 of 8 each |
| Outlier node | 0.448 predicted, 0.681 measured | optimistic | a partially hidden station (F141) | scope: one collision domain |
| Two stations | no closed form held | both | – | open |
| Hardware-rule form | up to 8 % optimistic at 10–30 stations under H-all | optimistic | – | a stated limit; reading to be measured |

**Assumptions that bound every claim.**

- One collision domain. A share h of hidden stations adds an ALOHA-type term 2hνT\_f to (G5); stated, not simulated.
- The sending pattern is an input: Poisson, periodic (G25, 8 or more other stations), or few stations (FS, 3–5). Burst sending is outside the closed form.
- (G9) needs airtimes above about twice τ₀; below that, use the root of (G5).
- The gap and window terms are first order and overestimate above about 15 % loss.

**Open.**

- [ ] Register and test the matched few-station form on new cells.
- [ ] Measure the hardware's waiting rule (H-post, H-all, early countdown) with a sniffer, then validate on hardware.
- [ ] A batch-arrival form for burst fragments.
- [ ] A closed form at N = 2.
- [ ] Hidden stations and multi-hop, untested.

## 12. References

Keys A–G are those of the survey document; only works cited above are listed. Entries marked ✓ were checked against a bibliographic record for this document; the others are carried over from the survey, where each DOI should still be checked against the publisher before it goes into the .bib file. Recent works (2021–2026) are marked ●.

**A. Overhead accounting and aggregation**

- &#91;A1\] Skordoulis et al., “IEEE 802.11n MAC frame aggregation mechanisms for next-generation high-throughput WLANs,” IEEE Wireless Commun. 15(1), 2008. [doi](https://doi.org/10.1109/MWC.2008.4454703)
- &#91;A2\] Lin, Wong, “Frame aggregation and optimal frame size adaptation for IEEE 802.11n WLANs,” IEEE GLOBECOM, 2006.
- &#91;A3\] Modiano, “An adaptive algorithm for optimizing the packet size used in wireless ARQ protocols,” Wireless Networks 5(4), 1999.
- &#91;A4\] Raya, Hubaux, “Securing vehicular ad hoc networks,” J. Computer Security 15(1), 2007.
- &#91;A5\] Calandriello, Papadimitratos, Hubaux, Lioy, “On the performance of secure vehicular communication systems,” IEEE Trans. Dependable Secure Comput. 8(6), 2011.

**B. Age of information**

- &#91;B1\] Kaul, Yates, Gruteser, “Real-time status: how often should one update?” IEEE INFOCOM, 2012. [doi](https://doi.org/10.1109/INFCOM.2012.6195689)
- &#91;B4\] ● Yates et al., “Age of information: an introduction and survey,” IEEE JSAC 39(5), 2021. [doi](https://doi.org/10.1109/JSAC.2021.3065072)

**C. Authenticated streams**

- &#91;C1\] Gennaro, Rohatgi, “How to sign digital streams,” CRYPTO, 1997. [doi](https://doi.org/10.1007/BFb0052235)
- &#91;C3\] Perrig, Canetti, Tygar, Song, “Efficient authentication and signing of multicast streams over lossy channels,” IEEE S&P, 2000. [doi](https://doi.org/10.1109/SECPRI.2000.848446)
- &#91;C4\] Golle, Modadugu, “Authenticating streamed data in the presence of random packet loss,” NDSS, 2001.

**D. CSMA and IEEE 802.11 contention**

- &#91;D1\] Kleinrock, Tobagi, “Packet switching in radio channels: Part I,” IEEE Trans. Commun. 23(12), 1975. [doi](https://doi.org/10.1109/TCOM.1975.1092768)
- &#91;D3\] Malone, Duffy, Leith, “Modeling the 802.11 distributed coordination function in nonsaturated heterogeneous conditions,” IEEE/ACM Trans. Netw. 15(1), 2007. [doi](https://doi.org/10.1109/TNET.2006.890136)
- &#91;D4\] Ma, Chen, “Saturation performance of IEEE 802.11 broadcast networks,” IEEE Commun. Lett. 11(8), 2007. [doi](https://doi.org/10.1109/LCOMM.2007.070040)
- &#91;D5\] Ma, Chen, “Performance analysis of IEEE 802.11 broadcast scheme in ad hoc wireless LANs,” IEEE Trans. Veh. Technol. 57(6), 2008. [doi](https://doi.org/10.1109/TVT.2008.918731)
- &#91;D6\] Ma, Chen, Refai, “Performance and reliability of DSRC vehicular safety communication: a formal analysis,” EURASIP JWCN, 2009. [doi](https://doi.org/10.1155/2009/969164)
- &#91;D7\] Tinnirello, Bianchi, Xiao, “Refinements on IEEE 802.11 distributed coordination function modeling approaches,” IEEE Trans. Veh. Technol. 59(3), 2010.
- &#91;D8\] Hassan, Vu, Sakurai, “Performance analysis of the IEEE 802.11 MAC protocol for DSRC safety applications,” IEEE Trans. Veh. Technol. 60(8), 2011. Eq. (6): the busy-medium share.
- &#91;D9\] Bazzi, Masini, Zanella, Thibault, “Beaconing from connected vehicles: IEEE 802.11p vs. LTE-V2V,” IEEE PIMRC, 2016. [doi](https://doi.org/10.1109/PIMRC.2016.7794598)
- &#91;D12\] ● Cao, Yin, Hu, Zhang, “Performance analysis and improvement on DSRC application for V2V communication,” arXiv:2102.07023, 2021.
- &#91;D13\] ● Sepulcre, Gonzalez-Martín, Gozalvez, Molina-Masegosa, Coll-Perales, “Analytical models of the performance of IEEE 802.11p vehicle to vehicle communications,” IEEE Trans. Veh. Technol. 71(1), 2022. [arXiv](https://arxiv.org/abs/2104.07923)
- &#91;D16\] Bianchi et al., “Experimental assessment of the backoff behavior of commercial IEEE 802.11b network cards,” IEEE INFOCOM, 2007. [doi](https://doi.org/10.1109/INFCOM.2007.141)

**E. LoRa and ALOHA**

- &#91;E1\] Abramson, “The ALOHA system: another alternative for computer communications,” AFIPS Fall Joint Computer Conf., 1970.
- &#91;E2\] Semtech, “LoRa modem designer's guide,” AN1200.13.
- &#91;E3\] Bor, Roedig, Voigt, Alonso, “Do LoRa low-power wide-area networks scale?” ACM MSWiM, 2016.
- &#91;E5\] Adelantado et al., “Understanding the limits of LoRaWAN,” IEEE Commun. Mag. 55(9), 2017.
- &#91;E7\] Mahmood et al., “Scalability analysis of a LoRa network under imperfect orthogonality,” IEEE Trans. Ind. Informat. 15(3), 2019. [arXiv](https://arxiv.org/pdf/1808.01761.pdf)
- &#91;E12\] LoRa Alliance, “RP002-1.0.3 LoRaWAN regional parameters,” 2021.

**G. Air-to-air channel**

- &#91;G1\] Khuwaja, Chen, Zhao, Alouini, Dobbins, “A survey of channel modeling for UAV communications,” IEEE Commun. Surveys Tuts. 20(4), 2018.
- &#91;G2\] Goddemeier, Wietfeld, “Investigation of air-to-air channel characteristics and a UAV specific extension to the Rice model,” IEEE GLOBECOM Workshops, 2015.

**S. Standards, simulator and mathematical sources added here**

- &#91;S1\] IEEE Std 802.11-2020, “Wireless LAN Medium Access Control (MAC) and Physical Layer (PHY) Specifications”: DCF access rules, OFDM and DSSS PHY timing.
- &#91;S2\] ns-3 network simulator, release 3.48, [nsnam.org](https://www.nsnam.org): the simulation arm (`channel-access-manager.cc`, `phy-entity.cc` read for the access and capture rules).
- &#91;S3\] ✓ Zorzi, Rao, “Capture and retransmission control in mobile radio,” IEEE JSAC 12(8), 1289–1298, 1994. [record](https://dblp.uni-trier.de/rec/journals/jsac/ZorziR94.html)
- &#91;S4\] Tippett, “On the extreme individuals and the range of samples taken from a normal population,” Biometrika 17(3/4), 1925: tables of z\_N.
- &#91;S5\] ✓ Roberts, Virtamo, “The superposition of periodic cell arrival streams in an ATM multiplexer,” IEEE Trans. Commun. 39(2), 298–303, 1991. [doi](https://doi.org/10.1109/26.76467)
- &#91;S6\] ✓ Hajek, “A queue with periodic arrivals and constant service rate,” in Probability, Statistics and Optimisation: a Tribute to Peter Whittle, F. P. Kelly (ed.), Wiley, 1994, pp. 147–157. [pdf](https://hajek.ece.illinois.edu/Papers/Hajek94.pdf) The Brownian-bridge limit of the N·D/D/1 queue. The tail form used in (G25) was taken from a CWI report on the same approximation; that report's exact citation is still to be confirmed.

# Airtime and contention models: detailed derivations

This note derives the airtime, contention, throughput, and channel-utilisation equations used by
AUTHBC. It is a derivation of the implemented models, not a claim that the assumptions describe
every real network. The normative model summary is in [`02_MATHEMATICAL_FOUNDATIONS.md`](./02_MATHEMATICAL_FOUNDATIONS.md)
§6–6b; the implementations are [`bianchi.py`](../src/authbc/models/bianchi.py),
[`broadcast_dcf.py`](../src/authbc/models/broadcast_dcf.py), and
[`phy.py`](../src/authbc/models/phy.py).

## 1. Scope, assumptions, and notation

### 1.1 What is being modelled

There are two distinct saturated DCF models:

1. **Bianchi:** acknowledged unicast, with retransmissions and an exponentially growing contention
   window. It is useful for the unicast comparison and for defining the airtime functions.
2. **Ma–Chen:** broadcast, with no ACK, no retransmission, and no contention-window doubling. It
   includes the Consecutive Freeze Process (CFP), which is why it is not obtained by merely removing
   the ACK from Bianchi's model.

The project’s broadcast capacity calculations use Ma–Chen with the broadcast airtime function.
The Bianchi model is not substituted for broadcast.

### 1.2 Assumptions

The formulae below use these assumptions; changing them can change the result.

* **Saturation:** every modelled station always has a frame ready. The equations describe the
  saturation operating point, not the queueing delay of a lightly loaded periodic source.
* **Homogeneity:** all stations have the same attempt process and use the same frame size, PHY
  parameters, and contention parameters.
* **Independent slot attempts in the fixed point:** conditional on a station’s attempt
  probability, station attempts in a slot are independent. This yields the binomial probabilities
  below.
* **One collision domain:** all modelled stations hear one another. Hidden terminals, capture,
  spatial reuse, channel switching, and fading-driven frame errors are not separate terms in these
  equations.
* **Fixed-size frame at an operating point:** the throughput denominator uses the corresponding
  frame’s channel occupancy. A different frame size requires recomputing the airtime and throughput.
* **Steady-state batch rate:** `Λ_i/b` is the long-run frame rate when each frame carries `b`
  records; batch startup, partial final batches, and deadline-triggered early flushes are not
  separately modelled here.
* **802.11a timing used for the validated capacity results:** 20 MHz, 6 Mb/s, a 4 μs OFDM symbol,
  20 μs preamble plus SIGNAL, a 9 μs slot, 16 μs SIFS, 34 μs DIFS, 36 B of MAC/LLC/FCS overhead,
  and a 14 B ACK. Other PHY settings can be evaluated by changing timing parameters; they are not
  thereby validated by the cited 6 Mb/s comparison.
* **No explicit propagation-delay term in the implementation’s broadcast airtime:** the published
  Ma–Chen expression writes a `δ` term; the project implementation uses PPDU + DIFS and sets that
  extra term to zero. This matches the project’s specified airtime implementation.

### 1.3 Symbols and units

| Symbol | Meaning | Units |
|---|---|---|
| `N` or `n` | Number of saturated, mutually contending stations | stations |
| `τ` | Bianchi probability that one station transmits in a generic backoff slot | probability |
| `p_c` | Collision probability conditional on a tagged station transmitting | probability |
| `W` | Bianchi minimum contention-window parameter | slots |
| `m` | Number of Bianchi backoff stages | stages |
| `W_0` | Ma–Chen fixed broadcast contention-window size | counter values |
| `τ_s` | Attempt probability in the sequential-backoff process (SBP) | probability |
| `τ_f(i)` | Attempt probability in CFP freeze stage `i` | probability |
| `σ` | Duration of one idle backoff slot | seconds |
| `L` | Application/frame payload used for goodput | bytes |
| `R` | PHY data rate | bits/s |
| `T_s`, `T_c` | Mean duration charged for successful unicast exchange / collision | seconds |
| `T_b` | Broadcast busy time for one broadcast transmission | seconds |
| `S` | Saturation goodput | bits/s |
| `Λ_i` | Record generation rate per source | records/s/source |
| `b` | Records carried per transmitted frame | records/frame |
| `F` | Encoded frame payload passed to the throughput model, excluding 36 B MAC overhead | bytes/frame |
| `U` | Offered frames per second divided by saturation-deliverable frames per second | dimensionless |

`N`, `n`, and the Bianchi `W`/`m` are model parameters, not quantities inferred from the equations.
The implementation’s Bianchi defaults are `W=16` and `m=6`; the broadcast default is `W_0=16`.

## 2. Exact 802.11 airtime

### 2.1 Number of OFDM symbols

An OFDM PPDU has a fixed preamble/SIGNAL duration followed by an integer number of OFDM data
symbols. If the PSDU is `N_B` bytes, the PHY service and encoder-tail fields add 16 and 6 bits,
respectively. The number of information bits charged to the data symbols is therefore

```text
B_data = 16 + 8 N_B + 6 bits.
```

One OFDM symbol lasts `T_sym` seconds and carries

```text
N_DBPS = R T_sym bits/symbol.
```

This product has units `(bits/s)(s) = bits`; for the selected 6 Mb/s, 4 μs PHY it is 24 bits per
symbol. A PPDU cannot send a fractional symbol, so the smallest integer symbol count that can
contain `B_data` is

```text
N_sym = ceil(B_data / N_DBPS)
      = ceil((16 + 8 N_B + 6) / (R T_sym)).
```

The ceiling is required: rounding down would leave some data bits unsent. The exact PPDU duration is
then

```text
PPDU(N_B) = T_PHY + N_sym T_sym,
```

where `T_PHY` is preamble plus SIGNAL duration. For the project’s 802.11a timing,
`T_PHY=20 μs` and `T_sym=4 μs`. Thus airtime is a step function of PSDU size: adding bytes may
leave `N_sym` unchanged until the next symbol boundary, then increase duration by 4 μs.

### 2.2 MAC size and exchange airtimes

The PSDU contains the application payload and 36 B of MAC-side overhead:

```text
N_MPDU = L + 36 bytes.
```

The 36 B are LLC/SNAP 8 B + MAC header 24 B + FCS 4 B. Substitution into the PPDU equation gives
the data-frame duration `PPDU(L+36)`.

For an ACK frame of 14 B, the same exact PHY equation gives:

```text
N_sym,ACK = ceil((16 + 8·14 + 6) / 24) = ceil(134/24) = 6 symbols
T_ACK     = 20 μs + 6·4 μs = 44 μs.
```

For a successful unicast exchange, charge the data PPDU, the SIFS before the ACK, the complete
ACK PPDU, and the post-exchange DIFS:

```text
T_s(L) = PPDU(L + 36) + SIFS + T_ACK + DIFS.
```

For a collision, the collided data PPDUs occupy the medium; no ACK is returned, and the model
charges DIFS afterward:

```text
T_c(L) = PPDU(L + 36) + DIFS.
```

Broadcast has no ACK, so the model’s per-transmission busy duration is:

```text
T_b(L) = PPDU(L + 36) + DIFS.
```

For 802.11a, `DIFS = SIFS + 2σ = 16 μs + 2·9 μs = 34 μs`. The exact expressions preserve symbol
rounding; replacing the PPDU with continuous `8N_B/R` airtime is a different, approximate model.

**Numerical check from the implementation:** for a 1400 B application payload, the MPDU is
1436 B, and the implemented formula gives `PPDU(1436)=1940 μs`. For the 14 B ACK it gives 44 μs.
These are implementation checks reported in `docs/02` §6; they are not additional independently
measured values in this derivation.

## 3. Bianchi saturated unicast DCF

### 3.1 Backoff Markov chain and attempt probability

Let a tagged station be in backoff stage `i` with counter `k`. Stage 0 uses contention window
`W`; after each failed attempt the stage increases by one, up to stage `m`, and its window is
`2^i W`. A success returns the station to stage 0. Assume a collision occurs independently with
conditional probability `p_c` whenever the tagged station transmits.

Let `b_(i,k)` denote the stationary probability of state `(i,k)`. A transmission occurs exactly
when the counter is zero, so

```text
τ = Σ_(i=0..m) b_(i,0).                                      (1)
```

For `i < m`, an attempt reaches stage `i` only after `i` consecutive collisions. Therefore

```text
b_(i,0) = p_c^i b_(0,0),    0 ≤ i < m.
```

At the maximum stage, a collision leaves the station at stage `m`; the repeated visits form a
geometric series. The stationary mass at counter zero in that stage is consequently

```text
b_(m,0) = (p_c^m + p_c^(m+1) + p_c^(m+2) + …) b_(0,0)
        = p_c^m/(1-p_c) · b_(0,0),     0 ≤ p_c < 1.           (2)
```

Within a stage whose window has `W_i=2^iW` possible counter values, a visit to counter zero is
preceded by the descending counter values. The stationary counter masses form the triangular
sequence

```text
b_(i,k) = (W_i-k)/W_i · b_(i,0),    k = 0,…,W_i-1.
```

Summing this sequence normalizes the entire stage:

```text
Σ_(k=0..W_i-1) b_(i,k)
  = b_(i,0)/W_i · Σ_(j=1..W_i) j
  = b_(i,0)/W_i · W_i(W_i+1)/2
  = b_(i,0)(W_i+1)/2.                                        (3)
```

All Markov-state probabilities sum to one. Substituting (2) and (3), and dividing by
`b_(0,0)`, gives

```text
1/b_(0,0)
  = 1/2 · [Σ_(i=0..m-1) p_c^i(2^iW+1)
           + p_c^m/(1-p_c)(2^mW+1)].                         (4)
```

By (1) and (2),

```text
τ = b_(0,0)[Σ_(i=0..m-1) p_c^i + p_c^m/(1-p_c)]
  = b_(0,0)/(1-p_c),                                         (5)
```

because `(1-p_c)Σ_(i=0..m-1)p_c^i = 1-p_c^m`. Combining (4) and (5):

```text
τ = 2 /
    [(1-p_c)Σ_(i=0..m-1) p_c^i(2^iW+1)
      + p_c^m(2^mW+1)].                                      (6)
```

To put (6) in the usual closed form, split the finite sum into its `W` and `1` terms:

```text
D = (1-p_c)W Σ_(i=0..m-1)(2p_c)^i
    + (1-p_c)Σ_(i=0..m-1)p_c^i
    + p_c^m2^mW + p_c^m.
```

Use the finite geometric-series identities

```text
Σ_(i=0..m-1)(2p_c)^i = [1-(2p_c)^m]/(1-2p_c),   p_c ≠ 1/2,
Σ_(i=0..m-1)p_c^i    = [1-p_c^m]/(1-p_c).
```

The second sum contributes `1-p_c^m`; adding the final `p_c^m` leaves 1. Combining the remaining
terms over `1-2p_c` yields

```text
D = [(1-2p_c)(W+1) + p_c W(1-(2p_c)^m)]/(1-2p_c).
```

Substituting `τ=2/D` gives the Bianchi attempt-probability equation:

```text
τ(p_c) = 2(1-2p_c) /
         [(1-2p_c)(W+1) + p_c W(1-(2p_c)^m)].               (7)
```

At `p_c=1/2`, (7) appears as `0/0`; this is a removable singularity, not a zero attempt
probability. Applying L’Hôpital’s rule to numerator and denominator:

```text
d numerator / dp_c = -4
d denominator / dp_c
  = -2(W+1) + W[1-(2p_c)^m] - 2p_c Wm(2p_c)^(m-1)
  at p_c=1/2 = -(2W+2+Wm).
```

Thus the continuous value is

```text
τ(1/2) = 4/(2W+2+Wm).                                       (8)
```

The implementation uses this limit when the denominator evaluates to zero.

### 3.2 Collision probability fixed point

Condition on a tagged station transmitting in a generic slot. A collision occurs if at least one
of the other `N-1` stations transmits in that slot. Under the independent-attempt assumption, each
other station is silent with probability `1-τ`; all `N-1` are silent with probability
`(1-τ)^(N-1)`. Taking the complement:

```text
p_c(τ,N) = 1 - (1-τ)^(N-1).                                 (9)
```

Equations (7) and (9) jointly define the fixed point: `τ` determines collision probability, while
collision probability determines the backoff-stage distribution and hence `τ`.

The code solves this scalar fixed point numerically. Starting at `p=0`, it evaluates
`p_new=1-(1-τ(p))^(N-1)` and applies damping:

```text
p_next = 0.7 p + 0.3 p_new.
```

Damping is a numerical stabilizer for the iteration; it does not alter equations (7) and (9) at
convergence. The implementation checks convergence and raises an error if its iteration budget is
exceeded. The iteration is not itself a proof of global convergence for arbitrary parameters.

### 3.3 Slot event probabilities

Each of the `N` stations transmits with probability `τ`, independently in a generic slot. The
probability that no station transmits is

```text
P_idle = (1-τ)^N.
```

Therefore the probability of one or more transmissions is

```text
P_tr = 1-P_idle = 1-(1-τ)^N.                                (10)
```

Exactly one station transmits in `N` mutually exclusive ways: choose which station (`N` choices),
that station transmits (`τ`), and the other `N-1` do not (`(1-τ)^(N-1)`). Hence

```text
P_one = Nτ(1-τ)^(N-1).
```

The conditional probability that a slot containing a transmission is successful is

```text
P_s = P_one/P_tr
    = Nτ(1-τ)^(N-1) / [1-(1-τ)^N].                          (11)
```

Thus the unconditional probability of success is `P_tr P_s=P_one`; the probability of a collision
slot is `P_tr(1-P_s)`.

### 3.4 Mean slot duration and saturation goodput

There are three disjoint generic-slot outcomes:

| Outcome | Probability | Duration charged |
|---|---:|---:|
| Idle | `1-P_tr` | `σ` |
| Exactly one transmission | `P_tr P_s` | `T_s(L)` |
| Two or more transmissions | `P_tr(1-P_s)` | `T_c(L)` |

The expected slot duration is the probability-weighted sum:

```text
E[slot] = (1-P_tr)σ + P_tr P_s T_s(L)
                         + P_tr(1-P_s)T_c(L).                (12)
```

Only a successful slot delivers useful application payload. It delivers `8L` bits, so expected
useful bits per generic slot are

```text
E[bits] = P_tr P_s · 8L.
```

Goodput is expected useful bits divided by expected elapsed time:

```text
S_unicast = E[bits]/E[slot]
          = P_tr P_s · 8L / E[slot]   bits/s.                (13)
```

The division is dimensionally consistent: bits/slot divided by seconds/slot equals bits/s. MAC,
PHY, interframe, and collision time affect the denominator, but do not count as delivered
application payload in the numerator.

## 4. Ma–Chen saturated broadcast contention

### 4.1 Why a separate model is needed

Broadcast frames are not acknowledged and are not retransmitted. Therefore broadcast does not
double its contention window after failure as unicast does. Moreover, after a broadcast
transmission, a station can draw a zero backoff and transmit again after DIFS; stations that froze
their counters necessarily retain a positive counter. This allows a **Consecutive Freeze Process**
(CFP): successive broadcast transmissions can happen before the ordinary sequential backoff
process (SBP) resumes. Colliders can participate in this process too because there is no ACK timeout
that blocks them.

Accordingly, the model counts both ordinary SBP activity and CFP activity. Here `W_0` is the number
of possible backoff counter values, and the implementation’s relation for the SBP attempt
probability is

```text
τ_s = 2/W_0.                                                  (14)
```

This relation is Ma–Chen’s equation (5), used as the SBP closure in this project. The paper’s
`W_0` convention is carried through as-is; replacing it with a mean-wait derivation under a
different inclusive/exclusive counter convention would be a different model. It is not the
Bianchi expression and must not be changed to `2/(W+1)` by deleting an ACK term from Bianchi.

### 4.2 Sequential-backoff event probabilities

For each of `n` stations, the probability of no SBP attempt in a slot is `1-τ_s`. By independence,
the probability that the SBP slot is idle is `(1-τ_s)^n`; complementing gives the probability it
is busy:

```text
p_bs = 1-(1-τ_s)^n.                                          (15)
```

There are `n` disjoint ways for exactly one station to transmit, so the probability of a successful
SBP slot is

```text
p_ss = n τ_s (1-τ_s)^(n-1).                                  (16)
```

This is an unconditional probability per SBP virtual slot. In particular, it is not the
conditional probability `P(success | busy)`.

### 4.3 Consecutive-freeze-process terms

At CFP freeze stage `i`, the model’s attempt probability decreases geometrically:

```text
τ_f(i) = τ_s/W_0^i,    i=1,2,…
```

The same mutually-exclusive-event reasoning as above gives the expected number of successful
transmissions contributed by stage `i` per virtual slot:

```text
E[N_sf(i)] = n τ_f(i)(1-τ_f(i))^(n-1).                       (17)
```

It gives the probability that the channel is busy at that stage as

```text
E[N_bf(i)] = 1-(1-τ_f(i))^n.                                 (18)
```

Although the notation `E[N_bf(i)]` is an expectation, (18) is a zero-or-one busy indicator’s
expectation, hence a probability. Summing the stage contributions:

```text
E[N_sf] = Σ_(i=1..∞) n τ_f(i)(1-τ_f(i))^(n-1)
E[N_bf] = Σ_(i=1..∞) [1-(1-τ_f(i))^n].                       (19)
```

The project evaluates these series through stage 12. This is a finite numerical truncation of the
model’s series, not a change to the definitions. With `W_0=16`, the attempt probability falls by a
factor of 16 at each stage, so the omitted terms are negligible at the implementation’s stated
precision. For another `W_0` or precision target, truncation should be checked again.

### 4.4 Expected payload and time per virtual slot

An SBP virtual slot contributes `p_ss` expected successful frames and `p_bs` expected busy
transmission periods. CFP contributes `E[N_sf]` successful frames and `E[N_bf]` busy periods.
Therefore:

```text
expected successful frames per virtual slot
  = p_ss + E[N_sf],

expected busy transmission periods per virtual slot
  = p_bs + E[N_bf].
```

Every successful broadcast frame carries `8L` application bits. Expected useful bits per virtual
slot are therefore

```text
E[bits]' = [p_ss + E[N_sf]] · 8L.                            (20)
```

The virtual-slot accounting charges one idle backoff slot, of duration `σ`, plus the busy time
`T_b` for each expected busy transmission period:

```text
E[time]' = σ + [p_bs + E[N_bf]] T_b(L).                      (21)
```

Divide (20) by (21) to obtain the Ma–Chen broadcast saturation goodput:

```text
S_broadcast
  = [p_ss + E[N_sf]] · 8L
    / [σ + (p_bs + E[N_bf]) T_b(L)]   bits/s.                (22)
```

Again, the units are bits per virtual slot over seconds per virtual slot. The model’s `p_success`
property, if needed, is the ratio of expected successful frames to expected busy transmission
periods; it is not used as a replacement for the numerator in (22).

### 4.5 Exact implementation form

For this project, use

```text
T_b(L) = PPDU(L+36) + DIFS,
```

from §2.2. The original Ma–Chen paper writes its transmission duration in a form containing a
propagation term `δ`; the project implementation does not add that term. The code also truncates
the sums in (19) after 12 stages. Those are implementation choices that should accompany any
reproduction of project numbers.

## 5. From saturation goodput to offered channel utilisation

The saturation model returns application-payload goodput in bits/s for one common encoded frame
payload `F` bytes. The fixed 36 B MAC overhead is charged in the airtime, not in those delivered
application bits. Each successfully delivered frame therefore contributes `8F` useful bits, so
the saturation frame-delivery rate corresponding to that goodput is

```text
μ_sat = S_broadcast/(8F) frames/s.                            (23)
```

If each of `N_local` sources creates `Λ_i` records/s and batches `b` records per frame, each source
offers `Λ_i/b` frames/s. The aggregate offered rate is

```text
λ_frames = N_local Λ_i/b frames/s.                            (24)
```

Utilisation is offered frames per second divided by the saturation-deliverable frames per second.
Substituting (23) and (24):

```text
U = λ_frames/μ_sat
  = (N_local Λ_i/b) / [S_broadcast/(8F)].                     (25)
```

Units cancel to a dimensionless ratio. This calculation must use the same configuration’s `F` in
both its PHY airtime and frame-rate conversion; using throughput computed for a different frame
size changes the denominator and is not a valid comparison.

For a specified ceiling `U_ceiling`, the model search reports the largest tested neighbourhood
size satisfying

```text
N_max = max { N_local ∈ {2,…,N_limit} : U(N_local) ≤ U_ceiling }. (26)
```

Substituting (25), the test for any particular integer `N` is equivalently

```text
N Λ_i/b ≤ U_ceiling · S_broadcast(N,F)/(8F).                 (27)
```

This is the direct “how many drones fit?” inequality: the left side is the aggregate offered frame
rate, and the right side is the allowed fraction of the saturation frame-delivery rate. The
dependence of `S_broadcast` on `N` prevents rearranging (27) into a single closed-form expression
for `N`. The procedure is therefore:

1. Fix the scenario inputs: per-drone rate `Λ_i`, records per frame `b`, encoded frame payload
   `F`, PHY timing, contention window, and the chosen `U_ceiling`.
2. For each integer candidate `N`, solve the broadcast contention model at that `N` and the same
   `F`, obtaining `S_broadcast(N,F)`.
3. Evaluate both sides of (27), or equivalently compute `U(N)` from (25).
4. Choose the largest consecutive feasible integer `N` before the first candidate that exceeds
   the ceiling. The project’s search uses candidates starting at `N=2` and returns zero if none
   pass. Its first-failure rule relies on utilisation increasing with `N`, which is checked by
   `tests/test_math_audit.py::TestNmaxSearchIsSound`.

The answer is scenario-specific, not an intrinsic maximum number of drones: changing the frame
size, record rate, batch size, PHY, or utilisation ceiling changes the test. In particular, this
calculation predicts a **saturation-utilisation capacity**, not the maximum `N` that meets a
delivery-probability target. The paper’s `V ≥ 0.95` drone capacity is obtained by direct ns-3
simulation per configuration, as described in `docs/02` §6e; it must not be reported as if it were
the result of (27).

`U=1` means offered frame rate equals the *saturation frame rate* under the model. It is not a
general theorem that a real or unsaturated network stops delivering frames at `U=1`; the actual
finite-load delivery, delay, and loss envelope requires a non-saturated analysis or simulation.
In particular, this derivation is a throughput-utilisation constraint, not a proof of a freshness
deadline.

## 6. Frame loss and frame-length scaling

“Frame loss” can refer to distinct events in this project. The following probabilities must not be
silently treated as the same quantity.

### 6.1 Independent bit errors: deriving the length-scaled frame-loss law

Let `β` be the probability that a transmitted bit is corrupted. Assume bit errors are independent,
and assume the compared frames experience the same `β`. If a frame occupies `F+o` bytes, where
`F` is its model payload and `o` is common per-frame overhead, then it contains `8(F+o)` bits.

For the whole frame to arrive without a bit error, all `8(F+o)` bits must be correct. Independence
means the probability of that intersection is the product of the per-bit success probabilities:

```text
P(frame survives | F,o) = (1-β)^(8(F+o)).
```

Consequently, its bit-error frame-loss probability is

```text
p_frame(F) = 1 - (1-β)^(8(F+o)).                            (28)
```

Often `β` is not known, but a reference frame’s loss probability `p_ref` is measured or supplied.
For a reference payload `F_ref` with the same overhead `o`, equation (28) gives

```text
1-p_ref = (1-β)^(8(F_ref+o)).                               (29)
```

Raise both sides of (29) to the length ratio
`r=(F+o)/(F_ref+o)`. Exponent multiplication gives

```text
(1-p_ref)^r
  = [(1-β)^(8(F_ref+o))]^((F+o)/(F_ref+o))
  = (1-β)^(8(F+o)).
```

The right side is the target frame’s survival probability, so complementing yields the implemented
length-scaling law:

```text
p_frame(F)
  = 1 - (1-p_ref)^((F+o)/(F_ref+o)).                         (30)
```

This law has useful checks:

* If `F=F_ref`, the exponent is one and (30) returns exactly `p_ref`.
* If `F>F_ref` and `0<p_ref<1`, the exponent exceeds one, survival decreases, and frame loss
  increases.
* If `F<F_ref`, the exponent is between zero and one, so the predicted bit-error loss decreases.
* If `p_ref=0`, the model returns zero loss at every finite length; the reference contains no
  information from which to infer a nonzero `β`.

The formula requires `F_ref+o>0`, `F+o>0`, and `0≤p_ref<1`, matching the implementation’s input
guards. The overhead must represent bytes whose bits are exposed to the same error process and
which are present in both frame types. `frame.length_scaled_loss` implements (30).

**What this law does not model:** collisions, hidden terminals, capture, burst errors, FEC
correction, retransmission, changing channel quality, or errors correlated across bits. In
particular, frame duration and frame length are related by the PHY airtime formula in §2, but
equation (30) is a length-scaled error model—not a general theorem that loss probability is a
function of airtime alone. It assumes a constant independent per-bit error rate across the
compared frames.

### 6.2 Contention loss is different from bit-error loss

In Bianchi unicast, `p_c` from (9) is the probability that a **particular transmission attempt**
collides, conditional on that station attempting. Because unicast can retransmit, `p_c` is not the
probability that a packet is ultimately discarded; retry limits and retransmission policy would be
needed for that.

In the broadcast CFP model, the implementation also reports

```text
p_success
  = [p_ss + E[N_sf]]/[p_bs + E[N_bf]],                       (31)
```

the fraction of modelled busy transmission periods that contain exactly one transmitter. Under
the model’s collision rule, the complementary fraction

```text
p_collision,busy = 1-p_success                              (32)
```

is the collision fraction among busy periods. It is not the length-scaled PHY error probability
from (30), and `p_success` should not be read as a per-source packet’s final delivery probability
under every load regime.

If, for a separate approximation, collision and PHY-bit-error events are assumed independent for
one broadcast attempt, let `p_c,busy` be the collision probability conditioned on a busy period
and let `p_bit` be the bit-error loss conditional on no collision. The probability of successful
delivery is then `(1-p_c,busy)(1-p_bit)`, giving

```text
p_total_loss = 1-(1-p_c,busy)(1-p_bit)
             = p_c,busy + p_bit - p_c,busy p_bit.            (33)
```

This combination is valid only when the two events are defined conditionally as above and treated
as independent. If the reference `p_ref` was measured end-to-end and already includes collisions,
applying (32) again would double-count collision loss. The project’s saturation-goodput model
accounts for collisions in its expected successful-frame numerator and airtime denominator; it
does not feed equation (30) back into `broadcast_dcf.solve`.

## 7. Worked arithmetic checks

These are substitutions into the equations above, not new performance claims.

### 6.1 OFDM symbol quantisation

At 6 Mb/s, `T_sym=4 μs`, hence 24 bits/symbol. For the 1436 B MPDU:

```text
B_data = 16 + 8·1436 + 6 = 11,510 bits
N_sym  = ceil(11,510/24) = ceil(479.583…) = 480
PPDU   = 20 μs + 480·4 μs = 1,940 μs.
```

For the 14 B ACK:

```text
B_data = 16 + 8·14 + 6 = 134 bits
N_sym  = ceil(134/24) = 6
PPDU   = 20 μs + 6·4 μs = 44 μs.
```

### 6.2 Bianchi probabilities at one fixed-point iterate

For illustration only, if `N=2` and a trial `τ=0.1`, the conditional collision probability is

```text
p_c = 1-(1-0.1)^(2-1) = 0.1.
```

This is one iterate, not necessarily the converged Bianchi solution. The converged answer must
satisfy both (7) and (9); the code’s fixed-point residual checks those two equations.

### 6.3 Broadcast one-slot probabilities

For `n=2` and `W_0=16`, equation (14) gives `τ_s=2/16=0.125`. Then

```text
p_bs = 1-(1-0.125)^2 = 0.234375,
p_ss = 2·0.125·(1-0.125) = 0.21875.
```

The first is the probability of any busy SBP slot; the second is the probability of exactly one
transmitter in that slot. Their difference is the probability of a collision in that SBP slot.

## 8. Source register and implementation correspondence

### Primary model sources

1. G. Bianchi, “Performance Analysis of the IEEE 802.11 Distributed Coordination Function,”
   *IEEE Journal on Selected Areas in Communications*, 18(3), 535–547, 2000.
   DOI: [10.1109/49.840210](https://doi.org/10.1109/49.840210). Source of the saturated unicast
   DCF fixed point and throughput model.
2. X. Ma and X. Chen, “Saturation Performance of IEEE 802.11 Broadcast Networks,”
   *IEEE Communications Letters*, 11(8), 686–688, 2007.
   DOI: [10.1109/LCOMM.2007.070040](https://doi.org/10.1109/LCOMM.2007.070040). Source identifying
   the broadcast CFP model. The project literature register flags a misprint in this letter’s
   equation for `p_ss`; use the journal equation below for that term.
3. X. Ma and X. Chen, “Performance Analysis of IEEE 802.11 Broadcast Scheme in Ad Hoc Wireless
   LANs,” *IEEE Transactions on Vehicular Technology*, 57(6), 3757–3768, 2008.
   DOI: [10.1109/TVT.2008.918731](https://doi.org/10.1109/TVT.2008.918731). Authoritative source
   used by the project for broadcast equations, especially journal equation (8) for the
   single-transmitter success probability.
4. IEEE Std 802.11-2016, Tables 17-4, 17-5, and 17-21 for OFDM timing and
   §10.3.2.3 for DIFS, as transcribed and cross-checked against the ns-3.48 source notes
   (`wifi-standard-constants.h`, `ofdm-phy.cc`) in [`phy.py`](../src/authbc/models/phy.py).
   The project’s 802.11a constants are 20 MHz OFDM, 6 Mb/s, 4 μs symbols, 20 μs preamble plus
   SIGNAL, SIFS 16 μs, and 9 μs slots.
5. I. Tinnirello, G. Bianchi, and Y. Xiao, “Refinements on IEEE 802.11 Distributed Coordination
   Function Modeling Approaches,” *IEEE Transactions on Vehicular Technology*, 59(3), 1055–1067,
   2010. Discusses refinements to the unicast DCF abstraction, including anomalous slots. It is
   context for known model limitations, not an extra term silently added to equations (12)–(13).

The source register, including the project’s roles for the Bianchi and Ma–Chen papers, is
[`literature/README.md`](./literature/README.md). Equation summaries and current validation scope
are in [`02_MATHEMATICAL_FOUNDATIONS.md`](./02_MATHEMATICAL_FOUNDATIONS.md) §6–6a.

### Code that implements the equations

| Derivation | Implementation |
|---|---|
| OFDM symbols, PPDU, MPDU, `T_s`, `T_c`, broadcast airtime | [`bianchi.py`](../src/authbc/models/bianchi.py) |
| Bianchi `τ(p_c)`, `p_c(τ,N)`, fixed-point solver, slot average, goodput | [`bianchi.py`](../src/authbc/models/bianchi.py) |
| Ma–Chen `τ_s`, SBP/CFP probabilities and truncated sums, broadcast goodput | [`broadcast_dcf.py`](../src/authbc/models/broadcast_dcf.py) |
| PHY parameterization, broadcast airtime, `U`, and `N_max` search | [`phy.py`](../src/authbc/models/phy.py) |
| Reference-length scaling of independent-bit-error frame loss | [`frame.py`](../src/authbc/models/frame.py) |
| Detailed model summary and stated validation bounds | [`02_MATHEMATICAL_FOUNDATIONS.md`](./02_MATHEMATICAL_FOUNDATIONS.md) §6–6a |

The broadcast implementation is checked against NS-3 in the experiment described by docs/02
§6a. Agreement with that simulator is validation over the stated configuration and tested
parameter range; it is not proof that the assumptions hold in all deployments.

# The hardware simulation with F144's errors fixed: a trial on the stored sessions

*2026-12-31. Asked by Mohamed: try it here first; no board session. **A development check, not a
validation and not a registration.** V1a, C2 and V1b are the sessions the errors were found on. No
registered outcome, and nothing in the paper or thesis, changes.*

Code: `analysis/hw_sim_fixed.py`, `src/authbc/sim/dcf_matched.py` (`tie_collides`, off by default).
Tests: `tests/test_hw_sim_fixed.py`. Table: `results/raw/hw_sim_fixed.csv`.

## Expected, written before the comparison was run

1. **Tie rule alone (δ = 4 µs):** the collision rate rises 2–6 %, as F144's 4.1 µs column; it stays
   under the hardware's at nearly every point (−43 … −7 %).
2. **With capture:** the loss at δ = 4 µs falls to about ¾ of that, so it is now **too low** almost
   everywhere. The old agreement at V1b's three loads disappears. That is the two errors separating.
3. **δ from 4 to 15 µs:** changes the loss by tens of per cent at low load, little at high load. The
   counter grids after a frame are at most 4 µs apart modulo a slot (10, 14, 13, 11 µs), so above
   4 µs only frames that find the medium idle are affected. The hardware should fall inside the
   range at most points, not at A22.
4. **W1r's pairs** (two senders, so capture plays no part; not used in the calibration or the
   diagnosis): the hardware inside the range if (3) is the right cause. This is the most useful check.

"""The on-air timeline (analysis/hw_overlap.py). It is checked first on synthetic windows whose
answer is known, then on two committed W1aa windows against an independent recount by a simpler
method."""
from __future__ import annotations

import bisect
import csv
import statistics as st
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "analysis"))
import hw_overlap as ho  # noqa: E402

TF = ho.T_F_US


class TestTheClockMap:
    def test_offset_drift_and_jitter_are_recovered_despite_late_outliers(self) -> None:
        rng = np.random.default_rng(1)
        x = np.sort(rng.uniform(0, 22e6, 5000))
        y = 812.0 + (1 + 17e-6) * x + rng.normal(0, 4.0, len(x))
        late = rng.random(len(x)) < 0.02
        y[late] += rng.uniform(300, 3000, late.sum())                  # rare long kernel delays
        m = ho.fit_map(x, y)
        assert m.a == pytest.approx(812.0, abs=0.5)
        assert (m.b - 1) * 1e6 == pytest.approx(17.0, abs=0.1)
        assert m.sd_us == pytest.approx(4.0, rel=0.1)
        assert m.n - m.kept == pytest.approx(late.sum(), abs=5)

    def test_a_perfect_line_keeps_every_point(self) -> None:
        x = np.arange(100.0)
        m = ho.fit_map(x, 3.0 + 2.0 * x)
        assert (m.a, m.b, m.kept) == (pytest.approx(3.0), pytest.approx(2.0), 100)


def _rx(true_end: dict[int, dict[int, float]], clocks: dict[int, tuple[float, float]],
        rng: np.random.Generator, jitter_us: float = 2.0) -> ho.Rx:
    """Every monitor receives every other sender's frames, on its own clock (ns)."""
    return {r: {s: {q: round((off + (1 + ppm * 1e-6) * t + rng.normal(0, jitter_us)) * 1e3)
                    for q, t in d.items()} for s, d in true_end.items() if s != r}
            for r, (off, ppm) in clocks.items()}


class TestTheTimeline:
    def test_every_frame_lands_on_the_reference_clock(self) -> None:
        rng = np.random.default_rng(2)
        true = {s: {q: 1e5 + q * 8000.0 + s * 2000.0 for q in range(800)} for s in (1, 2, 3, 4)}
        rx = _rx(true, {1: (0.0, 0.0), 2: (5e4, 6.5), 3: (-3e4, -28.0)}, rng)
        tl = ho.timeline(rx)
        assert tl.maps[1] is ho.IDENTITY
        assert all(m.sd_us < 5 for r, m in tl.maps.items() if r != 1)
        shift = tl.on[4][0] - true[4][0]                    # t0 is the first receive time
        err = [tl.on[s][q] - true[s][q] - shift for s in true for q in true[s]]
        assert max(abs(e) for e in err) < 10


class TestOverlaps:
    def test_frames_closer_than_t_f_overlap_and_the_offset_is_signed(self) -> None:
        tl = ho.Timeline({1: {0: 0.0, 1: 5000.0, 2: 9000.0}, 2: {0: 30.0, 1: 5000.0 + TF + 1}},
                         {1: ho.IDENTITY}, 0)
        assert sorted(ho.overlaps(tl, 1, 2)) == [-30.0]
        assert sorted(ho.overlaps(tl, 2, 1)) == [30.0]

    def test_back_to_back_frames_do_not_overlap(self) -> None:
        tl = ho.Timeline({1: {0: 0.0}, 2: {0: TF + 50.0}}, {1: ho.IDENTITY}, 0)
        assert len(ho.overlaps(tl, 1, 2)) == 0


class TestTheClasses:
    """Monitors 1-3 and sender 4; frame q of sender 4 is built into one class each."""

    @staticmethod
    def _case() -> tuple[ho.Rx, ho.Timeline, dict[int, int]]:
        on = {4: {0: 10_000.0, 1: 20_000.0, 2: 30_000.0, 3: 40_000.0},   # 4 is untimed
              1: {0: 10_005.0},                       # with 4's frame 0: half duplex at monitor 1
              2: {0: 20_010.0, 1: 40_000.0},          # frame 1 overlaps 2; frame 3 overlaps 2 and 3
              3: {0: 40_020.0}}
        rx: ho.Rx = {1: {4: {1: 1, 2: 1}, 2: {0: 1, 1: 1}, 3: {0: 1}},
                     2: {4: {2: 1}, 1: {0: 1}, 3: {0: 1}},
                     3: {4: {0: 1, 1: 1, 2: 1}, 1: {0: 1}, 2: {1: 1}}}
        return rx, ho.Timeline(on, {1: ho.IDENTITY}, 0), {4: 5, 1: 1, 2: 2, 3: 1}

    def test_each_frame_is_in_its_class_and_the_losses_add_up(self) -> None:
        rx, tl, sent = self._case()
        at1 = ho.classify(rx, tl, sent)[(4, 1)]
        assert at1["half_duplex"] == (1, 1)                            # frame 0: monitor 1 sending
        assert at1["overlap_2"] == (1, 0)                              # frame 1: captured at 1
        assert at1["clean"] == (1, 0)                                  # frame 2
        assert at1["overlap_2+"] == (1, 1)                             # frame 3: with 2 and 3
        assert at1["untimed"] == (1, 1)                                # frame 4
        for d in ho.classify(rx, tl, sent).values():
            assert sum(v[1] for v in d.values() if isinstance(v, tuple)) == d["lost"]
            assert sum(v[0] for v in d.values() if isinstance(v, tuple)) == d["sent"]


class TestTheResendResponse:
    def test_waiting_frames_that_start_with_the_resend_or_defer_are_counted_apart(self) -> None:
        # x (sender 2) sends frame k, then re-sends 50 µs after it ends. y (sender 4) was waiting
        # for three of them: it starts with the re-send twice and defers once.
        gap = 50.0
        on = {2: {}, 4: {}}
        sched = np.empty(4)
        for k in range(4):
            a = 100_000.0 * (k + 1)                                    # x's first frame ends
            on[2][2 * k] = a
            on[2][2 * k + 1] = a + gap + TF                            # the re-send's end
            resend_start = a + gap
            if k < 2:
                on[4][k] = resend_start + 3 + TF                       # same slot
            elif k == 2:
                on[4][k] = a + gap + TF + 55 + TF                      # defers, then goes after it
            else:
                on[4][k] = a + 900 + TF                                # not waiting
            sched[k] = a - 500 if k < 3 else a + 800
        tl = ho.Timeline(on, {1: ho.IDENTITY}, 0)
        c = ho.resend_response(tl, 2, 4, sched)
        assert c == {"resends": 4, "waiting": 3, "same_slot_waiting": 2, "deferred_waiting": 1,
                     "same_slot_not_waiting": 0}


class TestHiddenPartners:
    def test_an_untimed_frame_finds_the_frame_its_sender_could_not_hear(self) -> None:
        # Monitor 2 sends frames 0..2, each 300 µs after its send instant; frame 1 is untimed (lost
        # everywhere). Sender 1's frame starts inside frame 1's bracket and monitor 2 did not
        # receive it: a partner. Nothing of sender 1 lies 5-13 ms away: the null is zero.
        own = {0: 10_000.0 + TF, 2: 14_000.0 + TF}
        log_ns = {0: 9_700_000, 1: 11_000_000, 2: 13_700_000}
        on = {2: own, 1: {0: 12_000.0 + TF}, 3: {0: 50_000.0 + TF}}
        tl = ho.Timeline(on, {1: ho.IDENTITY, 2: ho.IDENTITY}, 0)
        rx: ho.Rx = {2: {1: {}, 3: {0: 1}}}
        h = ho.hidden_partners(rx, tl, {2: log_ns})[2]
        assert (h["isolated_untimed"], h["partnered"], h["by"]) == (1, 1, {1: 1})
        assert h["null"] == 0.0

    def test_a_bracket_without_a_lost_frame_has_no_partner(self) -> None:
        own = {0: 10_000.0 + TF, 2: 14_000.0 + TF}
        log_ns = {0: 9_700_000, 1: 11_000_000, 2: 13_700_000}
        on = {2: own, 1: {0: 12_000.0 + TF}}
        tl = ho.Timeline(on, {1: ho.IDENTITY, 2: ho.IDENTITY}, 0)
        h = ho.hidden_partners({2: {1: {0: 1}}}, tl, {2: log_ns})[2]     # 2 received it
        assert (h["isolated_untimed"], h["partnered"]) == (1, 0)


class TestTheBalanceBound:
    def test_w1aa_tplink_and_pi_b_as_measured(self) -> None:
        # pre1 (TP-Link 6.68 %, pi-B 7.48 %) and the run (4.12 %, 5.31 %): one common level
        # cannot be within 1.25x of both states; the best is sqrt(7.48/4.12).
        level, worst = ho.common_level_bound([[6.68, 7.48], [4.12, 5.31]])
        assert level == pytest.approx(np.sqrt(7.48 * 4.12))
        assert worst == pytest.approx(np.sqrt(7.48 / 4.12))
        assert 1.34 < worst < 1.35

    def test_one_state_is_bounded_by_its_own_spread(self) -> None:
        assert ho.common_level_bound([[5.0, 6.0]])[1] == pytest.approx(1.2)


W1AA = REPO / "results" / "hw" / "channel24" / "w1aa_2026-12-07"


class TestTheSpreadsNoise:
    def test_identical_windows_have_no_noise(self) -> None:
        w = {1: 0.05, 2: 0.06, 3: 0.07, 4: 0.075}
        assert ho.spread_bootstrap([w, w, w, w]) == pytest.approx((1.5, 1.5, 1.5))

    def test_the_interval_holds_the_spread_of_the_means_and_is_seeded(self) -> None:
        # Each sender's three values are 0.06, 0.07 and 0.08 in some order, so the full sample's
        # means are all 0.07. A draw holding each window once (6 of 27) has spread 1.
        ws = [{1: 0.07, 2: 0.07, 3: 0.06}, {1: 0.06, 2: 0.08, 3: 0.07}, {1: 0.08, 2: 0.06, 3: 0.08}]
        p5, p50, p95 = ho.spread_bootstrap(ws)
        assert p5 == pytest.approx(1.0)
        assert p95 > 1.1
        assert ho.spread_bootstrap(ws) == (p5, p50, p95)

    def test_window_losses_average_to_w1gs_sender_means(self) -> None:
        import dsss_w1g as w1g
        session = W1AA / "w1aa_2026-12-07_run"
        per = ho.window_losses(session, "G31")
        assert len(per) == 4
        means = {s: float(np.mean([w[s] for w in per.values()])) for s in (1, 2, 3, 4)}
        assert means == pytest.approx(w1g.sender_means(session, "G31"), abs=1e-12)
        assert max(means.values()) / min(means.values()) == pytest.approx(1.763, abs=5e-4)


def _simple_same_slot(session: Path, tag: str) -> int:
    """The same-slot TP-Link-pi-B pairs from two monitors only: pi-B's frames as pi-A stamped them,
    the TP-Link's as the Pi 3 stamped them. The Pi 3's clock is moved onto pi-A's by the median
    offset in ten blocks of common frames. No code of the module is used."""
    def read(n: int) -> dict[int, dict[int, float]]:
        out: dict[int, dict[int, float]] = {}
        with open(session / f"node{n}" / f"rxts_node{n}_{tag}.csv") as fh:
            for r in csv.DictReader(fh):
                sender = int(r["src"].rsplit(".", 1)[1])
                out.setdefault(sender, {})[int(r["seq"])] = int(r["t_ns"]) / 1e3
        return out
    a, p3 = read(1), read(3)
    pairs = sorted((p3[s][q], a[s][q] - p3[s][q]) for s in (2, 4) for q in p3[s] if q in a[s])
    k = len(pairs) // 10
    blocks = [(pairs[min((i + 1) * k, len(pairs)) - 1][0],
               st.median(d for _, d in pairs[i * k:(i + 1) * k])) for i in range(10)]

    def to_a(t: float) -> float:
        return t + next((d for hi, d in blocks if t <= hi), blocks[-1][1])
    tp = sorted(to_a(t) for t in p3[4].values())
    n = 0
    for t in a[2].values():
        i, j = bisect.bisect_left(tp, t - 40), bisect.bisect_right(tp, t + 40)
        n += j - i
    return n


@pytest.mark.parametrize(("session", "same_slot", "overlaps"), [
    ("w1aa_2026-12-07_pre1", 127, 140),
    ("w1aa_2026-12-07_run", 27, 39),
])
class TestTwoCommittedWindows:
    def test_the_same_slot_count_matches_an_independent_recount(
            self, session: str, same_slot: int, overlaps: int) -> None:
        assert _simple_same_slot(W1AA / session, "04_G31_125fps") == same_slot

    def test_the_module_reads_the_window_as_the_desk_study_did(
            self, session: str, same_slot: int, overlaps: int) -> None:
        rows = ho.window_rows(W1AA / session, "04_G31_125fps")
        g = {(r["measure"], r["s"], r["r"], r["cls"]): r["value"] for r in rows}
        assert (g[("overlaps", 2, 4, "")], g[("same_slot", 2, 4, "")]) == (overlaps, same_slot)
        assert all(v < ho.MAP_SD_MAX_US for (m, *_), v in g.items() if m == "map_sd_us")
        for (m, s, r, _), lost in g.items():
            if m == "lost":
                assert lost == sum(v for (mm, ss, rr, _), v in g.items()
                                   if mm == "class_lost" and (ss, rr) == (s, r))

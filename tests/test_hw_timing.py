"""Option 2's bench module (`analysis/hw_timing.py`): the register word, the plans and node 4's
timing hook against the Pis' schedule, the both-waiting count on cases worked by hand, the pick's
rule, and known answers on J2's committed windows (the start-after figures of the 2026-12-08 desk
check, and one window's both-waiting counts re-counted by an independent brute-force loop)."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]
import hw_join_state as js  # noqa: E402
import hw_overlap as ho  # noqa: E402
import hw_session as hs  # noqa: E402
import hw_timing as ht  # noqa: E402

RUNNER4 = REPO / "hw" / "channel" / "run_window_plan_tplink_pi.sh"
RUNNER_PI = REPO / "hw" / "channel" / "run_window_plan2.sh"
J2 = REPO / "results" / "hw" / "channel24" / "j2_2026-12-08"
J2_SESSIONS = [J2 / f"j2_2026-12-08_s{i}" for i in (1, 2, 3)]
START = "1796700000"


def _dry(*cmd: str) -> list[str]:
    out = subprocess.run(["bash", *cmd], check=True, capture_output=True, text=True,
                         env={"DRY": "1", "PATH": "/usr/bin:/bin"}).stdout
    return [ln for ln in out.splitlines() if ln.startswith("window")]


def _timeline(session: Path, tag: str) -> tuple[ho.Timeline, dict[int, np.ndarray]]:
    tl = ho.timeline({r: hs.timestamps(session, r, tag) for r in ht.PIS})
    sched = {y: ho.scheduled_starts(tl, y, ho.schedule_offsets_us(y, tag,
                                                                  ho._sent(session, y, tag)))
             for y in ht.STATIONS}
    return tl, sched


# ---- the register word and the plans ----------------------------------------------------------
class TestSettings:
    def test_the_be_word_has_wmmonassocrsps_layout(self) -> None:
        # Turbo EDCA's two constants (hal/hal_dm.c:376-377) and a target word.
        assert ht.be_word(0x2B, txop=0x5E) == ht.TURBO_UL == 0x5EA42B
        assert ht.be_word(0x2B) == ht.TXOP0 == 0xA42B
        assert ht.be_word(86) == 0x0000A456

    def test_an_aifs_beyond_eight_bits_is_refused(self) -> None:
        with pytest.raises(ValueError):
            ht.be_word(256)

    def test_timing_lines_round_trip(self) -> None:
        line = ht.timing_line("T94", ht.SLOT_20, ht.be_word(86))
        assert line == "# timing T94 slot=0x14 be=0x0000a456"
        assert ht.timings(line + "\n") == {"T94": (0x14, 0xA456)}

    def test_the_offset_is_b1s_p50_less_the_aifs_it_ran_with(self) -> None:
        assert ht.offset_us(51.2) == 8 and ht.offset_us(63.4) == 20


class TestPlans:
    def test_run_1_file_equals_the_generator(self) -> None:
        assert ht.PLANS["b01"].read_text() == ht.plan_b01()

    def test_run_2_file_equals_the_generator_at_b1s_offset(self) -> None:
        # o = round(52.93 - 43) = 10: run 1's B1P and B1G pooled (LOGBOOK 2026-12-09, run 1).
        assert ht.PLANS["b2"].read_text() == ht.plan_b2(10)

    def test_run_1_times_only_b1_and_b1b(self) -> None:
        tm = ht.timings(ht.plan_b01())
        assert tm == {"B1R": (0x14, ht.TURBO_UL), "B1P": (0x14, ht.TURBO_UL),
                      "B1G": (0x14, ht.TURBO_UL), "B1bR": (0x14, ht.TXOP0)}
        labels = [lab for _, lab, _ in ht.plan_rows(ht.plan_b01())]
        assert labels == ["R4", "PB", "G31", "B1R", "B1P", "B1G", "B1bR"]

    @pytest.mark.parametrize("offset", [8, 20])
    def test_run_2_is_a_latin_square_then_a_rejoin(self, offset: int) -> None:
        text = ht.plan_b2(offset)
        labels = [lab for _, lab, _ in ht.plan_rows(text)]
        square = [labels[i:i + 3] for i in (0, 3, 6)]
        assert all(sorted(r) == ["T70", "T82", "T94"] for r in square)
        assert all(sorted(c) == ["T70", "T82", "T94"] for c in zip(*square, strict=True))
        assert labels[9:] == ["J", "J", "A70", "A82", "A94"]
        tm = ht.timings(text)
        for t in ht.TARGETS_US:
            assert tm[f"T{t}"] == tm[f"A{t}"] == (0x14, ht.be_word(t - offset))
        first = next(ln for ln in text.splitlines() if not ln.startswith("#"))
        assert first.endswith(f"25 {ht.POWERS}")


class TestRunner:
    @pytest.mark.parametrize("text", [ht.plan_b01(), ht.plan_b2(8)])
    def test_its_schedule_is_the_pis_and_it_times_the_mapped_windows(
            self, text: str, tmp_path: Path) -> None:
        plan = tmp_path / "plan.txt"
        plan.write_text(text)
        pis = _dry(str(RUNNER_PI), "1", START, str(plan))
        n4 = _dry(str(RUNNER4), START, str(plan))
        assert [" ".join(ln.split()[:13]) for ln in n4] == [
            " ".join(ln.split()[:13]) for ln in pis]
        tm = ht.timings(text)
        got = [m.group(1) if (m := re.search(r" timing (\S+) ", ln)) else None for ln in n4]
        want = [f"0x{tm[lab][0]:02x}/0x{tm[lab][1]:08x}" if lab in tm else None
                for _, lab, _ in ht.plan_rows(text)]
        assert got == want

    def test_an_untimed_window_after_a_timed_one_needs_a_rejoin(self, tmp_path: Path) -> None:
        plan = tmp_path / "plan.txt"
        plan.write_text("# nodes: 1,2,3\n" + ht.timing_line("T70", 0x14, 0xA43E) + "\n"
                        f"T70 {ht.LOAD}\nR4 {ht.SOLO}\n")
        r = subprocess.run(["bash", str(RUNNER4), START, str(plan)], capture_output=True,
                           text=True, env={"DRY": "1", "PATH": "/usr/bin:/bin"})
        assert r.returncode == 2 and "needs a rejoin" in r.stderr

    def test_a_malformed_timing_line_is_refused(self, tmp_path: Path) -> None:
        plan = tmp_path / "plan.txt"
        plan.write_text(f"# nodes: 1,2,3\n# timing T70 slot=14 be=0x0000a43e\nT70 {ht.LOAD}\n")
        r = subprocess.run(["bash", str(RUNNER4), START, str(plan)], capture_output=True,
                           text=True, env={"DRY": "1", "PATH": "/usr/bin:/bin"})
        assert r.returncode == 2 and "bad timing line" in r.stderr

    def test_turbo_edca_stops_before_0x508_is_written(self) -> None:
        # With Turbo EDCA running, hal_dm.c rewrites 0x508 within 2 s.
        body = RUNNER4.read_text().split("set_timing() {", 1)[1].split("\n}\n", 1)[0]
        assert body.index("dis_turboedca") < body.index('"508 ') < body.index('"51b ')

    def test_every_join_drops_the_held_timing(self) -> None:
        body = RUNNER4.read_text().split("join_cell() {", 1)[1].split("\n}\n", 1)[0]
        assert body.index("modprobe 8188eu") < body.index('TIMING_HELD=""')


# ---- the measures on cases worked by hand ------------------------------------------------------
def _tl(on: dict[int, dict[int, float]]) -> ho.Timeline:
    return ho.Timeline(on, {}, 0)


class TestCounts:
    T = ho.T_F_US

    def test_idle_instants_skip_ends_inside_another_frame(self) -> None:
        # Frames 1 and 2 overlap: only the later end is idle. Frame 4 stands alone.
        tl = _tl({1: {0: 5000.0}, 2: {0: 5500.0}, 4: {0: 9000.0}})
        assert ht.idle_instants(tl).tolist() == [5500.0, 9000.0]

    def test_pending_idle_and_untimed(self) -> None:
        timed, starts = np.array([0, 2]), np.array([100.0, 3000.0])
        sched = np.array([0.0, 1500.0, 2500.0])
        state, start = ht.pending(timed, starts, sched, 1000.0)          # seq 1 not yet offered
        assert state == "idle" and np.isnan(start)
        assert ht.pending(timed, starts, sched, 2000.0)[0] == "untimed"   # seq 1 offered, lost
        timed2, starts2 = np.array([0, 1]), np.array([100.0, 3000.0])
        assert ht.pending(timed2, starts2, sched, 2000.0) == ("pending", 3000.0)

    def test_same_slot_and_carrier_sense_misses(self) -> None:
        # One idle instant at 3000 (pi-B's frame 0 ends). Both the TP-Link and pi-B had a frame
        # offered: the TP-Link starts at 3050, pi-B at 3060 (same slot).
        t = self.T
        tl = _tl({2: {0: 3000.0, 1: 3060.0 + t}, 4: {0: 3050.0 + t}})
        sched = {2: np.array([0.0, 2000.0]), 4: np.array([2500.0])}
        c = ht.both_waiting(tl, sched)
        assert c == {2: {"both": 1, "same": 1, "tp_late": 0, "y_late": 0, "unresolved": 0}}
        tl = _tl({2: {0: 3000.0, 1: 3060.0 + t}, 4: {0: 3200.0 + t}})
        assert ht.both_waiting(tl, sched)[2]["tp_late"] == 1        # 140 µs into pi-B's frame

    def test_an_untimed_frame_is_unresolved_not_counted(self) -> None:
        t = self.T
        tl = _tl({2: {0: 3000.0}, 4: {0: 3050.0 + t}})               # pi-B's seq 1 never timed
        sched = {2: np.array([0.0, 2000.0]), 4: np.array([2500.0])}
        assert ht.both_waiting(tl, sched)[2] == {"both": 0, "same": 0, "tp_late": 0,
                                                 "y_late": 0, "unresolved": 1}


def _row(label: str, both: tuple[int, int, int], same: tuple[int, int, int],
         share_b: tuple[int, int]) -> dict[str, Any]:
    r: dict[str, Any] = {"label": label, "reads_ok": True, "sent_ok": True, "map_sd_max_us": 9.0,
                         "waiting_b": share_b[1], "same_b": share_b[0]}
    for y, b, s in zip(ht.PIS, both, same, strict=True):
        r[f"both{y}"], r[f"same{y}"] = b, s
    return r


class TestPick:
    def test_the_lowest_worst_share_wins(self) -> None:
        rows = [_row("T70", (100, 100, 100), (5, 5, 20), (2, 100)),
                _row("T82", (100, 100, 100), (5, 5, 10), (2, 100)),
                _row("T94", (100, 100, 100), (5, 5, 30), (2, 100))]
        assert ht.pick(rows)["pick"] == 82

    def test_a_tie_goes_to_the_target_nearest_94(self) -> None:
        rows = [_row("T70", (100, 100, 100), (5, 5, 10), (2, 100)),
                _row("T82", (100, 100, 100), (5, 5, 11), (2, 100)),
                _row("T94", (100, 100, 100), (5, 5, 11), (2, 100))]
        assert ht.pick(rows)["pick"] == 94

    def test_a_target_over_the_re_send_bound_is_not_eligible(self) -> None:
        rows = [_row("T70", (100, 100, 100), (5, 5, 1), (20, 100)),
                _row("T82", (100, 100, 100), (5, 5, 10), (10, 100)),
                _row("T94", (100, 100, 100), (5, 5, 30), (2, 100))]
        assert ht.pick(rows)["pick"] == 82                               # 0.10 is inside

    def test_none_eligible_and_too_few(self) -> None:
        over = [_row(f"T{t}", (100, 100, 100), (5, 5, 5), (50, 100)) for t in ht.TARGETS_US]
        assert ht.pick(over)["status"] == "none eligible"
        few = [_row(f"T{t}", (100, 49, 100), (5, 5, 5), (2, 100)) for t in ht.TARGETS_US]
        assert ht.pick(few) | {"per": None} == {"pick": None, "status": "repeat", "per": None}

    def test_an_invalid_window_is_left_out(self) -> None:
        rows = [_row("T70", (100, 100, 100), (5, 5, 1), (2, 100)) | {"reads_ok": False},
                _row("T70", (100, 100, 100), (5, 5, 20), (2, 100)),
                _row("T82", (100, 100, 100), (5, 5, 10), (2, 100)),
                _row("T94", (100, 100, 100), (5, 5, 30), (2, 100))]
        assert ht.pick(rows)["per"][70]["windows"] == 1 and ht.pick(rows)["pick"] == 82

    def test_reads_match(self) -> None:
        good = {"0x51b": [20.0, 20.0], "0x508": [float(0xA456)] * 2, "turbo": [0.0, 0.0]}
        assert ht.reads_match(good, (0x14, 0xA456)) is True
        assert ht.reads_match(good | {"0x51b": [20.0, 9.0]}, (0x14, 0xA456)) is False
        assert ht.reads_match(good | {"turbo": [0.0, 1.0]}, (0x14, 0xA456)) is False
        assert ht.reads_match({}, (0x14, 0xA456)) is False
        assert ht.reads_match(good, None) == ""


# ---- known answers on J2's committed windows ---------------------------------------------------
class TestJ2KnownAnswers:
    def test_the_start_after_figures_of_the_desk_check(self) -> None:
        # The 2026-12-08 desk check (scratch, written apart from this module), G31 s1-s3, cut 600.
        pooled: dict[int, list[np.ndarray]] = {y: [] for y in ht.STATIONS}
        for s in J2_SESSIONS:
            for tag in ho.tags(s, "G31"):
                tl, sched = _timeline(s, tag)
                for y in ht.STATIONS:
                    oth = tuple(o for o in ht.STATIONS if o != y)
                    g = ht.start_after(tl, y, sched[y], oth)
                    pooled[y].append(g)
                    assert np.array_equal(ht.start_after(tl, y, sched[y], oth, cut=100.0),
                                          js.start_gaps(tl, y, sched[y], oth))
        want = {1: (6847, 181.45595614984632, 221), 2: (6804, 177.0211800232646, 241),
                3: (6645, 98.7186866402626, 3379), 4: (1273, 50.68073111400008, 1219)}
        for y, (n, p50, lt100) in want.items():
            g = np.concatenate(pooled[y])
            assert (len(g), int(np.sum(g < 100))) == (n, lt100)
            assert float(np.percentile(g, 50)) == pytest.approx(p50, rel=1e-9)

    def test_both_waiting_equals_the_brute_force_recount(self) -> None:
        # One window, re-counted by a loop over every frame end (scratch opt2/brute_both.py).
        tl, sched = _timeline(J2_SESSIONS[1], "05_G31_125fps")
        assert len(ht.idle_instants(tl)) == 10395
        assert ht.both_waiting(tl, sched) == {
            1: {"both": 952, "same": 106, "tp_late": 3, "y_late": 2, "unresolved": 56},
            2: {"both": 993, "same": 115, "tp_late": 9, "y_late": 4, "unresolved": 75},
            3: {"both": 801, "same": 0, "tp_late": 1, "y_late": 4, "unresolved": 212}}

    def test_the_scored_rows_at_the_drivers_defaults(self) -> None:
        rows = ht.score_session(J2_SESSIONS[0], (J2_SESSIONS[0] / "plan_j2.txt").read_text())
        by = {r["window"]: r for r in rows}
        assert len(rows) == 22 and all(r["timing"] == "default" and r["reads_ok"] == ""
                                       for r in rows)
        r4 = by["03_R4_600fps"]
        assert (r4["cycle_us"], r4["read_51b"], r4["turbo"]) == (1962.4, "0x9", "Enable")
        g = by["04_G31_125fps"]
        assert (g["sent_ok"], g["both3"], g["same3"], g["waiting_b"], g["same_b"]) == (
            True, 799, 0, 98, 85)
        assert g["sa4_p50"] == 51.1 and g["read_508"] == "0x5ea42b"

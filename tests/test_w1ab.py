"""W1ab (predictions/W1ab.md, `analysis/dsss_w1ab.py`): the plans, node 4's runner on them, Part
A's claims on the committed data, the tuning step and the session score.

Known answers come from committed data:
* **negative controls**, untimed: J1's three sessions (Part A must STOP on A1, and A2-A4 must fail),
  W1aa's tuning rounds t3 / p1 (never TUNED) and W1aa's long run (VOID);
* **the positive control**, timed: Stage B run 2's T70 and A70 windows pass A2 and A3, and their
  deferral shares sit inside A4's bound, while A2 rejects every T82 / T94 window.
"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]
import dsss_w1aa as w1aa  # noqa: E402
import dsss_w1ab as ab  # noqa: E402
import dsss_w1m as w1m  # noqa: E402
import hw_join_state as js  # noqa: E402
import hw_timing as ht  # noqa: E402

PLANS = REPO / "experiments" / "channel24"
RUNNER4 = REPO / "hw" / "channel" / "run_window_plan_tplink_pi.sh"
RUNNER_PI = REPO / "hw" / "channel" / "run_window_plan2.sh"
HW = REPO / "results" / "hw" / "channel24"
J1 = HW / "j1_2026-12-08"
DIAG = HW / "diagtp_2026-12-07"
W1AA_RUN = HW / "w1aa_2026-12-07" / "w1aa_2026-12-07_run"
B2 = HW / "opt2_bench_2026-12-09" / "opt2_2026-12-09_b2"
START = "1796700000"
GENERATED = {"plan_w1ab_a.txt": ab.plan_a, "plan_w1ab_tune.txt": ab.tune_plan,
             "plan_w1ab.txt": ab.plan}


def _windows(lines: list[str]) -> list[str]:
    return [ln for ln in lines if ln.strip() and not ln.startswith("#")]


def _dry(runner: Path, *args: str) -> list[str]:
    out = subprocess.run(["bash", str(runner), *args], check=True, capture_output=True,
                         text=True, env={"DRY": "1", "PATH": "/usr/bin:/bin"}).stdout
    return [ln for ln in out.splitlines() if ln.startswith("window")]


# ----------------------------------------------------------------------------------- plans
class TestPlans:
    def test_the_timing_is_t70_at_stage_bs_offset(self) -> None:
        assert ab.TARGET_US - ab.OFFSET_US == 60
        assert ab.TIMING == (0x14, 0x0000A43C)
        # run 2's T70 line, the setting Stage B measured
        assert ht.timings((PLANS / "plan_opt2_b2.txt").read_text())["T70"] == ab.TIMING

    @pytest.mark.parametrize("name", sorted(GENERATED))
    def test_tracked_plans_are_generated_at_the_start_powers(self, name: str) -> None:
        assert (PLANS / name).read_text() == ab.text_of(GENERATED[name]())

    def test_part_a_is_j1s_plan_window_for_window(self) -> None:
        assert _windows(ab.plan_a()) == _windows(js.plan_text().splitlines())
        assert js.POWERS == w1m.format_powers(ab.START_POWERS)

    def test_the_tuning_and_the_long_run_are_w1aas_windows(self) -> None:
        p = {1: 500, 2: 1400, 3: 1000, 4: None}
        assert _windows(ab.tune_plan(p)) == _windows(w1aa.tune_plan(p))
        assert _windows(ab.plan(p)) == _windows(w1aa.plan(p))
        assert len(_windows(ab.plan(p))) == 52

    @pytest.mark.parametrize("name", sorted(GENERATED))
    def test_every_label_is_timed_and_only_t70_is_used(self, name: str) -> None:
        text = ab.text_of(GENERATED[name]())
        labels = {lab for _, lab, _ in ht.plan_rows(text)} - {js.REJOIN}
        tm = ht.timings(text)
        assert set(tm) == labels and set(tm.values()) == {ab.TIMING}

    def test_a_stale_plan_copy_is_refused(self, tmp_path: Path) -> None:
        (tmp_path / ab.PLAN.name).write_text(ab.text_of(ab.plan(ab.START_POWERS)))
        ab.check_copy(tmp_path, ab.PLAN.name, ab.plan(ab.START_POWERS))
        with pytest.raises(ValueError):
            ab.check_copy(tmp_path, ab.PLAN.name, ab.plan({1: 500, 2: None, 3: 900, 4: None}))


# ---------------------------------------------------------------------------------- runner
class TestRunner:
    @pytest.mark.parametrize("name", sorted(GENERATED))
    def test_node_4_keeps_the_pis_schedule_and_times_every_window(
            self, name: str, tmp_path: Path) -> None:
        plan = tmp_path / name
        plan.write_text(ab.text_of(GENERATED[name]()))
        pis, n4 = _dry(RUNNER_PI, "1", START, str(plan)), _dry(RUNNER4, START, str(plan))
        assert [" ".join(ln.split()[:13]) for ln in n4] == [" ".join(ln.split()[:13])
                                                            for ln in pis]
        for ln in n4:
            rejoin = ln.split()[2] == js.REJOIN
            assert ("timing 0x14/0x0000a43c" in ln) != rejoin, ln
            assert " pin " not in ln, ln

    def test_a_one_digit_p_label_is_never_a_gain(self, tmp_path: Path) -> None:
        # Found at this registration: J2's hook read W1h's P9 windows as "hold the gain at 9".
        n4 = _dry(RUNNER4, START, str(PLANS / "plan_w1aa.txt"))
        assert sum(" P9 " in ln for ln in n4) == 4
        assert not any(" pin " in ln for ln in n4)

    def test_j2s_two_digit_gains_still_pin(self) -> None:
        n4 = _dry(RUNNER4, START, str(PLANS / "plan_j2.txt"))
        pins = [ln.split(" pin ")[1].split()[0] for ln in n4 if " pin " in ln]
        assert sorted(set(pins)) == ["56", "59"] and len(pins) == 16


# ---------------------------------------------------------------------------------- Part A
def _row(window: str, join: int, **kw: Any) -> dict[str, Any]:
    base: dict[str, Any] = {"window": window, "label": js.PROBE, "join": join, "reads_ok": True,
                            "sa4_p50": 93.0, "waiting_b": 150, "same_b": 0, "share_b": 0.0,
                            "both1": 1400, "same1": 40, "both2": 1400, "same2": 50,
                            "cycle_us": ""}
    return base | kw


def _joins(n: int, usable: int) -> list[dict[str, Any]]:
    return [{"join": j, "usable": j < usable, "tp_p50": 93.0} for j in range(n)]


def _synthetic(**override: Any) -> list[dict[str, Any]]:
    rows = [_row(f"{2 * j + k:02d}_G31_125fps", j) for j in range(6) for k in range(2)]
    for i, kw in override.items():
        rows[int(i[1:])] |= kw
    return rows


def _held(rows: list[dict]) -> dict[str, Any]:
    return {r["what"].rsplit("(", 1)[-1].rstrip(")"): r["held"] for r in rows
            if r["what"].endswith(("(A1)", "(A2)", "(A3)", "(A4)"))}


class TestClaims:
    MEANS = {1: 0.056, 2: 0.064, 3: 0.074, 4: 0.035}

    def test_all_held_proceeds(self) -> None:
        rows, verdict = ab.claims_a(_synthetic(), _joins(6, 6), self.MEANS)
        assert verdict == "PROCEED" and set(_held(rows).values()) == {True}

    def test_one_window_off_target_is_allowed_two_are_not(self) -> None:
        one = _synthetic(w3={"sa4_p50": 100.0})
        assert _held(ab.claims_a(one, _joins(6, 6), self.MEANS)[0])["A2"] is True
        two = _synthetic(w3={"sa4_p50": 100.0}, w8={"sa4_p50": 86.9})
        assert _held(ab.claims_a(two, _joins(6, 6), self.MEANS)[0])["A2"] is False

    def test_a3_fails_on_resends_on_same_slot_and_on_too_few_cases(self) -> None:
        for kw in ({"share_b": 0.16}, {"same2": 141}, {"waiting_b": 59}, {"both1": 49}):
            rows, verdict = ab.claims_a(_synthetic(w5=kw), _joins(6, 6), self.MEANS)
            assert _held(rows)["A3"] is False and verdict == "STOP (A3 failed)", kw

    def test_a4_is_the_deferral_ratio_across_joins(self) -> None:
        ok = _synthetic(w0={"same_b": 7}, w1={"same_b": 7})        # 1 - 14/300 = 0.9533
        assert _held(ab.claims_a(ok, _joins(6, 6), self.MEANS)[0])["A4"] is True
        bad = _synthetic(w0={"same_b": 8}, w1={"same_b": 8})       # 0.9467: 1.0563x
        assert _held(ab.claims_a(bad, _joins(6, 6), self.MEANS)[0])["A4"] is False

    def test_five_usable_joins_are_valid_four_are_void(self) -> None:
        rows, verdict = ab.claims_a(_synthetic(), _joins(6, 5), self.MEANS)
        assert rows[0]["held"] is True and verdict == "PROCEED"
        rows, verdict = ab.claims_a(_synthetic(), _joins(6, 4), self.MEANS)
        assert rows[0]["held"] is False and verdict == "STOP (Part A void)"
        assert all(str(h).startswith("void") for k, h in _held(rows).items() if k != "A1")

    def test_a_timing_drift_is_a_failure_report(self) -> None:
        rows, verdict = ab.claims_a(_synthetic(w11={"reads_ok": False}), _joins(6, 6),
                                    self.MEANS)
        assert verdict == "STOP (the timing drifted: a Failure Report)"


class TestPartAKnownAnswers:
    # J1's sessions, untimed: valid by J1's rules, and every claim but A1's validity fails.
    DEFER_RATIO = {"s1": "3.8748", "s2": "3.2207", "s3": "1.9409"}

    @pytest.mark.parametrize("name", sorted(DEFER_RATIO))
    def test_j1s_untimed_sessions_stop(self, name: str) -> None:
        _, joins, rows = ab.score_a(J1 / f"j1_2026-12-08_{name}")
        assert all(j["usable"] for j in joins) and rows[0]["measured"] == "6/6 joins"
        held = _held(rows)
        assert held == {"A1": False, "A2": False, "A3": False, "A4": False}
        a4 = next(r for r in rows if r["what"].endswith("(A4)"))
        assert a4["measured"].endswith(f"ratio {self.DEFER_RATIO[name]}")
        assert rows[-1]["group"] == "STOP (the timing drifted: a Failure Report)"

    def test_stage_bs_t70_windows_pass_a2_and_a3_and_t82_t94_fail_a2(self) -> None:
        rows = [r for r in ht.score_session(B2, (B2 / "plan_opt2_b2.txt").read_text())
                if r["label"] != js.REJOIN]
        lo, hi = ab.P50_US - ab.P50_TOL, ab.P50_US + ab.P50_TOL
        for r in rows:
            assert ab.window_a3(r), r["window"]
            assert (lo <= r["sa4_p50"] <= hi) == r["label"].endswith("70"), r["window"]
        # the Latin square's T70 windows share one join; A70 follows the rejoin
        t70 = [r | {"join": 0 if r["label"] == "T70" else 1, "label": js.PROBE} for r in rows
               if r["label"] in ("T70", "A70")]
        d = [ab.deferral(t70, j) for j in (0, 1)]
        assert [round(x, 4) for x in d] == [0.9958, 1.0]
        assert max(d) / min(d) <= ab.DEFER_RATIO_MAX


# ---------------------------------------------------------------------------------- Part B
class TestStep:
    def test_an_untimed_preflight_is_never_tuned(self) -> None:
        verdict, new, rows = ab.step(DIAG / "diagtp_2026-12-07_t3", ab.START_POWERS)
        assert verdict == "NO-GO" and new == ab.START_POWERS
        assert [r["what"] for r in rows if not r["held"]] == [
            "node 4's timing read back in every window (A1)"]

    def test_with_the_timing_held_t3_tunes_and_p1_adjusts_by_w1ms_rule(
            self, monkeypatch: pytest.MonkeyPatch) -> None:
        # The decision logic alone: the timing row is replaced by a held one.
        monkeypatch.setattr(ab, "timing_row", lambda *_: {"what": "timing", "held": True})
        assert ab.step(DIAG / "diagtp_2026-12-07_t3", ab.START_POWERS)[0] == "TUNED"
        p1 = {1: 600, 2: None, 3: 1100, 4: None}
        verdict, new, rows = ab.step(DIAG / "diagtp_2026-12-07_p1", p1)
        want, action = w1m.next_powers(w1aa.w1g.sender_means(DIAG / "diagtp_2026-12-07_p1",
                                                              "G31"), p1)
        assert verdict == "ADJUST" and new == want and rows[-1]["what"] == action

    def test_the_step_reads_the_spread_at_w1ms_target(self) -> None:
        _, _, rows = ab.step(DIAG / "diagtp_2026-12-07_p1", {1: 600, 2: None, 3: 1100, 4: None})
        spread = next(r for r in rows if r["check"] == 6)
        assert spread["what"] == "senders within 1.25x" and spread["measured"] == 1.425


class TestScore:
    def test_w1aas_run_is_void_here_and_otherwise_scored_as_w1aa(self) -> None:
        _, aa = w1aa.score(W1AA_RUN, ab.START_POWERS)
        _, got = ab.score(W1AA_RUN, ab.START_POWERS)
        timing = [r for r in got if r["what"].startswith("node 4's timing")]
        assert len(timing) == 1 and timing[0]["measured"].startswith("0/52 ")
        assert got[0]["group"] == "ABORT" and got[0]["measured"] == 1.763
        assert got[1]["group"] == "VOID"
        rest = [r for r in got if r not in timing]
        assert len(rest) == len(aa)
        for a, b in zip(aa, rest, strict=True):
            if a["what"].startswith(("TP-Link rate checks", "capture pair", "repeatability")):
                continue
            assert a == b
        cyc = next(r for r in got if r["what"].startswith("TP-Link rate checks"))
        assert (cyc["band_lo"], cyc["band_hi"]) == ab.CYCLE_US and cyc["held"] is False
        assert any(r["what"] == "repeatability (W1ab-6)" for r in got)
        cap = next(r for r in got if r["what"].startswith("capture pair"))
        assert cap["held"] == "reported" and cap["predicted"] == ""

    def test_the_cycle_band_is_b1b_plus_the_aifs_step(self) -> None:
        # B1b: 2099.9 µs at AIFS 43 µs; T70 runs AIFS 60 µs, so +17 µs, ± 20.
        mid = round(2099.9 + (ab.TARGET_US - ab.OFFSET_US) - ht.DRIVER_AIFS_US)
        assert ab.CYCLE_US == (mid - 20, mid + 20) == (2097, 2137)
        assert math.isclose(ht.DRIVER_AIFS_US, 43)

"""W1ad (predictions/W1ad.md, `analysis/dsss_w1ad.py`): W1ac's session again with its settings fixed
before any window. The plans, the step and score on committed data, W1ad-6 and the pooled ratio.

Known answers come from committed data:
* **W1ac's tuning step 4** (`w1ac_2026-12-09_t4`, at W1ad's start powers): TUNED at 1.22x;
* **W1ac's run 1:** re-scored through W1ad's code it gives W1ac's committed rows, renamed W1ad-,
  with the repeatability row against W1ac's 3.2806 (held) in place of W1ac's against W1j's;
* **W1ab's run 1:** node 4 left the cell, so STOPPED (exit 7).
"""
from __future__ import annotations

import csv
import statistics as st
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]
import dsss_w1ab as ab  # noqa: E402
import dsss_w1ac as ac  # noqa: E402
import dsss_w1ad as ad  # noqa: E402
import hw_timing as ht  # noqa: E402

PLANS = REPO / "experiments" / "channel24"
RAW = REPO / "results" / "raw"
RUNNER4 = REPO / "hw" / "channel" / "run_window_plan_tplink_pi.sh"
RUNNER_PI = REPO / "hw" / "channel" / "run_window_plan2.sh"
HW = REPO / "results" / "hw" / "channel24"
W1AC = HW / "w1ac_2026-12-09"
W1AC_P = {1: 800, 2: None, 3: None, 4: None}
W1AB_RUN1 = HW / "w1ab_2026-12-09" / "w1ab_2026-12-09_run1"
W1AB_P = {1: 700, 2: None, 3: 1400, 4: None}
START = "1796700000"
GENERATED = {"plan_w1ad_tune.txt": ad.tune_plan, "plan_w1ad.txt": ad.plan}


def _windows(lines: list[str]) -> list[str]:
    return [ln for ln in lines if ln.strip() and not ln.startswith("#")]


def _dry(runner: Path, *args: str) -> list[str]:
    return subprocess.run(["bash", str(runner), *args], check=True, capture_output=True,
                          text=True, env={"DRY": "1", "PATH": "/usr/bin:/bin"}).stdout.splitlines()


def _data(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(ln for ln in fh if not ln.startswith("#")))


def _filled(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Rows as their non-empty fields: a writer adds an empty column for a key any row carries."""
    return [{k: v for k, v in r.items() if v != ""} for r in rows]


# ----------------------------------------------------------------------------------- plans
class TestPlans:
    def test_the_start_is_w1acs_session_powers_fixed_here(self) -> None:
        assert ad.START_POWERS == W1AC_P

    @pytest.mark.parametrize("name", sorted(GENERATED))
    def test_tracked_plans_are_generated_at_the_start_powers(self, name: str) -> None:
        assert (PLANS / name).read_text() == ab.text_of(GENERATED[name]())

    def test_the_windows_and_the_timing_are_w1acs(self) -> None:
        p = {1: 500, 2: 1400, 3: 1000, 4: None}
        assert _windows(ad.tune_plan(p)) == _windows(ac.tune_plan(p))
        assert _windows(ad.plan(p)) == _windows(ac.plan(p))
        assert len(_windows(ad.plan(p))) == 52
        for gen in (ad.tune_plan, ad.plan):
            assert set(ht.timings(ab.text_of(gen(p))).values()) == {ab.TIMING}

    @pytest.mark.parametrize("name", sorted(GENERATED))
    def test_every_plan_watches_node_4_and_names_w1ad(self, name: str) -> None:
        lines = GENERATED[name]()
        assert lines[0] == "# nodes: 1,2,3" and lines.count("# watch: 4") == 1
        assert "predictions/W1ad.md" in lines[2]
        # only the header differs from W1ac's plan at the same powers
        w1ac = {"plan_w1ad_tune.txt": ac.tune_plan, "plan_w1ad.txt": ac.plan}[name](ad.START_POWERS)
        assert lines[:2] == w1ac[:2] and lines[3:] == w1ac[3:] and lines[2] != w1ac[2]

    def test_the_runners_print_the_watch_and_keep_w1acs_schedule(self, tmp_path: Path) -> None:
        for name, gen in GENERATED.items():
            mine, theirs = tmp_path / name, tmp_path / f"w1ac_{name}"
            mine.write_text(ab.text_of(gen()))
            theirs.write_text(ab.text_of({"plan_w1ad_tune.txt": ac.tune_plan,
                                          "plan_w1ad.txt": ac.plan}[name](ad.START_POWERS)))
            for runner, args in ((RUNNER_PI, ("1", START)), (RUNNER4, (START,))):
                a, b = _dry(runner, *args, str(mine)), _dry(runner, *args, str(theirs))
                assert a[0] == "watch 4" and a == b


# ------------------------------------------------------------------------- the constants
class TestRegisteredConstants:
    def test_k_and_the_exits_are_w1acs(self) -> None:
        assert ad.ATTEMPTS == ac.ATTEMPTS == 3
        assert ad.EXIT_STEP == ac.EXIT_STEP and ad.EXIT_SCORE == ac.EXIT_SCORE

    def test_w1ad_6_is_five_percent_of_w1acs_ratio(self) -> None:
        assert ad.W1AC_RATIO == 3.2806
        assert ad.repeat_band() == (3.117, 3.445)

    def test_w1acs_ratio_is_the_committed_one(self) -> None:
        ratio = next(r for r in _data(RAW / "w1ac_w1ac_2026-12-09_run1.csv")
                     if r["what"] == "ratio")
        assert float(ratio["measured"]) == ad.W1AC_RATIO


# --------------------------------------------------------------------------------- W1ad-6
class TestRepeatability:
    @pytest.mark.parametrize("got,held", [(3.2806, True), (3.117, True), (3.445, True),
                                          (3.1169, False), (3.4451, False)])
    def test_the_band(self, got: float, held: bool) -> None:
        row = ad.repeatability({"measured": got}, valid=True)
        assert row["what"] == "repeatability (W1ad-6)" and row["held"] is held
        assert (row["band_lo"], row["band_hi"], row["predicted"]) == (3.117, 3.445, 3.2806)

    def test_a_void_session_marks_it_void(self) -> None:
        assert ad.repeatability({"measured": 3.28}, valid=False)["held"] == "void (session): True"

    def test_no_ratio_is_not_determined(self) -> None:
        assert ad.repeatability({"measured": ""}, valid=True)["held"] == "not determined"


# ----------------------------------------------------------------------------- the pooled
class TestPooledRatio:
    def test_the_earlier_sessions_are_the_valid_ones(self) -> None:
        assert list(ad.EARLIER) == ["W1j", "W1k", "W1n-s2", "W1ac"]
        assert ad.earlier_ratios() == {"W1j": 3.2799, "W1k": 3.2716, "W1n-s2": 3.2973,
                                       "W1ac": 3.2806}

    def test_a_void_file_is_refused(self, tmp_path: Path) -> None:
        void = tmp_path / "void.csv"
        void.write_text((RAW / "w1i_w1n_2026-11-08_s1_run.csv").read_text())
        with pytest.raises(ValueError, match="not a valid session"):
            ad._ratio_of(void)

    def test_pooled_with_a_valid_w1ad(self) -> None:
        row = ad.pooled_row(3.30, valid=True)
        vals = [3.2799, 3.2716, 3.2973, 3.2806, 3.30]
        assert row["measured"] == round(st.mean(vals), 4)
        assert row["held"] == "reported" and row["windows"] == 5
        assert f"SD {st.stdev(vals):.4f}" in row["note"] and "3.2716-3.3000" in row["note"]

    def test_a_void_w1ad_is_not_pooled(self) -> None:
        row = ad.pooled_row(3.30, valid=False)
        assert row["windows"] == 4 and "W1ad void: not pooled" in row["note"]


# -------------------------------------------------------------------------- step and score
class TestStepAndScore:
    def test_w1acs_step_4_reads_tuned_at_the_start_powers(self) -> None:
        t4 = W1AC / "w1ac_2026-12-09_t4"
        verdict, new, rows = ad._step(t4, W1AC_P, ac.tune_plan(W1AC_P), ac.TUNE_PLAN.name)
        assert verdict == "TUNED" and new == W1AC_P
        assert rows[-1]["group"] == "none"
        assert ad.w1aa.spread_of(rows) == 1.22

    def test_w1acs_step_1_adjusts_as_it_did(self) -> None:
        t1, p = W1AC / "w1ac_2026-12-09_t1", {1: 700, 2: None, 3: 1400, 4: None}
        verdict, new, _ = ad._step(t1, p, ac.tune_plan(p), ac.TUNE_PLAN.name)
        assert verdict == "ADJUST" and new == W1AC_P

    def test_w1acs_run_1_rescored_gives_its_rows_with_w1ad_6(self, tmp_path: Path) -> None:
        _, rows = ad._score(W1AC / "w1ac_2026-12-09_run1", W1AC_P, ac.plan(W1AC_P),
                            ac.PLAN.name)
        out = tmp_path / "rows.csv"
        ad._write(out, rows, "test")
        got = _filled(_data(out))
        committed = _filled(_data(RAW / "w1ac_w1ac_2026-12-09_run1.csv"))
        i = next(k for k, r in enumerate(committed) if r["what"].startswith("repeatability"))
        assert [r["what"] for r in got].count("pooled ratio (reported)") == 1
        mine = [r for r in got if r["what"] != "pooled ratio (reported)"]
        assert len(mine) == len(committed)
        assert mine[:i] == committed[:i] and mine[i + 1:] == committed[i + 1:]
        w6 = mine[i]
        assert w6["what"] == "repeatability (W1ad-6)" and w6["held"] == "True"
        assert (w6["measured"], w6["band_lo"], w6["band_hi"]) == ("3.2806", "3.117", "3.445")
        assert ad.exit_of(rows) == 0

    def test_a_departure_in_a_long_run_is_stopped(self) -> None:
        _, rows = ad._score(W1AB_RUN1, W1AB_P, ab.plan(W1AB_P), ab.PLAN.name)
        assert rows[0]["group"] == "STOPPED" and rows[0]["held"] is False
        assert ad.exit_of(rows) == 7

    def test_the_wrong_plan_copy_is_refused(self, tmp_path: Path) -> None:
        # W1ac's plan under W1ad's name: the same windows, a different header
        (tmp_path / ad.PLAN.name).write_text(ab.text_of(ac.plan(W1AC_P)))
        with pytest.raises(ValueError, match="not the plan generated"):
            ad.score_rows(tmp_path, W1AC_P)
        (tmp_path / ad.TUNE_PLAN.name).write_text(ab.text_of(ac.tune_plan(W1AC_P)))
        with pytest.raises(ValueError, match="not the plan generated"):
            ad.step_verdict(tmp_path, W1AC_P)

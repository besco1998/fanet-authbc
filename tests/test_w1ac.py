"""W1ac (predictions/W1ac.md, `analysis/dsss_w1ac.py`): W1ab's session again at T70, with the
live stop. The plans, node 4's runner on them (the live stop and the `left-cell` rule), the
departure rule on committed data, the tuning step and the session score.

Known answers come from committed data:
* **the positive control:** W1ab's long run 1, where node 4 left the Pis' cell in window 27
  (27_B4_50fps, its BSSID empty from that window's record on), which opened 13.682 min after the
  join (`meta_node4_join.json` t_done 1796822920.078, start 1796822931, 30 s slots);
* **negative controls:** every other TP-Link session with node 4 records: W1ab's Part A and its six
  tuning steps, J1's and J2's three sessions each, and Stage B's two runs.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "analysis"), str(REPO / "src")]
import dsss_w1aa as w1aa  # noqa: E402
import dsss_w1ab as ab  # noqa: E402
import dsss_w1ac as ac  # noqa: E402
import hw_timing as ht  # noqa: E402

PLANS = REPO / "experiments" / "channel24"
RUNNER4 = REPO / "hw" / "channel" / "run_window_plan_tplink_pi.sh"
RUNNER_PI = REPO / "hw" / "channel" / "run_window_plan2.sh"
HW = REPO / "results" / "hw" / "channel24"
W1AB = HW / "w1ab_2026-12-09"
RUN1 = W1AB / "w1ab_2026-12-09_run1"
START = "1796700000"
GENERATED = {"plan_w1ac_tune.txt": ac.tune_plan, "plan_w1ac.txt": ac.plan}
QUIET = ([W1AB / "w1ab_2026-12-09_a"] + [W1AB / f"w1ab_2026-12-09_t{i}" for i in range(1, 7)]
         + [HW / "j1_2026-12-08" / f"j1_2026-12-08_s{i}" for i in (1, 2, 3)]
         + [HW / "j2_2026-12-08" / f"j2_2026-12-08_s{i}" for i in (1, 2, 3)]
         + [HW / "opt2_bench_2026-12-09" / f"opt2_2026-12-09_{b}" for b in ("b01", "b2")])


def _windows(lines: list[str]) -> list[str]:
    return [ln for ln in lines if ln.strip() and not ln.startswith("#")]


def _dry(runner: Path, *args: str) -> list[str]:
    return subprocess.run(["bash", str(runner), *args], check=True, capture_output=True,
                          text=True, env={"DRY": "1", "PATH": "/usr/bin:/bin"}).stdout.splitlines()


def _left_cell(bssid: str) -> tuple[int, str]:
    run = subprocess.run(["bash", str(RUNNER4), "left-cell", bssid], capture_output=True,
                         text=True, check=False, env={"PATH": "/usr/bin:/bin"})
    return run.returncode, run.stdout.strip()


# ----------------------------------------------------------------------------------- plans
class TestPlans:
    def test_the_start_is_w1abs_tuned_powers(self) -> None:
        assert ac.START_POWERS == {1: 700, 2: None, 3: 1400, 4: None}

    @pytest.mark.parametrize("name", sorted(GENERATED))
    def test_tracked_plans_are_generated_at_the_start_powers(self, name: str) -> None:
        assert (PLANS / name).read_text() == ab.text_of(GENERATED[name]())

    def test_the_windows_and_the_timing_are_w1abs(self) -> None:
        p = {1: 500, 2: 1400, 3: 1000, 4: None}
        assert _windows(ac.tune_plan(p)) == _windows(ab.tune_plan(p))
        assert _windows(ac.plan(p)) == _windows(ab.plan(p))
        assert len(_windows(ac.plan(p))) == 52
        for gen in (ac.tune_plan, ac.plan):
            text = ab.text_of(gen(p))
            assert set(ht.timings(text).values()) == {ab.TIMING}

    @pytest.mark.parametrize("name", sorted(GENERATED))
    def test_every_plan_watches_node_4(self, name: str) -> None:
        lines = GENERATED[name]()
        assert lines.count("# watch: 4") == 1 and lines[0] == "# nodes: 1,2,3"


# ---------------------------------------------------------------------------------- runner
class TestTheLiveStopOnNode4:
    @pytest.mark.parametrize("bssid,why", [("", "no BSSID"),
                                           ("02:11:87:aa:bb:cc", "the driver's own cell"),
                                           ("02:11:87:AA:BB:CC", "the driver's own cell")])
    def test_out_of_the_pis_cell_stops(self, bssid: str, why: str) -> None:
        rc, out = _left_cell(bssid)
        assert rc == 1 and why in out

    @pytest.mark.parametrize("bssid", ["9e:48:f2:40:6d:fb", "1a:a5:c5:2c:d6:9c"])
    def test_in_the_pis_cell_carries_on(self, bssid: str) -> None:
        assert _left_cell(bssid) == (0, "")

    def test_the_check_follows_every_window_record_and_ends_in_the_revert(self) -> None:
        text = RUNNER4.read_text()
        loop = text[text.index("nj=0\nfor k in"):text.index('log "at end:')]
        # both branches record the BSSID once, write it, and check that same value
        assert loop.count('bs=$(bssid "$T")') == 2
        assert loop.count('"$bs" "$(ratectl "$T")"') == 2
        assert loop.count('live_stop "$tag" "$bs" || break') == 2
        for done in ('log "window $tag done ($act)"', 'log "window $tag done (senders $senders)"'):
            assert loop.index(done) < loop.index('live_stop "$tag" "$bs" || break',
                                                 loop.index(done))
        assert text.index('log "at end:') < text.rindex("\nrevert")

    def test_only_a_plan_that_watches_node_4_switches_it_on(self) -> None:
        text = RUNNER4.read_text()
        fn = text[text.index("live_stop() {"):text.index("\n}\n", text.index("live_stop() {"))]
        assert '[ "$WATCH" = "$NODE" ] || return 0' in fn
        assert 'log "LIVE STOP after window $1: $why; node 4 runs no more windows"' in fn

    def test_w1ac_plans_print_the_watch_and_keep_the_pis_schedule(self, tmp_path: Path) -> None:
        for name, gen in GENERATED.items():
            plan = tmp_path / name
            plan.write_text(ab.text_of(gen()))
            pis, n4 = _dry(RUNNER_PI, "1", START, str(plan)), _dry(RUNNER4, START, str(plan))
            assert pis[0] == n4[0] == "watch 4"
            wp = [" ".join(ln.split()[:13]) for ln in pis if ln.startswith("window")]
            w4 = [" ".join(ln.split()[:13]) for ln in n4 if ln.startswith("window")]
            assert w4 == wp and len(w4) == len(_windows(gen()))

    @pytest.mark.parametrize("name", ["plan_w1ab.txt", "plan_w1ab_a.txt", "plan_j1.txt",
                                      "plan_j2.txt", "plan_w1aa.txt"])
    def test_earlier_plans_print_no_watch(self, name: str) -> None:
        for out in (_dry(RUNNER4, START, str(PLANS / name)),
                    _dry(RUNNER_PI, "1", START, str(PLANS / name))):
            assert not any(ln.startswith("watch") for ln in out)


# ------------------------------------------------------------------------------- departure
class TestDeparture:
    def test_w1ab_run_1_left_in_window_27(self) -> None:
        dep = ac.departure(RUN1)
        assert dep is not None
        assert dep["window"] == "27_B4_50fps" and dep["source"] == "record"
        assert dep["minutes"] == pytest.approx(13.682, abs=5e-4)

    @pytest.mark.parametrize("session", QUIET, ids=lambda p: p.name)
    def test_no_other_tplink_session_left(self, session: Path) -> None:
        assert session.is_dir()
        assert ac.departure(session) is None

    def test_the_pis_rule_replayed_on_run_1_stops_each_pi_before_window_29(self) -> None:
        # the runner's count: this Pi's received_unique from 10.0.0.4 in a window node 4 sent in
        for n in (1, 2, 3):
            silent = []
            for p in sorted((RUN1 / "node4").glob("ctr_node4_*.json")):
                r = json.loads(p.read_text())
                if "4" not in r["senders"].split(","):
                    continue
                rx = json.loads((RUN1 / f"node{n}" / f"rx_node{n}_{r['tag']}.json").read_text())
                if rx["by_source"].get("10.0.0.4", {}).get("received_unique", 0) == 0:
                    silent.append(int(r["tag"][:2]))
            assert min(silent) == 28, n      # checked before window 29: the stop

    def test_a_live_stop_line_alone_is_a_departure(self, tmp_path: Path) -> None:
        s = _copy_node4(tmp_path, upto=20)
        with open(s / "node4" / "session.log", "a") as f:
            f.write("[2026-12-09T15:39:00+02:00] LIVE STOP after window 20_A30_120.833fps:"
                    " no BSSID; node 4 runs no more windows\n")
        dep = ac.departure(s)
        assert dep is not None and dep["window"] == "20_A30_120.833fps" and dep["source"] == "log"

    def test_the_reading_row(self) -> None:
        dep = ac.departure(RUN1)
        row = ac.departure_row(dep)
        assert row["group"] == "27_B4_50fps" and row["measured"] == 13.68
        assert row["held"] == "reported"
        none = ac.departure_row(None)
        assert none["group"] == "none" and none["held"] == "reported"


def _copy_node4(tmp_path: Path, upto: int) -> Path:
    """W1ab run 1's node 4 folder, cut to its windows before `upto` (all in the cell)."""
    s = tmp_path / "w1ac_synthetic"
    (s / "node4").mkdir(parents=True)
    src = RUN1 / "node4"
    for f in ("meta_node4_join.json", "session.log"):
        shutil.copy(src / f, s / "node4" / f)
    log = (s / "node4" / "session.log").read_text().splitlines()
    keep = [ln for ln in log if "window " not in ln or int(ln.split("window ")[1][:2]) < upto]
    (s / "node4" / "session.log").write_text("\n".join(keep) + "\n")
    for p in src.glob("ctr_node4_*.json"):
        if int(p.name.split("_")[2]) < upto:
            shutil.copy(p, s / "node4" / p.name)
    return s


# -------------------------------------------------------------------------- step and score
class TestStepAndScore:
    def test_a_departure_in_a_tuning_step_is_a_retry(self, tmp_path: Path) -> None:
        s = RUN1
        verdict, new, rows = ac.step_verdict(s, ac.START_POWERS)
        assert verdict == "RETRY" and new == ac.START_POWERS
        assert rows[-1]["group"] == "27_B4_50fps"
        assert ac.EXIT_STEP["RETRY"] == ab.EXIT_STEP["RETRY"] == 4

    def test_a_departure_in_a_long_run_is_stopped(self) -> None:
        _, rows = ac.score_rows(RUN1, ac.START_POWERS)
        assert rows[0]["what"].startswith("verdict") and rows[0]["group"] == "STOPPED"
        assert rows[0]["held"] is False
        assert any(r["group"] == "27_B4_50fps" for r in rows)
        assert ac.exit_of(rows) == 7

    def test_without_a_departure_the_gate_decides(self) -> None:
        go = [{"what": "gate (decides whether this run is the session)", "group": "GO",
               "held": True}]
        abort = [go[0] | {"group": "ABORT", "held": False}]
        assert ac.exit_of(go) == 0 and ac.exit_of(abort) == 6

    def test_w1abs_tuned_step_reads_tuned_with_no_departure(self) -> None:
        # W1ab's step 6 ran W1ab's plan; its windows and timing are W1ac's, so the step logic must
        # give W1ab's verdict on it, plus reading (d) "none"
        t6 = W1AB / "w1ab_2026-12-09_t6"
        verdict, new, rows = ac.step_verdict(t6, ac.START_POWERS)
        assert verdict == "TUNED" and new == ac.START_POWERS
        assert rows[-1]["group"] == "none"
        assert w1aa.spread_of(rows) == 1.217

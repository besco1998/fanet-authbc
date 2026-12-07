"""W1t (predictions/W1t.md): W1j's windows on four Pis — plans, tuning rule, validity and score.

The sessions here are synthetic, written in the kit's own file formats (`run_window_plan2.sh`), so
each validity condition can be broken alone and the scorer must notice it.
"""
from __future__ import annotations

import csv
import hashlib
import json
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "analysis"))

import dsss_w1m as w1m  # noqa: E402
import dsss_w1t as w1t  # noqa: E402

GOOD_DELIVERY = {"G31": 0.945, "A29": 0.965, "A30": 0.955, "A31": 0.945, "A32": 0.935,
                 "P9": 0.962, "P9.25": 0.954, "P9.5": 0.946, "P9.75": 0.938}
B = 0.002
CYCLES = {1: 2050e-6, 2: 2090e-6, 3: 2350e-6, 4: 2100e-6}
SECONDS = 25
Fault = Callable[[str, int, int, dict], None] | None


def _windows(lines: list[str]) -> list[tuple[str, float, list[int]]]:
    out = []
    for ln in lines:
        if ln.startswith("#"):
            continue
        label, fps, _size, senders, *_ = ln.split()
        out.append((label, float(fps), [int(s) for s in senders.split(",")]))
    return out


def _tag(i: int, label: str, fps: float) -> str:
    return f"{i:02d}_{label}_{fps:g}fps"


def _log(node: int, powers: dict[int, int | None]) -> list[str]:
    want = powers[node]
    dbm = 31.0 if want is None else want / 100
    return ([f"[t] peer 10.0.0.{k} reachable, mac 02:00:00:00:00:0{k}" for k in w1t.PIS
             if k != node]
            + ["[t] frameburst before the windows: 0 (asked: 0)",
               f"[t] txpower asked {'auto' if want is None else want}:  txpower {dbm:.2f} dBm",
               "[t] frameburst after the windows: 0",
               "[t] reverted OK, both deadmen disarmed"])


def build(root: Path, lines: list[str], *, powers: dict[int, int | None] | None = None,
          delivery: dict[str, float] | None = None, cycles: dict[int, float] | None = None,
          per_sender: dict[str, dict[int, float]] | None = None, fault: Fault = None) -> Path:
    """A four-Pi session: every board's tx/rx/ctr per window and its session.log.

    `per_sender` overrides one label's delivery for chosen senders; `fault(label, i, node, files)`
    may edit any file's dict before it is written ({"tx": .., "rx": .., "ctr": ..}).
    """
    powers = dict(w1t.START_POWERS) if powers is None else powers
    delivery = GOOD_DELIVERY if delivery is None else delivery
    cycles = CYCLES if cycles is None else cycles
    for n in w1t.PIS:
        (root / f"node{n}").mkdir(parents=True)
        (root / f"node{n}" / "session.log").write_text("\n".join(_log(n, powers)) + "\n")
    for i, (label, fps, senders) in enumerate(_windows(lines)):
        tag = _tag(i, label, fps)
        sent = {s: int(fps * SECONDS) for s in senders}
        files: dict[int, dict[str, dict]] = {n: {} for n in w1t.PIS}
        for s in senders:
            rate = 1 / cycles[s] if label.startswith("R") else fps
            files[s]["tx"] = {"sent": sent[s], "achieved_fps": rate, "late": 0}
        for r in w1t.PIS:
            by = {}
            for s in senders:
                if s == r:
                    continue
                if len(senders) == 1:
                    frac = 1 - B
                else:
                    frac = (per_sender or {}).get(label, {}).get(s, delivery[label])
                got = round(frac * sent[s])
                span = cycles[s] * (sent[s] - 1) if label.startswith("R") else SECONDS
                by[f"10.0.0.{s}"] = {"received_unique": got, "min_seq": 0,
                                     "max_seq": sent[s] - 1, "span_s": span}
            files[r]["rx"] = {"received_unique": sum(v["received_unique"] for v in by.values()),
                              "by_source": by}
            files[r]["ctr"] = {"tag": tag, "node": r, "senders": ",".join(map(str, senders)),
                               "tx_dropped": 0, "throttled_before": "0x0",
                               "throttled_after": "0x0"}
        for n in w1t.PIS:
            if fault is not None:
                fault(label, i, n, files[n])
            for kind, body in files[n].items():
                (root / f"node{n}" / f"{kind}_node{n}_{tag}.json").write_text(json.dumps(body))
    return root


def _rows(rows: list[dict], what: str) -> list[dict]:
    return [r for r in rows if r["what"].startswith(what)]


# ----------------------------------------------------------------------------------- the plans
class TestThePlans:
    def test_the_long_run_is_w1hs_52_windows_with_the_powers_on_the_first(self) -> None:
        lines = w1t.plan()
        body = [ln for ln in lines if not ln.startswith("#")]
        source = [ln for ln in w1t.SOURCE_PLAN.read_text().splitlines()
                  if ln.strip() and not ln.startswith("#")]
        assert lines[0] == "# nodes: 1,2,3,4"
        assert len(body) == 52 and body[1:] == source[1:]
        assert body[0] == source[0] + " 25 1:600,2:auto,3:1100,4:auto"

    def test_the_tracked_plans_are_what_the_code_writes(self) -> None:
        assert w1t.PLAN.read_text() == "\n".join(w1t.plan()) + "\n"
        assert w1t.TUNE_PLAN.read_text() == "\n".join(w1t.tune_plan()) + "\n"

    @pytest.mark.parametrize("registration", ["W1u.md", "W1v.md", "W1w.md", "W1x.md", "W1y.md",
                                              "W1z.md"])
    def test_a_rerun_runs_on_the_plans_whose_shas_it_registered(self, registration: str) -> None:
        # W1u, W1v, W1w, W1x, W1y and W1z reuse these two plans; a later edit must not change them
        # under any of those registrations.
        registered = (REPO / "predictions" / registration).read_text()
        for plan in (w1t.PLAN, w1t.TUNE_PLAN):
            assert f"`{hashlib.sha256(plan.read_bytes()).hexdigest()}`" in registered

    def test_the_tuning_plan_is_the_four_rate_checks_then_four_g31_windows(self) -> None:
        labels = [w[0] for w in _windows(w1t.tune_plan({1: 500, 2: 1400, 3: None, 4: 900}))]
        assert labels == ["R1", "R2", "R3", "R4"] + ["G31"] * 4
        assert w1t.tune_plan({1: 500, 2: 1400, 3: None, 4: 900})[2].endswith(
            " 25 1:500,2:1400,3:auto,4:900")

    @pytest.mark.parametrize(("lines", "n"), [(w1t.plan(), 52), (w1t.tune_plan(), 8)])
    def test_the_window_runner_parses_each_plan_for_every_node(self, tmp_path: Path,
                                                                lines: list[str], n: int) -> None:
        plan = tmp_path / "plan.txt"
        plan.write_text("\n".join(lines) + "\n")
        for node, power in ((1, "600"), (2, "auto"), (3, "1100"), (4, "auto")):
            run = subprocess.run(["bash", str(REPO / "hw" / "channel" / "run_window_plan2.sh"),
                                  str(node), "0", str(plan)],
                                 env={"DRY": "1", "PATH": "/usr/bin:/bin"},
                                 capture_output=True, text=True, check=True)
            windows = [ln for ln in run.stdout.splitlines() if ln.startswith("window ")]
            assert len(windows) == n
            assert windows[0].endswith(f"power {power}")
            assert all(w.endswith("power -") for w in windows[1:])

    def test_the_scored_predictions_are_w1fs_registered_values(self) -> None:
        def rows(name: str) -> dict[str, dict]:
            with (REPO / "results" / "raw" / name).open() as fh:
                return {f"{r['what']}:{r['design']}": r
                        for r in csv.DictReader(ln for ln in fh if not ln.startswith("#"))
                        if r["what"] in ("crossing", "ratio")}
        w1f, scored = rows("w1f_predictions.csv"), w1t.w1g.registered()
        for key in ("crossing:AUTHBC", "crossing:per-record", "ratio:AUTHBC/per-record"):
            for col in ("n_eq", "band_lo", "band_hi"):
                assert scored[key][col] == w1f[key][col]
        assert float(scored["ratio:AUTHBC/per-record"]["n_eq"]) == pytest.approx(3.3041)


# ------------------------------------------------------------------------------ the tuning rule
class TestTheTuningRule:
    def test_within_the_target_is_balanced(self) -> None:
        _new, action = w1t.next_powers({1: 0.05, 2: 0.055, 3: 0.06, 4: 0.052},
                                       w1t.START_POWERS)
        assert action == "BALANCED"

    def test_a_strong_b_plus_goes_down_like_any_pi(self) -> None:
        # weakest pi-B is at auto, so only the strong B+ moves: down 1 dB from auto
        new, action = w1t.next_powers({1: 0.055, 2: 0.06, 3: 0.058, 4: 0.03}, w1t.START_POWERS)
        assert action.startswith("ADJUST")
        assert new == {1: 600, 2: None, 3: 1100, 4: 1400}

    def test_the_strong_go_down_and_the_weakest_held_pi_goes_up_one_db(self) -> None:
        # L_max 0.09: below 0.072 are pi-A and pi-B (strong); the B+ at 0.075 is not
        new, _ = w1t.next_powers({1: 0.07, 2: 0.065, 3: 0.09, 4: 0.075}, w1t.START_POWERS)
        assert new == {1: 500, 2: 1400, 3: 1200, 4: None}

    def test_no_knob_left_is_stop(self) -> None:
        floor = w1t.GRID[-1]
        new, action = w1t.next_powers({1: 0.02, 2: 0.06, 3: 0.06, 4: 0.06},
                                      {1: floor, 2: None, 3: None, 4: None})
        assert action.startswith("STOP") and new[1] == floor

    @pytest.mark.parametrize("losses", [
        {1: 0.03, 2: 0.06, 3: 0.08, 4: 0.075},
        {1: 0.08, 2: 0.03, 3: 0.04, 4: 0.075},
        {1: 0.05, 2: 0.08, 3: 0.03, 4: 0.07},
        {1: 0.04, 2: 0.04, 3: 0.09, 4: 0.08},
    ])
    def test_it_moves_nodes_1_to_3_as_w1ms_rule_when_node_4_is_neither_strong_nor_weakest(
            self, losses: dict[int, float]) -> None:
        powers3: dict[int, int | None] = {1: 600, 2: None, 3: 1100}
        theirs, a = w1m.next_powers(losses, powers3)
        mine, b = w1t.next_powers(losses, powers3 | {4: None})
        assert {n: mine[n] for n in (1, 2, 3)} == theirs and mine[4] is None
        assert a.split(":")[0] == b.split(":")[0]


# --------------------------------------------------------------------------- the tuning step
class TestTheTuningStep:
    def test_a_clean_balanced_preflight_is_tuned(self, tmp_path: Path) -> None:
        verdict, new, rows = w1t.step(build(tmp_path / "s", w1t.tune_plan()), w1t.START_POWERS)
        assert verdict == "TUNED", [r for r in rows if not r["held"]]
        assert new == w1t.START_POWERS

    def test_a_pi_at_6_mbps_after_a_boot_is_retry(self, tmp_path: Path) -> None:
        folder = build(tmp_path / "s", w1t.tune_plan(), cycles=CYCLES | {4: 1 / 600})
        verdict, _new, rows = w1t.step(folder, w1t.START_POWERS)
        assert verdict == "RETRY"
        assert any("sender-limited" in r.get("note", "") for r in rows)

    def test_a_balance_failure_alone_adjusts_the_powers(self, tmp_path: Path) -> None:
        folder = build(tmp_path / "s", w1t.tune_plan(),
                       per_sender={"G31": {1: 0.98, 3: 0.91}})
        verdict, new, _rows = w1t.step(folder, w1t.START_POWERS)
        assert verdict == "ADJUST"
        # losses 0.02 / 0.055 / 0.09 / 0.055: all but the Pi 3 are below 0.072, so they go down
        assert new == {1: 500, 2: 1400, 3: 1200, 4: 1400}

    def test_frame_burst_on_is_no_go(self, tmp_path: Path) -> None:
        folder = build(tmp_path / "s", w1t.tune_plan())
        log = folder / "node2" / "session.log"
        log.write_text(log.read_text().replace("after the windows: 0", "after the windows: 1"))
        assert w1t.step(folder, w1t.START_POWERS)[0] == "NO-GO"

    def test_an_unreached_peer_is_no_go(self, tmp_path: Path) -> None:
        folder = build(tmp_path / "s", w1t.tune_plan())
        log = folder / "node4" / "session.log"
        log.write_text(log.read_text().replace("peer 10.0.0.3 reachable",
                                               "peer 10.0.0.3 UNREACHABLE"))
        assert w1t.step(folder, w1t.START_POWERS)[0] == "NO-GO"


# ------------------------------------------------------------------------------------ the score
def _expected_crossing(points: dict[float, float]) -> float:
    xs = sorted(points)
    for lo, hi in zip(xs, xs[1:], strict=False):
        a, b = points[lo] - 0.95, points[hi] - 0.95
        if a >= 0 > b:
            return lo + (hi - lo) * a / (a - b)
    raise AssertionError("no crossing")


class TestTheScore:
    def test_a_clean_session_is_valid_and_its_crossings_are_the_interpolated_ones(
            self, tmp_path: Path) -> None:
        windows, rows = w1t.score(build(tmp_path / "s", w1t.plan()), w1t.START_POWERS)
        head = _rows(rows, "session")[0]
        assert head["held"] is True, [r for r in rows if r["held"] is False]
        assert _rows(rows, "gate")[0]["group"] == "GO"
        # from the whole frames the session holds: each receiver got round(f * sent)
        fps = {w[0]: w[1] for w in _windows(w1t.plan())}
        def kept(f: float, rate: float) -> float:
            return round(f * int(rate * SECONDS)) / int(rate * SECONDS)
        b = 1 - kept(1 - B, fps["B1"])
        v = {lab: kept(GOOD_DELIVERY[lab], fps[lab]) / (1 - b) for lab in GOOD_DELIVERY}
        xa = _expected_crossing({29: v["A29"], 30: v["A30"], 31: v["A31"], 32: v["A32"]})
        xp = _expected_crossing({9: v["P9"], 9.25: v["P9.25"], 9.5: v["P9.5"], 9.75: v["P9.75"]})
        got = {r["group"]: r for r in rows if r["what"] in ("crossing", "ratio")}
        assert got["AUTHBC"]["measured"] == pytest.approx(xa, abs=1e-3)
        assert got["per-record"]["measured"] == pytest.approx(xp, abs=1e-3)
        assert got["AUTHBC/per-record"]["measured"] == pytest.approx(xa / xp, abs=1e-3)
        assert got["AUTHBC/per-record"]["held"] is True
        rep = _rows(rows, "repeatability")[0]
        assert (rep["band_lo"], rep["band_hi"]) == (3.116, 3.444) and rep["held"] is True
        assert _rows(rows, "background")[0]["measured"] == pytest.approx(b, abs=1e-6)
        assert not any(k in w for w in windows for k in w1t.TPLINK_FIELDS)

    def test_the_b_plus_cycle_is_reported_against_both_groups(self, tmp_path: Path) -> None:
        rows = w1t.score(build(tmp_path / "a", w1t.plan()), w1t.START_POWERS)[1]
        chip = _rows(rows, "B+ rate-check cycle")[0]
        assert chip["group"] == "nearer the Pi 4s (chip)"
        assert chip["measured"] == pytest.approx(2100, abs=0.5)
        rows = w1t.score(build(tmp_path / "b", w1t.plan(), cycles=CYCLES | {4: 2340e-6}),
                         w1t.START_POWERS)[1]
        assert _rows(rows, "B+ rate-check cycle")[0]["group"] == "nearer the Pi 3 (host)"

    @pytest.mark.parametrize("fault", ["throttle", "peer", "frameburst", "power", "balance",
                                       "background", "bracket"])
    def test_each_validity_condition_voids_the_session_alone(self, tmp_path: Path,
                                                             fault: str) -> None:
        kw: dict = {}
        if fault == "throttle":
            def f(label: str, i: int, n: int, files: dict) -> None:
                if label == "A30" and n == 2 and "ctr" in files:
                    files["ctr"]["throttled_after"] = "0x50000"
            kw["fault"] = f
        elif fault == "balance":
            kw["per_sender"] = {"A31": {3: 0.88}}
        elif fault == "background":
            kw["delivery"] = GOOD_DELIVERY
            kw["fault"] = _background_fault
        elif fault == "bracket":
            kw["cycles"] = CYCLES | {3: 2700e-6}
        folder = build(tmp_path / "s", w1t.plan(), **kw)
        log = folder / "node1" / "session.log"
        if fault == "peer":
            log.write_text(log.read_text().replace("peer 10.0.0.4 reachable",
                                                   "peer 10.0.0.4 UNREACHABLE"))
        elif fault == "frameburst":
            log.write_text(log.read_text().replace("before the windows: 0",
                                                   "before the windows: 1"))
        elif fault == "power":
            log.write_text(log.read_text().replace("txpower 6.00 dBm", "txpower 31.00 dBm"))
        rows = w1t.score(folder, w1t.START_POWERS)[1]
        assert _rows(rows, "session")[0]["held"] is False
        failing = {r["what"] for r in rows if r["held"] is False and r["what"] != "session"}
        assert failing == EXPECTED_FAILING[fault]
        assert all(str(r["held"]).startswith("void") for r in rows
                   if r["what"] in ("crossing", "ratio", "repeatability (W1t-6)"))

    def test_an_unbalanced_gate_is_abort(self, tmp_path: Path) -> None:
        folder = build(tmp_path / "s", w1t.plan(), per_sender={"G31": {2: 0.85}})
        assert _rows(w1t.score(folder, w1t.START_POWERS)[1], "gate")[0]["group"] == "ABORT"


EXPECTED_FAILING = {
    "throttle": {"no throttle bit on any board (V1)"},
    "peer": {"every peer reached at join (V3)"},
    "frameburst": {"frame burst 0 before and after (V4)"},
    "power": {"power 6 dBm, then the restore (V6)"},
    "balance": {"senders within 1.5x (V5)"},
    "background": {"background (V2)"},
    "bracket": {"rate check before", "rate check after"},
}


def _background_fault(label: str, i: int, n: int, files: dict) -> None:
    """Every control window loses 2 % at every receiver: b above the 1 % stop."""
    if label.startswith("B") and "rx" in files:
        for v in files["rx"]["by_source"].values():
            v["received_unique"] = round(v["received_unique"] * 0.98 / (1 - B))

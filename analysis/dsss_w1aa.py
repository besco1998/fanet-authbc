#!/usr/bin/env python3
"""W1aa: W1j's session on four radios, node 4 the TP-Link on the Pi 3 B+, at the tuned powers.

predictions/W1aa.md. On 2026-12-07 the TP-Link (RTL8188EUS) moved to the Pi 3 B+ as node 4's
radio. Three unregistered tuning steps brought the four senders within 1.178x at G31, with pi-A at
6 dBm, pi-B at auto and the Pi 3 at 9 dBm (`diagtp_2026-12-07_t3`). W1aa fixes those powers and
runs a confirming preflight. On GO it runs W1h's 52 windows once. W1f's predictions are scored
unchanged.

    python analysis/dsss_w1aa.py --plan [--powers P] [--out FILE]        -> the long run's plan
    python analysis/dsss_w1aa.py --tune-plan [--powers P] [--out FILE]   -> the preflight's plan
    python analysis/dsss_w1aa.py --preflight DIR [--powers P]
        -> exit 0 GO, 4 RETRY, 6 ABORT (spread over 1.5x), 3 NO-GO; prints SPREAD= either way
    python analysis/dsss_w1aa.py --score SESSION_DIR [--powers P]
        -> results/hw/channel24/<session>_windows.csv and results/raw/w1aa_<session>.csv

Reused unchanged:
* W1h's 52 windows (`plan_w1h.txt`, through `dsss_w1t.plan`);
* W1f's reducer, node 4's TP-Link rules and its join checks, as W1n scored them (`dsss_w1f`);
* W1t's checks: throttle, peers reached, the power read back, links alone, the balance and gate,
  repeatability (`dsss_w1t`);
* the preflight's rate rows, the TP-Link's included (`hw_preflight`);
* W1g's crossings and predictions (`dsss_w1g`).

New here:
* node 4's runner is `run_window_plan_tplink_pi.sh`, so the Pis' plan names nodes 1-3 (they
  ping only each other, as in plan_w1h.txt);
* the preflight's verdict gains ABORT, Mohamed's rule of 2026-12-07: GO at or under the long run's
  1.5x gate, and the spread reported either way;
* the TP-Link / Pi 3 pair at pi-B is reported against F146's >= 4 dB capture rule.
"""
from __future__ import annotations

import argparse
import csv
import io
import statistics as st
import sys
from collections.abc import Mapping
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import dsss_w1t as w1t  # noqa: E402
import hw_preflight as pf  # noqa: E402
import hw_session as hs  # noqa: E402

from authbc.bench import provenance  # noqa: E402

w1g, w1f, w1d = w1t.w1g, w1t.w1f, w1t.w1d
BOARDS = {**w1t.BOARDS, 4: "TP-Link on the Pi 3 B+ (RTL8188EUS)"}
NODES = tuple(BOARDS)
PIS = (1, 2, 3)
TPLINK = 4
# W1t names node 4 by the B+'s own chip, W1f by Blue 2; here node 4's radio is the TP-Link
_RENAME = {w1t.BOARDS[TPLINK]: BOARDS[TPLINK], w1f.BOARDS[TPLINK]: BOARDS[TPLINK],
           "Pi 3 B+=": "TP-Link="}
PLAN = w1d.PLANS / "plan_w1aa.txt"
PREFLIGHT_PLAN = w1d.PLANS / "plan_w1aa_preflight.txt"
REGISTERED_POWERS: dict[int, int | None] = {1: 600, 2: None, 3: 900, 4: None}   # step t3's
PLAN_HEADER = ["# nodes: 1,2,3",
               "# W1aa (predictions/W1aa.md): W1h's 52 windows verbatim, node 4 the TP-Link on the"
               " Pi 3 B+ (run_window_plan_tplink_pi.sh); the powers set before the first window"
               " hold until the revert"]
TUNE_HEADER = ["# nodes: 1,2,3",
               "# TP-Link on the Pi 3 B+ as node 4 (run_window_plan_tplink_pi.sh):"
               " plan_w1t_tune.txt's windows; the Pis ping only 1-3, as plan_w1h.txt"]
GATE_LABEL, GATE_WINDOWS = w1t.GATE_LABEL, w1t.GATE_WINDOWS     # G31, four windows
SPREAD_LABEL = w1t.SPREAD_LABEL       # A31, V5
SPREAD_MAX = w1t.SPREAD_MAX           # 1.5x: V5, the gate, and now the preflight's GO
CAPTURE_RX = 2                        # pi-B: the one receiver where the rule missed, 4 rounds of 4
CAPTURE_DB = 4                        # F146's rule, as W1x registered it
TPLINK_CYCLE_US = (1960, 1980)        # reading (c): the TP-Link's rate checks on the B+
EXIT = {"GO": 0, "NO-GO": 3, "RETRY": 4, "ABORT": 6}
Powers = Mapping[int, int | None]


def check_powers(powers: Powers) -> None:
    """Every node named; node 4 at auto, because its runner never sets a power."""
    if set(powers) != set(NODES):
        raise ValueError(f"the powers must name nodes {NODES}")
    if powers[TPLINK] is not None:
        raise ValueError("node 4 is the TP-Link: its runner sets no power, so it must be auto")


def _named(row: dict) -> dict:
    out = {}
    for k, v in row.items():
        if isinstance(v, str):
            for old, new in _RENAME.items():
                v = v.replace(old, new)
        out[k] = v
    return out


# ------------------------------------------------------------------------------------- plans
def plan(powers: Powers = REGISTERED_POWERS) -> list[str]:
    """W1h's 52 windows, the powers on the first, under the Pis' `# nodes: 1,2,3`."""
    return PLAN_HEADER + w1t.plan(powers)[2:]


def tune_plan(powers: Powers = REGISTERED_POWERS) -> list[str]:
    """The four rate checks, then four G31 windows: the tuning steps' plan."""
    return TUNE_HEADER + w1t.tune_plan(powers)[2:]


def _n_windows(lines: list[str]) -> int:
    return sum(1 for ln in lines if ln.strip() and not ln.startswith("#"))


# -------------------------------------------------------------------------------- the checks
def window_rows(session: Path) -> list[dict]:
    """W1f's reducer and node 4's TP-Link rules, as W1n read them."""
    return w1f.apply_node4_rules(w1f.window_rows(session))


def setup_checks(session: Path, powers: Powers) -> list[dict]:
    """V1 on all four boards; node 4's join (W1f); V3, V4 and V6 on the three Pis."""
    logs = {n: w1t._log(session, n) for n in PIS}
    thr = w1t.throttle_values(session)
    rows = [w1t._row("no throttle bit on any board (V1)", "every window, all four",
                     " ".join(sorted(thr)), thr == {"0x0"})]
    rows += w1f.join_checks(w1f.load_meta(session))
    for n in PIS:
        got = w1t.peers_reached(logs[n])
        rows.append(w1t._row("every peer reached at join (V3)", BOARDS[n], sorted(got),
                             set(PIS) - {n} <= got and "UNREACHABLE" not in logs[n]))
    fb = {n: hs.frameburst(session, n) if logs[n] else ("missing", "missing") for n in PIS}
    rows.append(w1t._row("frame burst 0 before and after (V4)", "the three Pis",
                         " ".join(f"{n}:{b}/{a}" for n, (b, a) in fb.items()),
                         all(v == ("0", "0") for v in fb.values())))
    for n in PIS:
        want = powers[n]
        rows.append(w1t._row(f"power {'auto' if want is None else f'{want / 100:g} dBm'}, then the"
                             " restore (V6)", BOARDS[n],
                             " | ".join(f"{a}->{d:g}" for a, d in w1t.powers_read_back(logs[n])),
                             w1t.power_held(logs[n], want)))
    return rows


def spread_row(means: Mapping[int, float], spread_max: float = SPREAD_MAX) -> dict:
    """The G31 spread against the long run's gate, 1.5x inclusive (W1ab's tuning reads 1.25x)."""
    return _named(w1t.balance_check(means, GATE_LABEL, spread_max))


def spread_of(rows: list[dict]) -> object:
    return next(r["measured"] for r in rows if r.get("check") == 6)


def decide(rows: list[dict]) -> str:
    """GO if every row held; RETRY by the preflight's rule (`hw_preflight.check`, F129: every Pi
    that failed was sender-limited and checks 2-5 held, the TP-Link's rate check being 2);
    ABORT if the spread alone failed; NO-GO on any other failure."""
    if all(r["held"] for r in rows):
        return "GO"
    failed = [r for r in rows if not r["held"]]
    rates = [r for r in failed if r["check"] == 1]
    if (rates and all("sender-limited" in r.get("note", "") for r in rates)
            and all(r["held"] for r in rows if r["check"] in (2, 3, 4, 5))):
        return "RETRY"
    return "ABORT" if all(r["check"] == 6 for r in failed) else "NO-GO"


def preflight(folder: Path, powers: Powers,
              spread_max: float = SPREAD_MAX) -> tuple[list[dict], str]:
    """The confirming preflight's rows (W1t's check numbers), then its verdict. W1ab reuses it at
    its tuning target; its timed plan has the same eight windows."""
    check_powers(powers)
    windows = window_rows(folder)
    rows = [_named(r) for r in pf._rate_rows(windows, pf._achieved(folder))]
    rows += [_named(r) | {"check": 3} for r in setup_checks(folder, powers)]
    n_planned = _n_windows(tune_plan(powers))
    n_complete = sum(1 for w in windows if w.get("complete"))
    n_node4 = sum(1 for w in windows if w["node4_ok"])
    gate = [w for w in windows if w["label"] == GATE_LABEL]
    usable = sum(1 for w in gate if w.get("usable"))
    rows += [w1t._row("every window complete", "all four", f"{n_complete}/{n_planned}",
                      n_complete == n_planned == len(windows), check=4),
             w1t._row("node 4's rules in every window", "one boot, the Pis' cell, 1 Mb/s fixed",
                      f"{n_node4}/{len(windows)}", bool(windows) and n_node4 == len(windows),
                      check=4),
             w1t._row(f"four {GATE_LABEL} windows usable", GATE_LABEL,
                      f"{usable}/{GATE_WINDOWS}", usable == GATE_WINDOWS == len(gate), check=4),
             w1t._row("no window under-voltage", "all windows",
                      sum(1 for w in windows if not w["power_ok"]),
                      bool(windows) and all(w["power_ok"] for w in windows), check=5),
             spread_row(w1g.sender_means(folder, GATE_LABEL), spread_max) | {"check": 6}]
    rows += [_named(r) for r in w1t.link_rows(folder)]
    return rows, decide(rows)


# ------------------------------------------------------------------------- reported readings
def _signal(session: Path, sender: int, rx: int) -> float | None:
    """The zero-address reading at `rx` halfway through the sender's own rate checks, averaged."""
    if not (session / f"node{rx}" / f"rssi_node{rx}.jsonl").exists():
        return None
    got = [r["any"] for r in hs.rssi(session, rx) if r["when"] == "mid"
           and r["tag"].split("_")[1] == f"R{sender}" and r["any"] is not None]
    return st.mean(got) if got else None


def _loss_at(session: Path, sender: int, rx: int) -> float | None:
    """The sender's loss at one receiver, averaged over the G31 windows (1 - received / sent)."""
    got = []
    for tag, parts in w1d._files(session).items():
        tx, rxs = parts.get("tx", {}), parts.get("rx", {})
        if tag.split("_")[1] == GATE_LABEL and sender in tx and rx in rxs:
            n = rxs[rx]["by_source"].get(f"10.0.0.{sender}", {}).get("received_unique", 0)
            got.append(1 - n / tx[sender]["sent"])
    return st.mean(got) if got else None


def capture_status(tp_dbm: float, pi3_dbm: float, tp_loss: float, pi3_loss: float) -> str:
    """F146's rule for one pair: readings >= 4 dB apart predict the louder loses less."""
    if abs(tp_dbm - pi3_dbm) < CAPTURE_DB:
        return "no prediction (under 4 dB)"
    louder_less = tp_loss < pi3_loss if tp_dbm > pi3_dbm else pi3_loss < tp_loss
    return "held" if louder_less else "missed"


def capture_pair(session: Path) -> dict:
    """Reading (b), reported: the TP-Link against the Pi 3 at pi-B. The prediction is a miss."""
    s_tp, s_pi3 = _signal(session, TPLINK, CAPTURE_RX), _signal(session, 3, CAPTURE_RX)
    l_tp, l_pi3 = _loss_at(session, TPLINK, CAPTURE_RX), _loss_at(session, 3, CAPTURE_RX)
    what = "capture pair TP-Link vs Pi 3 at pi-B (reading b)"
    if s_tp is None or s_pi3 is None or l_tp is None or l_pi3 is None:
        return w1t._row(what, "not available", "", False, predicted="missed") | {
            "held": "not determined"}
    status = capture_status(s_tp, s_pi3, l_tp, l_pi3)
    return w1t._row(what, status, f"{s_tp:g} vs {s_pi3:g} dBm", status == "missed",
                    predicted="missed", tplink_dbm=round(s_tp, 2), pi3_dbm=round(s_pi3, 2),
                    tplink_loss_pct=round(100 * l_tp, 2), pi3_loss_pct=round(100 * l_pi3, 2))


def tplink_cycles(marks: list[dict], band: tuple[int, int] = TPLINK_CYCLE_US) -> dict:
    """Reading (c), reported: the TP-Link's two rate-check cycles, predicted within 1960-1980 us."""
    lo, hi = band
    got = [m["measured"] for m in marks if m["group"] == BOARDS[TPLINK] and m["measured"] != ""]
    inside = len(got) == 2 and all(lo <= c <= hi for c in got)
    return w1t._row("TP-Link rate checks (reading c)",
                    f"{'within' if inside else 'not within'} {lo}-{hi} us",
                    " | ".join(f"{c:.1f}" for c in got), inside, band_lo=lo, band_hi=hi)


# --------------------------------------------------------------------------------- the score
def score(session: Path, powers: Powers, extra_setup: tuple[dict, ...] = (),
          cycle_band: tuple[int, int] = TPLINK_CYCLE_US) -> tuple[list[dict], list[dict]]:
    """The windows, then the rows: gate, validity, bracket, background, crossings, readings. W1ab
    adds its timing row to the validity (`extra_setup`) and moves reading (c)'s band."""
    check_powers(powers)
    windows = window_rows(session)
    marks = [_named(m) for m in w1t.sentinels(windows)]
    controls = [w["loss"] for w in windows if w1d.CONTROL.fullmatch(w["label"])
                and w["power_ok"] and w["node4_ok"] and "loss" in w]
    b = st.mean(controls) if controls else float("nan")
    background = w1t._row("background (V2)", "controls", round(b, 6), b <= w1d.BACKGROUND_STOP,
                          band_hi=w1d.BACKGROUND_STOP, windows=len(controls))
    setup = [_named(r) for r in setup_checks(session, powers)] + list(extra_setup)
    balance = _named(w1t.balance_check(w1g.sender_means(session, SPREAD_LABEL), SPREAD_LABEL,
                                       SPREAD_MAX))
    balance["what"] += " (V5)"
    valid = (len(marks) == 2 * len(NODES) and all(m["held"] is True for m in marks)
             and background["held"] is True and balance["held"] is True
             and all(r["held"] is True for r in setup))
    scored = w1g._crossings(windows, b)
    scored.append(w1t.repeatability(scored[-1]) | {"what": "repeatability (W1aa-6)"})
    if not valid:
        scored = [r | {"held": f"void (session): {r['held']}"} for r in scored]
    head = w1t._row("session", "valid" if valid else "VOID", "", valid, windows=len(windows))
    return windows, ([_named(w1t.gate(session, windows)), head] + setup + [balance] + marks
                     + [background] + scored + [tplink_cycles(marks, cycle_band),
                                                    capture_pair(session)])


# ----------------------------------------------------------------------------------- output
def _write(path: Path, rows: list[dict], run: str) -> None:
    buf = io.StringIO()
    config = {"boards": BOARDS, "source_plan": w1t.SOURCE_PLAN.name, "gate": GATE_LABEL,
              "gate_windows": GATE_WINDOWS, "spread_label": SPREAD_LABEL, "spread_max": SPREAD_MAX,
              "registered_powers": REGISTERED_POWERS, "rate_band_s": w1d.RATE_BAND_S,
              "background_stop": w1d.BACKGROUND_STOP, "min_usable": w1d.MIN_USABLE,
              "w1j_ratio": w1t.W1J_RATIO, "repeat_tol": w1t.REPEAT_TOL,
              "own_cell": w1f.OWN_CELL, "rate_fixed": w1f.RATE_FIXED, "capture_rx": CAPTURE_RX,
              "capture_db": CAPTURE_DB, "tplink_cycle_us": TPLINK_CYCLE_US}
    for k, v in {**provenance.env_block(), "run": run,
                 "config_hash": provenance.config_hash(config)}.items():
        buf.write(f"# {k}={v}\n")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    w = csv.DictWriter(buf, fieldnames=fields, restval="", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(buf.getvalue())


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--plan", action="store_true")
    what.add_argument("--tune-plan", action="store_true")
    what.add_argument("--preflight", type=Path, metavar="PREFLIGHT_DIR")
    what.add_argument("--score", type=Path, metavar="SESSION_DIR")
    ap.add_argument("--powers", metavar="1:600,2:auto,3:900,4:auto")
    ap.add_argument("--out", type=Path, help="where --plan / --tune-plan write (default: tracked)")
    args = ap.parse_args()
    powers = w1t.parse_powers(args.powers) if args.powers else dict(REGISTERED_POWERS)
    try:
        check_powers(powers)
    except ValueError as e:
        ap.error(str(e))
    if args.plan or args.tune_plan:
        lines = plan(powers) if args.plan else tune_plan(powers)
        w1t._write_plan(lines, args.out or (PLAN if args.plan else PREFLIGHT_PLAN))
        return
    if args.preflight is not None:
        rows, verdict = preflight(args.preflight, powers)
        _write(args.preflight / "preflight.csv", rows, "w1aa_preflight")
        for r in rows:
            print(f"  [{r['check']}] {'ok ' if r['held'] else 'NO '} {r['what']} | {r['group']} | "
                  f"{r['measured']} {('| ' + str(r['note'])) if r.get('note') else ''}")
        print(f"{verdict} SPREAD={spread_of(rows)}")
        sys.exit(EXIT[verdict])
    windows, rows = score(args.score, powers)
    _write(w1d.HW / f"{args.score.name}_windows.csv", windows, "w1aa_windows")
    _write(w1d.RAW / f"w1aa_{args.score.name}.csv", rows, "w1aa")
    for r in rows:
        print("  " + "  ".join(f"{k}={v}" for k, v in r.items() if v != ""))


if __name__ == "__main__":
    main()

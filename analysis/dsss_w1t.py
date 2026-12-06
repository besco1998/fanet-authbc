#!/usr/bin/env python3
"""W1t: W1j repeated on four Pis, the Pi 3 B+ as node 4 and the TP-Link sniffing.

predictions/W1t.md. W1j (F132) measured the AUTHBC / per-record capacity ratio on four radios, the
fourth a USB TP-Link on BeagleBone Blue 2. W1t runs W1j's 52 windows on four Raspberry Pis: node 4
is a Pi 3 Model B+ (the Pi 4's radio chip and firmware on a Pi 3-class processor), and the TP-Link
returns to sniffing. W1f's predictions are scored unchanged: `dsss_w1f.predict` simulates four
identical standard-DCF stations, so nothing in them belongs to a particular radio.

    python analysis/dsss_w1t.py --plan [--powers P] [--out FILE]       -> the long run's plan
    python analysis/dsss_w1t.py --tune-plan [--powers P] [--out FILE]  -> a tuning preflight's
    python analysis/dsss_w1t.py --step DIR --powers P
        -> exit 0 TUNED, 4 RETRY, 5 ADJUST (prints POWERS=...), 3 STOP or NO-GO
    python analysis/dsss_w1t.py --score SESSION_DIR --powers P
        -> results/hw/channel24/<session>_windows.csv and results/raw/w1t_<session>.csv

Reused unchanged: W1h's 52 windows (`plan_w1h.txt`); W1f's reducer (`dsss_w1f.window_rows`);
W1g's per-sender loss, balance limit, crossings and registered predictions (`dsss_w1g`); W1i's
power notation (`dsss_w1i`); W1m's 1 dB grid, target and step limit (`dsss_w1m`); the preflight's
sender-limited rule and achieved-rate reader (`hw_preflight`); the frame-burst read-backs
(`hw_session`). New here, because node 4 is a Pi and the kit is `run_window_plan2.sh`: node 4's
TP-Link rules (boot, own-cell BSSID, `rate_ctl`) become the Pis' own (every peer reached at join,
frame burst 0, the power read back in `session.log`), and the tuning rule loses its TP-Link clause.
"""
from __future__ import annotations

import argparse
import csv
import io
import re
import statistics as st
import sys
from collections.abc import Mapping
from pathlib import Path
from typing import Any

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "analysis"))

import dsss_w1m as w1m  # noqa: E402
import hw_preflight as pf  # noqa: E402
import hw_session as hs  # noqa: E402
import s0  # noqa: E402

from authbc.bench import provenance  # noqa: E402

w1i, w1g, w1f = w1m.w1i, w1m.w1g, w1m.w1f
w1d = w1f.w1d
BOARDS = {1: "pi-A (BCM4345/6)", 2: "pi-B (BCM4345/6)", 3: "Pi 3 (BCM43430/1)",
          4: "Pi 3 B+ (BCM4345/6)"}
PIS = tuple(BOARDS)
PI4S, PI3 = (1, 2), 3                 # the two groups the B+'s rate check is reported against
NODE_B_PLUS = 4
SOURCE_PLAN = w1d.PLANS / "plan_w1h.txt"   # W1j's windows, verbatim
PLAN = w1d.PLANS / "plan_w1t.txt"
TUNE_PLAN = w1d.PLANS / "plan_w1t_tune.txt"
START_POWERS: dict[int, int | None] = {1: 600, 2: None, 3: 1100, 4: None}   # W1j's, B+ at auto
GATE_LABEL = "G31"
GATE_WINDOWS = 4
SPREAD_LABEL = w1g.SPREAD_LABEL       # A31
SPREAD_MAX = w1g.SPREAD_MAX           # V5: 1.5x, not widened
TUNE_TARGET = w1m.TUNE_TARGET         # 1.25x, margin under V5 (F130)
W1J_RATIO = 3.280                     # W1j's measured ratio (F132): W1t-6 asks if it repeats
REPEAT_TOL = 0.05                     # W1m-6's and W1n-6's +-5 %, not widened
GRID = w1m.GRID                       # auto, then 14 ... 4 dBm in 1 dB steps
MAX_STEPS = w1m.MAX_STEPS             # 6
EXIT = w1i.EXIT
Powers = Mapping[int, int | None]
format_powers, parse_powers = w1i.format_powers, w1i.parse_powers
PEER_OK = re.compile(r"peer 10\.0\.0\.(\d+) reachable")
TPLINK_FIELDS = ("boot_before", "boot_after", "bssid", "rate_ctl")
POWER_LINE = re.compile(r"txpower asked (\S+):\s+txpower ([\d.]+) dBm")


# ------------------------------------------------------------------------------------- plans
def _source_windows() -> list[str]:
    return [ln for ln in SOURCE_PLAN.read_text().splitlines()
            if ln.strip() and not ln.startswith("#")]


def _with_powers(line: str, powers: Powers) -> str:
    """The plan's first window carries every node's power (run_window_plan2.sh's sixth field)."""
    label, fps, size, senders, *rest = line.split()
    seconds = rest[0] if rest else "25"
    return f"{label} {fps} {size} {senders} {seconds} {format_powers(powers)}"


def plan(powers: Powers = START_POWERS) -> list[str]:
    """W1h's 52 windows for nodes 1-4, the powers set before the first and held to the revert."""
    body = _source_windows()
    return (["# nodes: 1,2,3,4",
             "# W1t (predictions/W1t.md): W1h's 52 windows verbatim on four Pis, node 4 the Pi 3"
             " B+; the powers set before the first window hold until the revert sets them to auto"]
            + [_with_powers(body[0], powers)] + body[1:])


def tune_plan(powers: Powers = START_POWERS) -> list[str]:
    """One tuning preflight: the four rate checks, then four G31 windows (W1h's gate line)."""
    body = _source_windows()
    rates = [ln for ln in body if w1d.RATE_CHECK.fullmatch(ln.split()[0])][:len(PIS)]
    gate = next(ln for ln in body if ln.split()[0] == GATE_LABEL)
    return (["# nodes: 1,2,3,4",
             "# W1t tuning preflight (never scored): rate checks, then the balance at G31"]
            + [_with_powers(rates[0], powers)] + rates[1:] + [gate] * GATE_WINDOWS)


# ---------------------------------------------------------------------------- node-level reads
def _log(session: Path, node: int) -> str:
    path = session / f"node{node}" / "session.log"
    return path.read_text() if path.exists() else ""


def peers_reached(log: str) -> set[int]:
    return {int(m.group(1)) for m in PEER_OK.finditer(log)}


def powers_read_back(log: str) -> list[tuple[str, float]]:
    """Every `txpower asked <setting>: txpower <dBm> dBm` line, in order."""
    return [(m.group(1), float(m.group(2))) for m in POWER_LINE.finditer(log)]


def power_held(log: str, want: int | None) -> bool:
    """V6 for one node: its first setting is the asked one, read back at that power if held, and the
    run ended with the kit's restore (which sets auto) reporting the LAN address back."""
    got = powers_read_back(log)
    if not got or "reverted OK" not in log:
        return False
    asked, dbm = got[0]
    if want is None:
        return asked == "auto"
    return asked == str(want) and abs(dbm - want / 100) < 1e-9


def throttle_values(session: Path) -> set[str]:
    """Every throttle read-back of every window on every board (`ctr_*.json`)."""
    values: set[str] = set()
    for parts in w1d._files(session).values():
        for c in parts.get("ctr", {}).values():
            values |= {c.get("throttled_before", "missing"), c.get("throttled_after", "missing")}
    return values


# ------------------------------------------------------------------------------- the windows
def window_rows(session: Path) -> list[dict]:
    """W1f's reducer on all four nodes; node 4 is a Pi, so it counts when its files are there."""
    rows = w1f.window_rows(session, nodes=set(PIS))
    for r in rows:
        for k in TPLINK_FIELDS:      # read from node 4's counters by W1f; a Pi has none of them
            r.pop(k, None)
        r["node4_ok"] = bool(r["complete"])
        if "usable" in r:
            r["usable"] = bool(r["usable"]) and r["node4_ok"]
    return rows


def _band(c_us: float) -> bool:
    lo, hi = (1e6 * x for x in w1d.RATE_BAND_S)
    return lo <= c_us <= hi


def sentinels(windows: list[dict]) -> list[dict]:
    """W1t-1: the eight rate checks, R1-R4 before and after, in W1d's band with no under-voltage."""
    rates = [w for w in windows if w1d.RATE_CHECK.fullmatch(w["label"])]
    first = min((w1f._index(w) for w in windows if not w1d.RATE_CHECK.fullmatch(w["label"])),
                default=0)
    return [{"what": f"rate check {'before' if w1f._index(w) < first else 'after'}",
             "group": BOARDS[int(w["label"][1:])], "measured": w.get("cycle_us", ""),
             "predicted": round(1e6 * w1d.STANDARD_CYCLE_S, 1),
             "band_lo": 1e6 * w1d.RATE_BAND_S[0], "band_hi": 1e6 * w1d.RATE_BAND_S[1],
             "held": bool(w["power_ok"] and w["node4_ok"]) and "cycle_us" in w
             and _band(w["cycle_us"]), "windows": 1} for w in rates]


def balance_check(means: Mapping[int, float], label: str, limit: float) -> dict:
    """W1g's rule on four Pis: every sender's loss within `limit` of every other's."""
    complete = len(means) == len(PIS) and min(means.values(), default=0) > 0
    spread = max(means.values()) / min(means.values()) if complete else float("nan")
    return {"what": f"senders within {limit:g}x", "group": label,
            "measured": round(spread, 3) if complete else "", "predicted": "", "band_lo": "",
            "band_hi": limit, "held": complete and spread <= limit,
            "windows": " ".join(f"{BOARDS[s].split(' (')[0]}={100 * m:.2f}%"
                                for s, m in sorted(means.items()))}


def _row(what: str, group: str, measured: object, held: bool, **kw: Any) -> dict:
    return {"what": what, "group": group, "measured": measured, "predicted": "", "band_lo": "",
            "band_hi": "", "held": held, "windows": ""} | kw


def setup_checks(session: Path, powers: Powers) -> list[dict]:
    """V1 (no throttle bit on any board), V3 (one cell), V4 (frame burst 0), V6 (powers)."""
    logs = {n: _log(session, n) for n in PIS}
    thr = throttle_values(session)
    rows = [_row("no throttle bit on any board (V1)", "every window", " ".join(sorted(thr)),
                 thr == {"0x0"})]
    for n in PIS:
        others = set(PIS) - {n}
        got = peers_reached(logs[n])
        rows.append(_row("every peer reached at join (V3)", BOARDS[n], sorted(got),
                         others <= got and "UNREACHABLE" not in logs[n]))
    fb = {n: hs.frameburst(session, n) if (session / f"node{n}").is_dir() else ("missing",) * 2
          for n in PIS}
    rows.append(_row("frame burst 0 before and after (V4)", "all four",
                     " ".join(f"{n}:{b}/{a}" for n, (b, a) in fb.items()),
                     all(v == ("0", "0") for v in fb.values())))
    for n in PIS:
        want = powers.get(n)
        rows.append(_row(f"power {'auto' if want is None else f'{want / 100:g} dBm'}, then the"
                         " restore (V6)", BOARDS[n],
                         " | ".join(f"{a}->{d:g}" for a, d in powers_read_back(logs[n])),
                         power_held(logs[n], want)))
    return rows


# ------------------------------------------------------------------------------- the tuning
def next_powers(losses: Mapping[int, float], powers: Powers) -> tuple[dict[int, int | None], str]:
    """W1m's rule (`dsss_w1m.next_powers`) with every node a Pi, so its TP-Link clause is gone.

    1. every Pi too strong (loss below L_max / 1.25) goes down one rung, if above the floor;
    2. the weakest sender, if a held Pi below auto, goes up one rung.
    BALANCED if already within 1.25x; STOP if no knob can move.
    """
    new = dict(powers)
    if max(losses.values()) <= TUNE_TARGET * min(losses.values()):
        return new, "BALANCED"
    l_max = max(losses.values())
    weakest = max(losses, key=lambda s: losses[s])
    strong = {s for s, v in losses.items() if v < l_max / TUNE_TARGET}
    moves = []
    for s in sorted(strong):
        if new[s] != GRID[-1]:
            new[s] = w1m._step(new[s], +1)
            moves.append(f"node{s} down to {format_powers({s: new[s]}).split(':')[1]}")
    if powers[weakest] is not None:
        new[weakest] = w1m._step(new[weakest], -1)
        moves.append(f"node{weakest} up to {format_powers({weakest: new[weakest]}).split(':')[1]}")
    if not moves:
        return new, "STOP: no knob can move (the strong senders are at the floor)"
    return new, "ADJUST: " + "; ".join(moves)


def _rate_rows(windows: list[dict], achieved: Mapping[str, float]) -> list[dict]:
    """The preflight's check 1 on four Pis: in band, and not limited by its own offered rate."""
    rows = []
    for node in PIS:
        mine = [w for w in windows if w["label"] == f"R{node}" and "cycle_us" in w]
        if not mine:
            rows.append(_row("rate check", BOARDS[node], "", False, note="missing", check=1))
            continue
        w = mine[0]
        limited = achieved.get(w["window"], 0.0) >= pf.SENDER_LIMITED * w["rate_fps"]
        held = _band(w["cycle_us"]) and not limited
        note = ("sender-limited: faster than 1 Mb/s (F129)" if limited
                else "" if held else "outside the band")
        rows.append(_row("rate check", BOARDS[node], w["cycle_us"], held, note=note, check=1))
    return rows


def link_rows(session: Path) -> list[dict]:
    """The preflight's check 7: alone in its rate check, a sender reaches every receiver >= 97 %."""
    rows = []
    for tag, parts in sorted(w1d._files(session).items()):
        label, tx, rx = tag.split("_")[1], parts.get("tx", {}), parts.get("rx", {})
        if not w1d.RATE_CHECK.fullmatch(label) or len(tx) != 1:
            continue
        s, sent = next(iter(tx.items()))[0], next(iter(tx.values()))["sent"]
        got = {r: rx[r]["by_source"].get(f"10.0.0.{s}", {}).get("received_unique", 0) / sent
               for r in PIS if r != s and r in rx}
        worst = min(got.values(), default=0.0)
        rows.append(_row("alone, every receiver >= 97 %", BOARDS[s], round(worst, 4),
                         len(got) == len(PIS) - 1 and worst >= pf.LINK_MIN, check=7))
    return rows


def preflight(folder: Path, powers: Powers, limit: float = TUNE_TARGET) -> tuple[list[dict], str]:
    """The tuning preflight's checks, then GO, RETRY or NO-GO (the balance alone may fail: 6)."""
    windows = window_rows(folder)
    rows = _rate_rows(windows, pf._achieved(folder))
    rows += [r | {"check": 3} for r in setup_checks(folder, powers)]
    n_complete = sum(1 for w in windows if w.get("complete"))
    n_planned = sum(1 for ln in tune_plan() if not ln.startswith("#"))
    rows.append(_row("every window complete", "all four", f"{n_complete}/{n_planned}",
                     n_complete == n_planned == len(windows), check=4))
    rows.append(_row("no window under-voltage", "all windows",
                     sum(1 for w in windows if not w["power_ok"]),
                     bool(windows) and all(w["power_ok"] for w in windows), check=5))
    gate = [w for w in windows if w["label"] == GATE_LABEL and w.get("usable")]
    bal = balance_check(w1g.sender_means(folder, GATE_LABEL), GATE_LABEL, limit)
    rows.append(bal | {"held": bal["held"] and len(gate) == GATE_WINDOWS, "check": 6,
                       "note": f"usable {len(gate)}/{GATE_WINDOWS}"})
    rows += link_rows(folder)
    if all(r["held"] for r in rows):
        return rows, "GO"
    failed = [r for r in rows if r["check"] == 1 and not r["held"]]
    fast = bool(failed) and all("sender-limited" in r.get("note", "") for r in failed)
    others = all(r["held"] for r in rows if r["check"] in (3, 4, 5))
    return rows, "RETRY" if fast and others else "NO-GO"


def step(folder: Path, powers: Powers) -> tuple[str, dict[int, int | None], list[dict]]:
    """One tuning step from a preflight's files: TUNED, RETRY, ADJUST, STOP or NO-GO."""
    rows, verdict = preflight(folder, powers)
    if verdict == "GO":
        return "TUNED", dict(powers), rows
    if verdict == "RETRY":
        return "RETRY", dict(powers), rows
    if any(not r["held"] for r in rows if r["check"] != 6):
        return "NO-GO", dict(powers), rows
    new, action = next_powers(w1g.sender_means(folder, GATE_LABEL), powers)
    return ("STOP" if action.startswith("STOP") else "ADJUST"), new, rows + [
        _row(action, format_powers(new), "", not action.startswith("STOP"), check="tune")]


# --------------------------------------------------------------------------------- the score
def gate(session: Path, windows: list[dict]) -> dict:
    """W1h's gate on four Pis: the session's four G31 windows usable and within 1.5x."""
    mine = [w for w in windows if w["label"] == GATE_LABEL]
    usable = sum(1 for w in mine if w.get("usable"))
    bal = balance_check(w1g.sender_means(session, GATE_LABEL), GATE_LABEL, SPREAD_MAX)
    go = bal["held"] and usable == GATE_WINDOWS == len(mine)
    return bal | {"what": "gate (decides whether this run is the session)",
                  "group": "GO" if go else "ABORT", "held": go,
                  "windows": f"{bal['windows']}; usable {usable}/{GATE_WINDOWS}"}


def _mean_cycle(marks: list[dict], nodes: tuple[int, ...]) -> float | None:
    v = [m["measured"] for m in marks
         if m["group"] in {BOARDS[n] for n in nodes} and m["measured"] != ""]
    return st.mean(v) if v else None


def repeatability(ratio: dict) -> dict:
    """W1t-6: the ratio within +-5 % of W1j's 3.280, as W1m-6 and W1n-6 registered it."""
    lo, hi = round(W1J_RATIO * (1 - REPEAT_TOL), 3), round(W1J_RATIO * (1 + REPEAT_TOL), 3)
    got = ratio["measured"]
    return {"what": "repeatability (W1t-6)", "group": "ratio vs W1j's 3.280", "measured": got,
            "predicted": W1J_RATIO, "band_lo": lo, "band_hi": hi,
            "held": (lo <= got <= hi) if got != "" else "not determined", "windows": ""}


def b_plus_cycle(marks: list[dict]) -> dict:
    """Reported, not scored: the B+'s rate-check cycle against the Pi 4s' and the Pi 3's.

    Nearer the Pi 4s says the cycle follows the radio chip; nearer the Pi 3, the host.
    """
    plus = _mean_cycle(marks, (NODE_B_PLUS,))
    pi4, pi3 = _mean_cycle(marks, PI4S), _mean_cycle(marks, (PI3,))
    if plus is None or pi4 is None or pi3 is None:
        return _row("B+ rate-check cycle (reported)", "incomplete", "", False)
    nearer = "the Pi 4s (chip)" if abs(plus - pi4) < abs(plus - pi3) else "the Pi 3 (host)"
    return _row("B+ rate-check cycle (reported)", f"nearer {nearer}", round(plus, 1), True,
                windows=f"Pi 4s {pi4:.1f} us, Pi 3 {pi3:.1f} us")


def score(session: Path, powers: Powers) -> tuple[list[dict], list[dict]]:
    """The windows, then the rows: gate, validity V1-V6, bracket, background, crossings."""
    windows = window_rows(session)
    marks = sentinels(windows)
    controls = [w["loss"] for w in windows if w1d.CONTROL.fullmatch(w["label"])
                and w["power_ok"] and w["node4_ok"] and "loss" in w]
    b = st.mean(controls) if controls else float("nan")
    background = {"what": "background (V2)", "group": "controls", "measured": round(b, 6),
                  "predicted": "", "band_lo": "", "band_hi": w1d.BACKGROUND_STOP,
                  "held": b <= w1d.BACKGROUND_STOP, "windows": len(controls)}
    setup = setup_checks(session, powers)
    balance = balance_check(w1g.sender_means(session, SPREAD_LABEL), SPREAD_LABEL, SPREAD_MAX)
    balance["what"] += " (V5)"
    valid = (len(marks) == 2 * len(PIS) and all(m["held"] is True for m in marks)
             and background["held"] is True and balance["held"] is True
             and all(r["held"] is True for r in setup))
    scored = w1g._crossings(windows, b)
    scored.append(repeatability(scored[-1]))
    if not valid:
        scored = [r | {"held": f"void (session): {r['held']}"} for r in scored]
    head = _row("session", "valid" if valid else "VOID", "", valid, windows=len(windows))
    return windows, ([gate(session, windows), head] + setup + [balance] + marks + [background]
                     + scored + [b_plus_cycle(marks)])


def sniffer_census(session: Path) -> list[dict]:
    """Reported, not scored: frames the TP-Link captured per Pi, and its kernel drop line."""
    frames = s0.sniffer_frames(session)
    counts = {n: sum(1 for f in frames if f.src_ip == f"10.0.0.{n}") for n in PIS}
    log = (session / "sniffer" / "sniffer.log")
    drops = next((ln.strip() for ln in log.read_text().splitlines()
                  if "dropped by kernel" in ln), "missing") if log.exists() else "missing"
    return ([_row("sniffer frames (reported)", BOARDS[n], c, True) for n, c in counts.items()]
            + [_row("sniffer frames from others (reported)", "not 10.0.0.1-4",
                    len(frames) - sum(counts.values()), True),
               _row("sniffer kernel drops (reported)", "sniffer.log", drops, True)])


def _write(path: Path, rows: list[dict], run: str) -> None:
    buf = io.StringIO()
    config = {"boards": BOARDS, "source_plan": SOURCE_PLAN.name, "gate": GATE_LABEL,
              "gate_windows": GATE_WINDOWS, "spread_max": SPREAD_MAX, "tune_target": TUNE_TARGET,
              "grid": GRID, "max_steps": MAX_STEPS, "rate_band_s": w1d.RATE_BAND_S,
              "background_stop": w1d.BACKGROUND_STOP, "min_usable": w1d.MIN_USABLE,
              "w1j_ratio": W1J_RATIO, "repeat_tol": REPEAT_TOL}
    for k, v in {**provenance.env_block(), "run": run,
                 "config_hash": provenance.config_hash(config)}.items():
        buf.write(f"# {k}={v}\n")
    fields = list(dict.fromkeys(k for r in rows for k in r))
    w = csv.DictWriter(buf, fieldnames=fields, restval="", lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(buf.getvalue())


def _write_plan(lines: list[str], out: Path) -> None:
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text("\n".join(lines) + "\n")
    print(out.read_text(), end="")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--plan", action="store_true")
    what.add_argument("--tune-plan", action="store_true")
    what.add_argument("--step", type=Path, metavar="PREFLIGHT_DIR")
    what.add_argument("--score", type=Path, metavar="SESSION_DIR")
    ap.add_argument("--powers", metavar="1:600,2:auto,3:1100,4:auto")
    ap.add_argument("--out", type=Path, help="where --plan / --tune-plan write (default: tracked)")
    args = ap.parse_args()
    powers = parse_powers(args.powers) if args.powers else dict(START_POWERS)
    if set(powers) != set(PIS):
        ap.error(f"--powers must name nodes {PIS}")
    if args.plan or args.tune_plan:
        lines = plan(powers) if args.plan else tune_plan(powers)
        _write_plan(lines, args.out or (PLAN if args.plan else TUNE_PLAN))
        return
    if args.step is not None:
        verdict, new, rows = step(args.step, powers)
        _write(args.step / "tune.csv", rows, "w1t_tune")
        for r in rows:
            print(f"  [{r.get('check', '')}] {'ok ' if r['held'] else 'NO '} {r['what']} | "
                  f"{r['group']} | {r['measured']} {('| ' + r['note']) if r.get('note') else ''}")
        print(f"{verdict} POWERS={format_powers(new)}")
        sys.exit(EXIT[verdict])
    windows, rows = score(args.score, powers)
    try:
        rows += sniffer_census(args.score)
    except FileNotFoundError as e:   # the census is reported only; its absence voids nothing
        rows.append(_row("sniffer (reported)", "no capture", str(e), False))
    _write(w1d.HW / f"{args.score.name}_windows.csv", windows, "w1t_windows")
    _write(w1d.RAW / f"w1t_{args.score.name}.csv", rows, "w1t")
    for r in rows:
        print("  " + "  ".join(f"{k}={v}" for k, v in r.items() if v != ""))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Gate for the mixed-swarm scenario (work package B): `authbc-links-mixed.cc` must be the audit
twin when its classes are equal.

* **Off** (nHeavy = 0): the same output file, byte for byte, as `authbc-links-audit.cc`.
* **On, equal classes** (nHeavy = N, the heavy class given the light class's size, rate and
  jitter): the same file again, apart from the four lines that name the heavy class. This checks
  the heavy path itself, including its start-time draw.

Cells C, D (802.11a) and Pb1D (802.11b), seeds 1–3, 20 s, the designated source. Writes
results/raw/links_mixed_identity.csv; exits non-zero on any difference.

    python ns3/verify_mixed_twin.py
"""
from __future__ import annotations

import csv
import io
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "src"))
sys.path.insert(0, str(REPO / "ns3"))

from ns3_paths import ns3_root  # noqa: E402
from verify_audit_twin import CELLS, SEEDS, _args  # noqa: E402

from authbc.bench import provenance  # noqa: E402

OUT = REPO / "results" / "raw" / "links_mixed_identity.csv"
HEAVY_KEYS = ("n_heavy,", "heavy_frame_size,", "heavy_frames_per_sec,", "heavy_jitter_ms,")


def _run(exe: Path, args: list[str], env: dict[str, str]) -> None:
    subprocess.run([str(exe), *args], env=env, check=True, capture_output=True)


def main() -> int:
    build = ns3_root() / "build" / "scratch"
    audit = build / "ns3.48-authbc-links-audit-optimized"
    mixed = build / "ns3.48-authbc-links-mixed-optimized"
    env = {**os.environ, "LD_LIBRARY_PATH": str(ns3_root() / "build" / "lib")}
    rows, bad = [], 0
    with tempfile.TemporaryDirectory() as td:
        for cell, (n, fps, size, jit, *_rest) in CELLS.items():
            for seed in SEEDS:
                pa, po, pe = (Path(td) / f"{cell}_{seed}_{k}" for k in ("a", "off", "eq"))
                _run(audit, _args(cell, seed, pa), env)
                _run(mixed, _args(cell, seed, po), env)
                _run(mixed, [*_args(cell, seed, pe), f"--nHeavy={n}", f"--heavyFrameSize={size}",
                             f"--heavyFramesPerSec={fps!r}", f"--heavyJitterMs={jit!r}"], env)
                ref = Path(f"{pa}.csv").read_text()
                off = Path(f"{po}.csv").read_text()
                eq = "".join(ln for ln in Path(f"{pe}.csv").read_text().splitlines(keepends=True)
                             if not ln.startswith(HEAVY_KEYS))
                ok_off, ok_eq = off == ref, eq == ref
                bad += (not ok_off) + (not ok_eq)
                deliv = dict(csv.reader(ref.splitlines()[1:]))["delivered_frac"]
                rows.append({"cell": cell, "seed": seed, "audit_delivered": deliv,
                             "mixed_off_identical": int(ok_off),
                             "mixed_equal_classes_identical": int(ok_eq)})
                print(rows[-1], flush=True)
    buf = io.StringIO("".join(f"# {k}={v}\n" for k, v in
                              {**provenance.env_block(), "run": OUT.stem}.items()))
    w = csv.DictWriter(buf, fieldnames=list(rows[0]), lineterminator="\n")
    w.writeheader()
    w.writerows(rows)
    OUT.write_text(buf.getvalue())
    print(f"{len(rows)} cell-seeds, {bad} differences")
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())

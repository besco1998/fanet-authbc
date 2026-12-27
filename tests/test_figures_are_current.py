"""Every figure the paper includes must be regenerable from the frozen CSVs (audit I6).

**Why this file exists.** `fig_e5_codesign.png` shipped in the paper for ten days plotting
H_f = 40 B after B1 measured it at 44 B. Its caption said "104 B to 26.0 B" while the
table beside it said 108 to 27.0, and nothing compared them. Two further figures (`e4_crossover`,
`fig_envelope`) were equally stale.

The cause was structural: the frozen gate re-derives CSVs, and `make figures` regenerated only the
E1--E3 subset, so the other four generators were never run by any gate. A figure could therefore
drift from the data it claims to plot while every check passed --- the same shape as the four
paper-vs-artifact contradictions, one layer further out.

⚠️ This test asserts *regenerability*, not byte-equality of the committed PNGs. Matplotlib output is
not portable across versions, so byte-comparing images would fail for reasons unrelated to
correctness. What it checks is that every generator still runs against the current frozen data and
produces every figure the paper cites --- which is what would have caught the H_f drift.
"""

from __future__ import annotations

import re
import struct
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
FIGDIR = REPO / "results" / "figures"
GENERATORS = [
    "figures_e123.py",
    "figures_e4.py",
    "figures_e5.py",
    "figures_envelope_lora.py",
    "figures_ns3.py",
    "figures_nmax.py",
    "figures_frames.py",
    "figures_revision.py",
    # 2026-12-11: the simplified paper's figures (2026-12-03) and the hardware figures; until
    # now no gate ran figures_simplified.py, though the paper cites four of its figures
    "figures_simplified.py",
    "figures_hardware.py",
]


def _figures_cited_by_the_paper() -> set[str]:
    # the paper and its supplementary file (2026-12-28), which holds the side studies' figures
    tex = "".join((REPO / "paper" / f"{name}.tex").read_text() for name in ("main", "supplement"))
    # since the sn-jnl layout (2026-10-27) figures are placed at their natural size, no options
    return set(re.findall(r"\\includegraphics(?:\[[^]]*\])?\{([^}]+)\}", tex))


def test_every_figure_the_paper_cites_exists():
    missing = sorted(f for f in _figures_cited_by_the_paper() if not (FIGDIR / f).exists())
    assert not missing, f"paper cites figures that are not in results/figures/: {missing}"


def test_the_paper_cites_its_data_figures():
    """The exclusion, the capacity search and the bytes-against-batch curve each have a figure
    drawn from their artifact.

    (Until 2026-10 this test required `fig_envelope.png`, the capacity envelope computed from one
    load ceiling. The direct search replaced that envelope —
    predictions/NMAX_DIRECT_EXPECTATIONS.md —
    and the figure went with it; the thesis keeps it, labelled as the approximation it is.)
    """
    cited = _figures_cited_by_the_paper()
    # 2026-12-03 (simplified paper): the capacity search is drawn with the model over it, from the
    # same runs; fig_nmax_direct.png stays for the thesis. 2026-12-28 (approved plan): its two
    # operating points and the mixed swarm share two figures, one here and one in the supplement.
    for required in ("fig_t6_exclusion.png", "fig_capacity_panels.png",
                     "fig_capacity_panels_supplement.png", "fig_bytes_vs_batch.png"):
        assert required in cited, f"{required} is generated but no longer cited by the paper"


def test_the_paper_cites_a_figure_for_each_reviewer_point_that_has_one():
    """The reviewer revision answers five points with a figure each (spread swarm, design map,
    loss margin, batch controller, flooding); the reply cites them by label."""
    cited = _figures_cited_by_the_paper()
    for required in ("fig_spread.png", "fig_design_map.png", "fig_margin.png",
                     "fig_adaptive.png", "fig_flood.png"):
        assert required in cited, f"{required} is no longer cited by the paper"
    # Mohamed's block diagram, redrawn in TikZ with the agreed names (review of 2026-10-27)
    assert "\\input{fig_overview_tikz}" in (REPO / "paper" / "main.tex").read_text()


@pytest.mark.frozen
@pytest.mark.parametrize("generator", GENERATORS)
def test_generator_still_runs_against_the_frozen_data(generator, tmp_path):
    """A generator that no longer runs cannot keep its figure honest."""
    proc = subprocess.run(
        [sys.executable, str(REPO / "analysis" / generator)],
        cwd=REPO, capture_output=True, text=True, timeout=600,
    )
    assert proc.returncode == 0, (
        f"{generator} failed against the current frozen CSVs — a figure in the paper is no longer "
        f"reproducible:\n{proc.stderr[-600:]}"
    )


@pytest.mark.frozen
def test_make_figures_covers_every_generator():
    """⚠️ `make figures` ran only figures_e123 for weeks, which is how three figures went stale."""
    makefile = (REPO / "Makefile").read_text()
    block = makefile.split("figures:", 1)[1].split("\n\n", 1)[0]
    uncovered = [g for g in GENERATORS if g not in block]
    assert not uncovered, (
        f"`make figures` does not run {uncovered} — those figures can drift from the data silently"
    )


def _generator_sources() -> dict[str, str]:
    return {g: (REPO / "analysis" / g).read_text() for g in GENERATORS}


def test_no_generator_hardcodes_a_stale_ns3_version():
    """⚠️ `fig_ns3_bianchi.png` said "NS-3 3.41" while the paper said 3.48 in four places.

    The paper's own Limitations section documents the 3.41->3.48 migration and reports that
    marginal-link figures moved substantially because of it, so the figure was labelling the
    data with the version it was NOT produced under.
    """
    tex = (REPO / "paper" / "main.tex").read_text()
    # "ns-3.48" is the release's own name; "NS-3 3.48" is how the generators label it
    paper_versions = {a or b for a, b in
                      re.findall(r"(?i)\bns-(3\.\d+)|\bns-3[~ ]v?(3\.\d+)", tex)}
    assert paper_versions, "the paper no longer states which ns-3 release produced its results"
    current = max(paper_versions, key=lambda v: tuple(int(x) for x in v.split(".")))
    bad = []
    for name, src in _generator_sources().items():
        for v in set(re.findall(r"NS-3 (\d+\.\d+)", src)):
            if v != current:
                bad.append(f"{name} hardcodes NS-3 {v}; the paper's current version is {current}")
    assert not bad, "\n".join(bad)


def test_no_generator_carries_a_pending_phase_note():
    """⚠️ `fig_e5_codesign.png` footed "energy/power are nominal (pending P7)" long after P7 closed.

    The paper states both power figures are measured on the Pi 4 (decision D8), so the figure
    contradicted the text it sat beside — and understated the work.
    """
    bad = [f"{name}: {m.group(0)!r}"
           for name, src in _generator_sources().items()
           for m in re.finditer(r"pending P\d+|are nominal", src)]
    assert not bad, (
        "figure captions still advertise unfinished phases:\n" + "\n".join(bad)
    )


def test_the_naive_factor_is_derived_not_hardcoded():
    """It read "16x" for weeks after the 30-seed regeneration moved it to 17.3x."""
    src = _generator_sources()["figures_ns3.py"]
    assert not re.search(r"fails, \d+(\.\d+)?x at N=\d+", src), (
        "figures_ns3.py hardcodes the naive-reduction factor again; derive it from the CSV"
    )


def _png_text_keys(path: Path) -> set[str]:
    """Keywords of the text chunks in a PNG file, read from its chunk list."""
    data = path.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n", f"{path.name} is not a PNG file"
    keys, i = set(), 8
    while i < len(data):
        length, kind = struct.unpack(">I4s", data[i:i + 8])
        if kind in (b"tEXt", b"iTXt", b"zTXt"):
            keys.add(data[i + 8:i + 8 + length].split(b"\0", 1)[0].decode("latin-1"))
        i += 12 + length
    return keys


def test_no_figure_embeds_the_plotting_library_version():
    """⚠️ Added 2026-10-08. `figures_e4.py` alone saved without `metadata={"Software": None}`, so
    its file carried "Matplotlib version x.y.z". The first time the gate ran in a second
    environment, with a matplotlib one patch release newer, it rewrote a committed figure whose
    pixels had not changed. The reproduction guide says the figures are byte-stable; a file that
    names the library version cannot be."""
    tagged = sorted(p.name for p in FIGDIR.glob("*.png") if "Software" in _png_text_keys(p))
    assert not tagged, f"figures that embed the plotting library's version: {tagged}"


def _png_width_in(path: Path) -> float:
    """Printed width of a PNG: its pixel width over the density in its pHYs chunk."""
    data = path.read_bytes()
    width = struct.unpack(">I", data[16:20])[0]
    at = data.index(b"pHYs")
    per_metre, _, unit = struct.unpack(">IIB", data[at + 4:at + 13])
    assert unit == 1, f"{path.name} does not state its density in pixels per metre"
    return width / (per_metre * 0.0254)


def test_every_data_figure_the_paper_prints_is_drawn_at_the_paper_width():
    """⚠️ Added 2026-10-27 (review L-34). The paper sets its figures at 4.5 in, so each is drawn
    at that width and 9 pt prints at 9 pt. A tight crop had made them 4.13 to 4.47 in wide:
    scaled up to 4.5 in, their text printed up to 9 % large. The block diagram is drawn
    separately."""
    sys.path.insert(0, str(REPO / "analysis"))
    import figstyle

    data_figures = _figures_cited_by_the_paper() - {"block_diagram.png"}
    assert data_figures
    # pHYs holds whole pixels per metre: 200 dpi is stored as 7874, so 900 px read 4.50001 in
    off = {f: round(_png_width_in(FIGDIR / f), 3) for f in sorted(data_figures)
           if abs(_png_width_in(FIGDIR / f) - figstyle.WIDTH) > 0.005}
    assert not off, f"paper figures not drawn at {figstyle.WIDTH} in: {off}"

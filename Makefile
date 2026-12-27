# Makefile — the ONLY supported entry points (docs/archive/03 §5, CLAUDE.md).
# Real at P0: setup lint test all.  Everything else is a guarded stub that fails loudly
# with the phase that implements it (so `make exp-e1` can never silently "pass").
#
# Interpreter: PYTHON defaults to python3 (env switched to system 3.12 at P0). Override for
# a specific interpreter, e.g.  make setup PYTHON=/usr/bin/python3.12   or  PYTHON=python (CI).

PYTHON ?= python3
VENV   := .venv
BIN    := $(VENV)/bin

.DEFAULT_GOAL := help
.PHONY: help setup lint test verify-frozen all hw-capture hw-reduce \
        bench-micro bench-macro exp-e1 exp-e2 exp-e3 exp-e4 exp-e5 exp-capacity exp-operating-region exp-lora exp-lora-external exp-lora-codesign \
        sim-ns3 sim-ns3-matrix sim-ns3-dcf sim-ns3-delay sim-lora-capacity sim-ns3-sensitivity export-framesizes figures thesis \
        paper paper-tex supplement paper-methods verify-citations px4-logs exp-frames sim-ns3-nmax

help:  ## list the supported targets
	@echo "fanet-authbc — supported targets:"
	@echo "  setup             create .venv (Python >=3.12) + install pinned deps + pre-commit"
	@echo "  lint              ruff check src tests"
	@echo "  test              pytest (unit/property/integration)"
	@echo "  all               lint + test"
	@echo "  bench-micro/-macro [P1]  exp-e1..e3 [P4]  exp-e4 [P5]  exp-e5/sim-ns3 [P6]"
	@echo "  export-framesizes [P3]   figures [P4]   sim-ns3-matrix/-dcf [P6b/P7]"

# ---------------------------------------------------------------------------- real targets
setup:  ## create venv (Python >=3.12) and install pinned deps + pre-commit hooks
	@fstype=$$(df -T . | awk 'NR==2{print $$2}'); \
	  case "$$fstype" in \
	    drvfs|9p|cifs|v9fs|fuseblk) echo "ERROR: repo is on '$$fstype' (Windows/network FS). Move it to the Linux FS under ~/ — /mnt/c breaks NS-3 and is 10-50x slower (docs/06 §1)."; exit 1;; \
	    *) echo "fs check: '$$fstype' OK (Linux FS)";; \
	  esac
	@$(PYTHON) -c 'import sys; raise SystemExit(0 if sys.version_info[:2] >= (3,12) else 1)' \
	  || { echo "ERROR: $(PYTHON) = $$($(PYTHON) -V 2>&1); need Python >=3.12."; \
	       echo "       Retry with:  make setup PYTHON=/usr/bin/python3.12"; exit 1; }
	$(PYTHON) -m venv $(VENV)
	$(BIN)/python -m pip install --upgrade pip
	$(BIN)/python -m pip install -e '.[dev]'
	$(BIN)/pre-commit install
	@echo "setup complete: $$($(BIN)/python -V) in $(VENV)"

lint:  ## ruff check
	$(BIN)/ruff check src tests

typecheck:  ## mypy static type gate (config in pyproject [tool.mypy])
	$(BIN)/mypy

test:  ## run the fast test suite (excludes the slow frozen-reproduction gate)
	$(BIN)/pytest -m "not frozen"

verify-frozen:  ## re-derive every deterministic frozen artifact; fail on staleness (docs/DECISIONS.md)
	$(BIN)/pytest -m frozen -p no:cov -o addopts="-q"

all: lint typecheck test verify-frozen  ## lint + types + fast tests + frozen-reproduction gate

# --------------------------------------------------------------------------- guarded stubs
bench-micro:  ## P1 microbenchmarks -> results/raw/p1_{sizes,crypto}.csv
	$(BIN)/python -m authbc.bench.micro --seed 1 --n 10000
bench-macro:
	@echo "ERROR: 'bench-macro' is implemented in P1 (docs/archive/PLANNING_HISTORY.md)."; exit 1
exp-e1:  ## E1 overhead dominance -> results/raw/e1_dominance.csv
	$(BIN)/python -m authbc.bench.experiments --exp e1
exp-e2:  ## E2 batching cure -> results/raw/e2_batching.csv
	$(BIN)/python -m authbc.bench.experiments --exp e2
exp-e3:  ## E3 loss frontier -> results/raw/e3_loss.csv
	$(BIN)/python -m authbc.bench.experiments --exp e3
exp-e4:  ## P5b E4: Ed25519<->BLS crossover from measured P1 timings -> results/raw/e4_*.csv + figure
	$(BIN)/python experiments/e4/run_e4.py
	$(BIN)/python analysis/figures_e4.py
exp-e5:  ## E5 co-design: optimizer vs baselines -> results/raw/e5_codesign.csv
	$(BIN)/python -m authbc.bench.experiments --exp e5
exp-capacity:  ## (N, Lambda) channel capacity envelope (docs/02 §6b) -> results/raw/capacity_envelope.csv
	$(BIN)/python -m authbc.bench.experiments --exp capacity
exp-operating-region:  ## [B3] (Lambda x D_max) operating region -> results/raw/operating_region.csv
	$(BIN)/python -m authbc.bench.experiments --exp operating-region
exp-lora:  ## LoRa arm feasibility + duty budget (docs/02 §9) -> results/raw/lora_eu868.csv
	$(BIN)/python -m authbc.bench.experiments --exp lora
exp-lora-external:  ## LoRa capacity vs the published Haxhibeqiri et al. 2017 model (A7/F20)
	$(BIN)/python -m authbc.bench.experiments --exp lora-external

exp-lora-codesign:  ## LoRa arm as a joint optimization -> results/raw/lora_codesign.csv
	$(BIN)/python -m authbc.bench.experiments --exp lora-codesign
sim-ns3:  ## [P6] build authbc-sat + 2-node both-modes smoke -> results/raw/ns3_smoke.csv
	PY=$(BIN)/python bash ns3/sim_ns3.sh
sim-lora-capacity:  ## [D2] LoRa multi-node capacity envelope -> results/raw/lora_capacity.csv
	$(BIN)/python ns3/run_lora_capacity.py
sim-lora-phase-artifact:  ## [S8/DirC] regenerate the frozen-phase artifact sweep (F32/F33)
	$(BIN)/python ns3/run_lora_phase_artifact.py --preset aloha
	$(BIN)/python ns3/run_lora_phase_artifact.py --preset eu
paper-methods:  ## build the methodological companion paper -> paper/methods.pdf
	cd paper && pdflatex -interaction=nonstopmode methods.tex >/dev/null \
	  && bibtex methods >/dev/null \
	  && pdflatex -interaction=nonstopmode methods.tex >/dev/null \
	  && pdflatex -interaction=nonstopmode methods.tex >/dev/null && echo 'methods.pdf built'
paper:  ## build the paper and its supplement -> paper/main.pdf, paper/supplement.pdf (numbers.tex and its figures are generated first)
	$(BIN)/python analysis/paper_numbers.py
	$(BIN)/python analysis/figures_envelope_lora.py >/dev/null
	$(BIN)/python analysis/figures_nmax.py >/dev/null
	$(BIN)/python analysis/figures_frames.py >/dev/null
	$(BIN)/python analysis/figures_revision.py >/dev/null
	$(BIN)/python analysis/figures_simplified.py >/dev/null
	$(BIN)/python analysis/figures_hardware.py >/dev/null
	$(MAKE) --no-print-directory paper-tex
paper-tex:  ## typeset paper/main.pdf and paper/supplement.pdf; each reads the other's labels
	cd paper && for t in main supplement; do pdflatex -interaction=nonstopmode $$t.tex >/dev/null; done; \
	  for t in main supplement; do bibtex $$t >/dev/null || exit 1; done; \
	  for i in 1 2 3; do for t in main supplement; do \
	    pdflatex -interaction=nonstopmode $$t.tex >/dev/null || [ $$i -lt 3 ] || exit 1; done; done
	@for t in main supplement; do grep -a 'Output written' paper/$$t.log; done
	@! grep -a -E "(Citation|Reference) .* undefined" paper/main.log paper/supplement.log || { echo 'ERROR: undefined citations or references'; exit 1; }
	@! grep -a "Undefined control sequence" paper/main.log paper/supplement.log || { echo 'ERROR: a macro the paper uses is not in numbers.tex'; exit 1; }
	@! grep -a "multiply defined" paper/main.log paper/supplement.log || { echo 'ERROR: a label is defined twice'; exit 1; }
supplement: paper-tex  ## build paper/supplement.pdf (with the paper: the two share their labels)
exp-frames:  ## [E9-E17] the frame-level experiments -> results/raw/{frame_components,e3_codec_loss,design_ladder,exclusion_matrix,freshness_budget,lora_budget,phy_sweep,energy_table,stream_baselines}.csv
	for e in frame-components e3-codec design-ladder exclusion-matrix freshness-budget lora-budget phy-sweep energy-table stream-baselines; do \
	  $(BIN)/python -m authbc.bench.experiments --exp $$e || exit 1; done
umix:  ## [U-MIX] mixed swarm: predict, and (after the ns-3 runs) score + independent recompute
	$(BIN)/python analysis/umix.py --predict
	@if ls results/raw/umix_mixah25e2.csv >/dev/null 2>&1; then \
	  $(BIN)/python analysis/umix.py --score && python3 -I analysis/independent/umix_recompute.py; fi

ucmp:  ## [U-CMP] comparators: reproduce, predict, and (after prereg-UCMP) score + independent recompute
	$(BIN)/python analysis/ucmp.py --reproduce
	$(BIN)/python analysis/ucmp.py --predict
	@if git rev-parse -q --verify refs/tags/prereg-UCMP >/dev/null; then \
	  $(BIN)/python analysis/ucmp.py --score && python3 -I analysis/independent/ucmp_recompute.py; fi
sim-ns3-nmax:  ## [R7] direct N_max search with a bootstrap interval -> results/raw/ns3_nmax_direct.csv
	$(BIN)/python ns3/run_nmax_direct.py --verify
	$(BIN)/python ns3/run_nmax_direct.py --plan experiments/nmax-direct/plan.txt
verify-citations:  ## [F49] compare every bib entry with its registry record (needs network)
	$(BIN)/python analysis/verify_citations.py
px4-logs:  ## [R8] record sizes on the pinned public PX4 flight logs (needs network) -> results/raw/px4_log_sizes.csv
	$(BIN)/python analysis/px4_log_sizes.py
survey-direction-c:  ## [DirC] replication-reporting sweep -> results/raw/direction_c_survey.csv
	$(BIN)/python analysis/direction_c_survey.py
exp-pqc:  ## [Tier2-6] PQ signature sizes through our byte model -> results/raw/pqc_projection.csv
	$(BIN)/python analysis/pqc_projection.py
exp-ablation:  ## [Tier2-4] factorial ablation: do the four axes couple? -> results/raw/factorial_ablation.csv
	$(BIN)/python analysis/factorial_ablation.py
exp-sensitivity-p:  ## [O2] does the co-design selection depend on p? -> results/raw/sensitivity_p.csv
	$(BIN)/python analysis/sensitivity_p.py
verify-rng-isolation:  ## [F37] assert config axes do not displace sender RNG streams
	$(BIN)/python ns3/verify_rng_isolation.py
sim-lora-mobility:  ## [E20/M2] mobility sweep, both collision matrices -> results/raw/lora_mobility.csv
	$(BIN)/python ns3/run_lora_mobility.py
sim-ns3-delay:  ## [D3] non-saturated delivery-delay sweep -> results/raw/ns3_delay.csv
	$(BIN)/python ns3/run_delay.py
sim-ns3-matrix:  ## [P6b] N x mode x seed saturation matrix -> results/raw/ns3_matrix.csv
	$(BIN)/python ns3/run_matrix.py --seeds 10
sim-ns3-dcf:  ## [P7 F9] measure NS-3's DCF slot statistics -> results/raw/ns3_dcf_residual.csv
	$(BIN)/python ns3/dcf_residual.py --seeds 5
sim-ns3-sensitivity:  ## [P7] deployment-geometry sensitivity -> results/raw/ns3_sensitivity.csv
	$(BIN)/python ns3/sensitivity.py --seeds 3
export-framesizes:  ## P3 SYNC-3: placement×encoding×b frame sizes -> results/raw/framesizes.csv
	$(BIN)/python -m authbc.bench.framesizes
hw-capture:  ## P7b (this host): capture the Arduino INA219 stream -> results/hw/energy/samples-*.csv
	$(BIN)/python hw/ina219_capture.py --port $${PORT:-/dev/ttyACM0}

hw-reduce:  ## P7b (this host): reduce MANIFEST=… SAMPLES=… -> energy/op + CI
	$(BIN)/python hw/ina219_capture.py --reduce "$(MANIFEST)" "$(SAMPLES)"

thesis:  ## build thesis/main.pdf  (see thesis/STATUS.md — this is a DRAFT skeleton)
	$(BIN)/python analysis/paper_numbers.py
	@cp -f results/figures/*.png thesis/ 2>/dev/null || true
	@cp -f paper/refs.bib thesis/refs.bib
	@cp -f paper/numbers.tex thesis/numbers.tex
	@cp -f paper/fig_overview_tikz.tex thesis/fig_overview_tikz.tex
	@sed -e 's/\\begin{figure}\[t\]/\\begin{figure}[h]/' -e 's/\\label{fig:system}/\\label{fig:frame}/' \
	  paper/fig_system.tex > thesis/fig_frame.tex
	cd thesis && pdflatex -interaction=nonstopmode main.tex >/dev/null \
	  && bibtex main >/dev/null \
	  && pdflatex -interaction=nonstopmode main.tex >/dev/null \
	  && pdflatex -interaction=nonstopmode main.tex >/dev/null
	@echo "built thesis/main.pdf (DRAFT)"
	@echo "DRAFT: $$(grep -ho '\\needswork{' thesis/*.tex | wc -l) places only the candidate can complete; read thesis/STATUS.md before showing this to anyone"

figures:  ## regenerate figures from frozen results/raw and presentation datasets
	$(BIN)/python analysis/figures_e123.py
	$(BIN)/python analysis/figures_e4.py
	$(BIN)/python analysis/figures_e5.py
	$(BIN)/python analysis/figures_envelope_lora.py
	$(BIN)/python analysis/figures_ns3.py
	$(BIN)/python analysis/figures_nmax.py
	$(BIN)/python analysis/figures_frames.py
	$(BIN)/python analysis/figures_revision.py
	$(BIN)/python analysis/figures_hw_simulation.py
	$(BIN)/python analysis/figures_simplified.py
	$(BIN)/python analysis/figures_hardware.py

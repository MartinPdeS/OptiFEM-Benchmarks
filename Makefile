PYTHON ?= python
# Each refinement runs in a fresh process. Reuse font discovery across them.
export MPLCONFIGDIR ?= $(CURDIR)/build/matplotlib
.PHONY: check benchmark full qualify
check:
	$(PYTHON) -m ruff check optifem_benchmarks tests tools external
	$(PYTHON) -m ruff format --check optifem_benchmarks tests tools external
	$(PYTHON) -m pytest -q
benchmark:
	$(PYTHON) -m optifem_benchmarks
full:
	$(PYTHON) -m optifem_benchmarks --all

qualify:
	$(PYTHON) -m tools.qualify build/report/report.json

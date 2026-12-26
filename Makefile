PYTHON ?= python
.PHONY: check benchmark full
check:
	$(PYTHON) -m ruff check optifem_benchmarks tests tools external
	$(PYTHON) -m ruff format --check optifem_benchmarks tests tools external
	$(PYTHON) -m pytest -q
benchmark:
	$(PYTHON) -m optifem_benchmarks
full:
	$(PYTHON) -m optifem_benchmarks --all

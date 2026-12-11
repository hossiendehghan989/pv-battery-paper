PYTHON ?= python3

.PHONY: test test-baseline test-mpc audit smoke

test: test-baseline test-mpc

test-baseline:
	@tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; $(PYTHON) code/verify_baseline.py --out "$$tmp/baseline_metrics.json"

test-mpc:
	@tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; cd code && $(PYTHON) -m pytest -q test_dispatch_mpc.py --junitxml="$$tmp/results_mpc_tests.xml"

audit:
	@tmp=$$(mktemp -d); trap 'rm -rf "$$tmp"' EXIT; $(PYTHON) code/verify_baseline.py --out "$$tmp/baseline_metrics.json"; cd code && $(PYTHON) -m pytest -q test_dispatch_mpc.py --junitxml="$$tmp/results_mpc_tests.xml"

smoke: audit
	@echo "v5 smoke passed: baseline artifacts and MPC core verified."

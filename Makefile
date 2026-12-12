PYTHON ?= python3
VENV ?= .venv-clean
.DEFAULT_GOAL := all

.PHONY: all clean-env install-locked test test-ablation smoke v3-smoke v3-tiebreak v3-price-sensitivity v3-multisite ablation audit fetch-external step2-zip review-test review-audit
.PHONY: step2b step2b-test step2b-zip step2b-report step2c-addendum step3 step3-zip step3b step3b-zip
.PHONY: paper-export paper-export-check

step2b:
	OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 MKL_NUM_THREADS=1 $(PYTHON) -u src/step2b_run.py --workers $${STEP2B_WORKERS:-3}
step2b-test:
	$(PYTHON) -m pytest -q tests --junitxml=results/step2b/tests.xml
step2b-report:
	$(PYTHON) src/step2b_report.py
step2c-addendum:
	$(PYTHON) src/step2c_addendum.py
step2b-zip:
	$(PYTHON) src/v4_package_zip.py --output ../solar_battery_project_v4_step2b.zip

step3:
	$(PYTHON) src/step3_external_site_years.py

step3-zip:
	$(PYTHON) src/v4_package_zip.py --output ../solar_battery_project_v4_step3.zip

# STEP 3b re-validates the already downloaded, checksum-verified external
# evidence. It never fills the 2017 OPSD price gap or runs battery modeling.
step3b:
	$(PYTHON) src/step3b_finalize.py

step3b-zip:
	$(PYTHON) src/v4_package_zip.py --output ../solar_battery_project_v4_step3b.zip

all:
	@set -eu; \
	  log=results/v2_clean_run_log.txt; \
	  date -u '+started_utc=%Y-%m-%dT%H:%M:%SZ' > $$log; \
	  setup_start=$$(date +%s); \
	  rm -rf $(VENV); \
	  python3 -m venv $(VENV); \
	  $(VENV)/bin/python -m pip install --upgrade pip >> $$log 2>&1; \
	  $(VENV)/bin/python -m pip install -r requirements.lock.txt >> $$log 2>&1; \
	  setup_end=$$(date +%s); echo "environment_setup_wall_seconds=$$((setup_end-setup_start))" >> $$log; \
	  { $(VENV)/bin/python --version; $(VENV)/bin/python -m pip --version; $(VENV)/bin/python -m pip freeze; } >> $$log 2>&1; \
	  test_start=$$(date +%s); \
	  $(MAKE) test smoke v3-smoke PYTHON=$(VENV)/bin/python >> $$log 2>&1; \
	  test_end=$$(date +%s); echo "tests_and_smoke_wall_seconds=$$((test_end-test_start))" >> $$log; \
	  date -u '+finished_utc=%Y-%m-%dT%H:%M:%SZ' >> $$log

clean-env:
	@python3 -m venv $(VENV)
	@$(VENV)/bin/python -m pip install --upgrade pip
	@$(VENV)/bin/python -m pip install -r requirements.lock.txt

install-locked:
	$(PYTHON) -m pip install -r requirements.lock.txt

test:
	$(PYTHON) -m pytest -q tests

# Review-only targets: write solely under results/revision and never invoke a
# forecasting, optimization, external-fetch, or historical smoke pipeline.
review-test:
	@mkdir -p results/revision
	@bash -o pipefail -c 'set -e; { echo "run_started_utc=$$(date -u "+%Y-%m-%dT%H:%M:%SZ")"; $(PYTHON) --version; $(PYTHON) -m pip --version; $(PYTHON) -m pytest -q tests --junitxml=results/revision/full_tests.xml; echo "run_finished_utc=$$(date -u "+%Y-%m-%dT%H:%M:%SZ")"; } 2>&1 | tee results/revision/full_tests.log'

review-audit: review-test
	@$(PYTHON) -c "import compileall, pathlib, sys; ok=compileall.compile_dir('src', quiet=1) and compileall.compile_dir('tests', quiet=1); print('compileall=passed' if ok else 'compileall=failed'); sys.exit(0 if ok else 1)"
	@$(PYTHON) -c "import xml.etree.ElementTree as E; r=E.parse('results/revision/full_tests.xml').getroot(); s=list(r)[0] if r.tag == 'testsuites' and len(r) else r; print('junit_tests=%s failures=%s errors=%s skipped=%s' % tuple(s.attrib.get(k, '0') for k in ('tests','failures','errors','skipped'))); assert all(s.attrib.get(k, '0') == '0' for k in ('failures','errors','skipped'))"

# Build and validate manuscript exports; the check-only target never replaces files.
paper-export-check:
	$(PYTHON) tools/export_manuscript.py --check-only

paper-export:
	$(PYTHON) tools/export_manuscript.py

fetch-external:
	$(PYTHON) src/v4_fetch_external.py

step2-zip:
	$(PYTHON) src/v4_package_zip.py --output ../solar_battery_project_v4_step2.zip

test-ablation:
	$(PYTHON) -m pytest -q tests/test_information_value_ablation.py tests/test_final_ablation.py

smoke:
	$(PYTHON) src/smoke_ablation.py

v3-smoke:
	$(PYTHON) -c "import sys; sys.path.insert(0,'src'); import v3_tiebreak as t; assert len(t.variants()) >= 18"
	$(PYTHON) src/v3_probabilistic.py >/dev/null

v3-tiebreak:
	$(PYTHON) src/v3_tiebreak.py --workers $${V3_WORKERS:-$$(nproc)}

v3-price-sensitivity:
	$(PYTHON) src/v3_price_sensitivity.py

v3-multisite:
	@echo "External-data gate is documented in results/v3_multisite/v3_multisite_gate_report.md"

# Full write-once pipeline requires its historical audit inputs and a fresh copy.
ablation: audit
	$(PYTHON) src/run_final_ablation.py
	$(PYTHON) src/update_ablation_docs.py
	$(PYTHON) -m pytest -q tests/test_information_value_ablation.py tests/test_final_ablation.py

audit:
	$(PYTHON) src/audit_reference_gap.py

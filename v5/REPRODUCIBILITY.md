# Reproducibility record

## Completed runs

The parent repository was rebuilt in `v5/.venv` from its supplied `requirements.lock.txt`. The complete historical test suite ran without writing to historical `results/`: 474 tests passed, with zero failures/errors/skips. `code/verify_baseline.py` then read the frozen forecast export and 18 historical LP trajectories, writing only to `v5/baseline/`. After Reviewer-2 remediation, `code/test_dispatch_mpc.py` ran 5/5 passing synthetic tests for the new v5 MILP core. The current v5 runtime is frozen in `requirements-v5.lock.txt`, including `pvlib==0.16.1`.

## Commands

From the parent project root, use the v5 Python environment:

```bash
tmp=$(mktemp -d)
v5/.venv/bin/python v5/code/verify_baseline.py --out "$tmp/baseline_metrics.json"
cd v5/code && ../.venv/bin/python -m pytest -q test_dispatch_mpc.py
../.venv/bin/python render_site_gate_heatmap.py
```

Or from `v5/`:

```bash
make PYTHON=.venv/bin/python audit
```

The first two commands require the parent project’s `data/` and `results/` folders because they intentionally verify historical inputs. The heatmap command requires `external_research/site_gate_research_matrix.csv`. Use the explicit temporary output path for a non-mutating baseline verification; `make audit` uses a temporary directory automatically.

## Controlled boundaries

No v5 command downloads an external candidate data archive, refits an external forecast, produces empirical controller results, or modifies the parent project’s historical files. The included virtual environment is excluded from release archives; rebuild it from the lockfile. Any future data download must occur outside the release archive unless its licence permits redistribution.

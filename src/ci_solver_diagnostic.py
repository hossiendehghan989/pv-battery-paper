#!/usr/bin/env python3
"""Print SciPy/HiGHS diagnostics without changing model outputs or solver settings.

The CI workflow runs this only after the test-and-smoke step fails. ``disp=True``
is added to in-memory option copies solely to expose the native HiGHS transcript;
no tolerance, objective, constraint, or scientific output is changed or written.
"""
from __future__ import annotations

from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
import platform
import sys
import warnings

import numpy as np
import scipy
from scipy.optimize import linprog

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import revision_receding_horizon_lexicographic_v2 as v2  # noqa: E402


def _version(distribution: str) -> str:
    try:
        return version(distribution)
    except PackageNotFoundError:
        return "not installed"


def _direct_solve(label: str, options: dict[str, object]) -> None:
    print(f"\n--- {label} ---", flush=True)
    print(f"options={options!r}", flush=True)
    with warnings.catch_warnings(record=True) as captured:
        warnings.simplefilter("always")
        try:
            result = linprog(
                np.array([0.0, 1.0]),
                A_eq=np.array([[1.0, 1.0]]),
                b_eq=np.array([1.0]),
                bounds=[(0.0, 1.0), (0.0, 1.0)],
                method="highs",
                options=options,
            )
        except Exception as exc:  # diagnostic must not mask the original CI failure
            print(f"raised={type(exc).__name__}: {exc}", flush=True)
        else:
            print(
                f"success={result.success} status={result.status} "
                f"message={result.message!r} fun={result.fun!r}",
                flush=True,
            )
        for item in captured:
            print(f"warning={item.category.__name__}: {item.message}", flush=True)


def main() -> int:
    print(f"python={sys.version}", flush=True)
    print(f"platform={platform.platform()} machine={platform.machine()}", flush=True)
    print(
        "versions="
        f"numpy:{_version('numpy')} pandas:{_version('pandas')} "
        f"scipy:{scipy.__version__} highspy-dist:{_version('highspy')}",
        flush=True,
    )
    print(f"v2_solver_options={v2.SOLVER_OPTIONS!r}", flush=True)

    _direct_solve("SciPy defaults", {"disp": True})
    _direct_solve(
        "project v2 options",
        {**v2.SOLVER_OPTIONS, "disp": True},
    )
    _direct_solve(
        "legacy smoke options",
        {"threads": 1, "random_seed": v2.SEED, "disp": True},
    )

    print("\n--- exact v2 lexicographic wrapper ---", flush=True)
    original_options = dict(v2.SOLVER_OPTIONS)
    try:
        v2.SOLVER_OPTIONS["disp"] = True
        result, detail = v2.lexicographic_lp(
            np.array([0.0, 1.0]),
            A_eq=np.array([[1.0, 1.0]]),
            b_eq=np.array([1.0]),
            bounds=[(0.0, 1.0), (0.0, 1.0)],
            first_charge_index=0,
            first_discharge_index=1,
        )
        print(
            f"success=True objective={result.fun!r} "
            f"primary_gap_eur={detail['primary_gap_eur']!r}",
            flush=True,
        )
    except Exception as exc:  # report, but preserve the test step's failure status
        print(f"raised={type(exc).__name__}: {exc}", flush=True)
    finally:
        v2.SOLVER_OPTIONS.clear()
        v2.SOLVER_OPTIONS.update(original_options)

    print("diagnostic complete; no artifacts written", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

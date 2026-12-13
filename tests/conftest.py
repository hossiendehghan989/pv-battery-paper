"""Initialize the process-global HiGHS scheduler consistently for pytest."""
from __future__ import annotations

import warnings

import numpy as np
from scipy.optimize import OptimizeWarning, linprog


def pytest_sessionstart(session) -> None:
    """Use the same one-thread HiGHS setting as the versioned battery solvers.

    SciPy's bundled HiGHS scheduler is process-global: after a first solve
    initializes it with the default thread count, a later ``threads=1`` option
    can fail with ``HiGHS Status 0: Not Set``. Tests exercise both default
    SciPy calls and repository solvers that explicitly request one thread, so
    initialize once before any test executes rather than letting test order
    choose the scheduler configuration. This hook affects pytest only.
    """
    del session
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", OptimizeWarning)
        result = linprog(
            np.array([0.0]),
            bounds=[(0.0, None)],
            method="highs",
            options={"threads": 1},
        )
    if not result.success:
        raise RuntimeError(
            "Could not initialize the pytest HiGHS scheduler at one thread: "
            f"{result.message}"
        )

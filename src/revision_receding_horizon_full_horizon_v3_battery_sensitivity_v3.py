#!/usr/bin/env python3
"""Conditional battery-parameter sensitivity for full-horizon receding-horizon v3.

This runner re-optimizes the nine declared non-reference cases from the v2
parameter grid under the frozen v3 forecast/data contract. It does not refit
forecasts or alter the reference v3 artifacts. Full runs are deliberately
explicit: first run --preflight-only and --smoke, then --run-full. A completed
case is published as an atomic directory and recorded in a separate checkpoint
under a new, versioned output namespace. Resume only with --resume.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import shutil
import sys
import tempfile
import time
from typing import Any, Iterator
import warnings

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import revision_battery_parameter_sensitivity as parameter_grid  # noqa: E402
import revision_receding_horizon_full_horizon_v3 as v3  # noqa: E402

OUT = ROOT / "results" / "revision" / "receding_horizon_full_horizon_v3_battery_sensitivity_v3"
CASES_DIR = OUT / "cases"
CHECKPOINT = OUT / "checkpoint.json"
V2_SENSITIVITY_OUT = ROOT / "results" / "revision" / "receding_horizon_full_horizon_v3_battery_sensitivity_v2"
V2_SENSITIVITY_CHECKPOINT = V2_SENSITIVITY_OUT / "checkpoint.json"
V2_SENSITIVITY_RUNNER = SRC / "revision_receding_horizon_full_horizon_v3_battery_sensitivity_v2.py"
BASELINE_MANIFEST = v3.OUT / "manifest.json"
BASELINE_HOURLY = v3.OUT / "receding_horizon_hourly.csv"
BASELINE_SUMMARY = v3.OUT / "receding_horizon_summary.csv"
BASELINE_BOOTSTRAP = v3.OUT / "receding_horizon_bootstrap.csv"
BASELINE_DESIGN = v3.OUT / "design.md"
GRID_MANIFEST = ROOT / "results" / "revision" / "battery_parameter_sensitivity_v2_manifest.json"
SCHEMA_VERSION = "v3_battery_sensitivity_checkpoint_v3"
BASELINE_MANIFEST_SHA256 = "15e7abb3646191ce2e39818ba5afcd6a7a23673722e804c672a5c82f401cd2b3"
MIN_FREE_BYTES = 200 * 1024 * 1024
PER_CASE_DISK_MULTIPLIER = 2.0
FINAL_OUTPUT_OVERHEAD_BYTES = 16 * 1024 * 1024
SUMMARY_TOLERANCE = 1e-5

ESTIMANDS = {
    "policy_cost_change": "For each non-reference case and each of the nine policies, total daily modeled cost in that case minus the same policy's reference-case cost.",
    "policy_contrast_change": "For each non-reference case and each of the 11 v3 policy contrasts, the case's daily cost contrast minus that contrast in the reference case (difference-in-differences).",
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _native(value: Any) -> Any:
    if isinstance(value, dict):
        return {str(key): _native(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [_native(item) for item in value]
    if isinstance(value, np.generic):
        return _native(value.item())
    if isinstance(value, Path):
        return value.as_posix()
    if value is None or isinstance(value, (str, bool, int, float)):
        if isinstance(value, float) and not math.isfinite(value):
            raise ValueError("non-finite value cannot enter a sensitivity artifact")
        return value
    return str(value)


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(_native(value), sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _canonical_sha256(value: Any) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _atomic_write_json(path: Path, value: Any) -> None:
    """Write JSON by fsync + same-directory replace, preserving old state on failure."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.tmp.{os.getpid()}.{time.time_ns()}")
    try:
        with temp.open("x", encoding="utf-8") as handle:
            json.dump(_native(value), handle, indent=2, sort_keys=True, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temp, path)
        directory_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        temp.unlink(missing_ok=True)


def _parameter_cases() -> list[dict[str, Any]]:
    cases = parameter_grid.parameter_cases()
    if not cases or cases[0].get("case_id") != "baseline":
        raise RuntimeError("the declared parameter grid has no first-position reference case")
    if len(cases) != 10 or len({case["case_id"] for case in cases}) != len(cases):
        raise RuntimeError("unexpected or duplicate parameter-grid cases")
    return cases


def _grid_contract() -> dict[str, Any]:
    cases = _parameter_cases()
    if not GRID_MANIFEST.is_file():
        raise FileNotFoundError(f"missing committed parameter-grid manifest: {GRID_MANIFEST}")
    manifest = json.loads(GRID_MANIFEST.read_text(encoding="utf-8"))
    source_path = Path(parameter_grid.__file__).resolve()
    if sha256(source_path) != manifest.get("source_code_sha256"):
        raise RuntimeError("v2 parameter-grid source no longer matches its committed manifest")
    if cases != manifest.get("cases"):
        raise RuntimeError("current parameter-grid cases differ from their committed manifest")
    for relative, metadata in manifest.get("outputs", {}).items():
        path = ROOT / relative
        if not path.is_file() or sha256(path) != metadata.get("sha256"):
            raise RuntimeError(f"v2 parameter-grid output hash mismatch: {relative}")
    return {
        "cases": cases,
        "manifest_sha256": sha256(GRID_MANIFEST),
        "source_sha256": sha256(source_path),
        "manifest": manifest,
    }


def _baseline_input_paths(forecast_manifest: dict[str, Any]) -> dict[str, Path]:
    paths = {
        "cleaned_input": ROOT / "data" / "cleaned_2023_hourly.csv",
        "forecast_manifest": v3.FORECAST_MANIFEST,
        "selected_horizon_export": v3.SELECTED_EXPORT,
        "uncertainty_loader": SRC / "revision_full_horizon_uncertainty.py",
        "lexicographic_solver": Path(v3.solver.__file__).resolve(),
        "legacy_physics_and_executor": SRC / "revision_receding_horizon.py",
        "experiment_script": Path(v3.__file__).resolve(),
    }
    for variable in v3.VARIABLES:
        relative = forecast_manifest["forecast_arrays"][variable]["path"]
        paths[f"forecast_{variable}"] = ROOT / relative
    return paths


def _protected_snapshot() -> dict[str, str | None]:
    """Hash v3-protected paths plus the baseline and v2 sensitivity evidence."""
    snapshot = dict(v3._protected_hashes())
    extras = {
        BASELINE_MANIFEST,
        BASELINE_HOURLY,
        BASELINE_SUMMARY,
        BASELINE_BOOTSTRAP,
        BASELINE_DESIGN,
        V2_SENSITIVITY_CHECKPOINT,
        V2_SENSITIVITY_RUNNER,
        GRID_MANIFEST,
        Path(parameter_grid.__file__).resolve(),
        Path(__file__).resolve(),
        *parameter_grid.OUTPUTS.values(),
        parameter_grid.CHECKPOINT,
    }
    if V2_SENSITIVITY_OUT.is_dir():
        extras.update(path for path in V2_SENSITIVITY_OUT.glob("cases/*/*") if path.is_file())
    for path in extras:
        path = Path(path)
        relative = path.relative_to(ROOT).as_posix()
        snapshot[relative] = sha256(path) if path.is_file() else None
    return dict(sorted(snapshot.items()))


def _verify_protected_snapshot(expected: dict[str, str | None], stage: str) -> None:
    actual = _protected_snapshot()
    changed = [path for path, digest in expected.items() if actual.get(path) != digest]
    if changed or set(actual) != set(expected):
        raise AssertionError(f"protected evidence changed during {stage}: {changed or 'protected path set changed'}")


@contextmanager
def _override_solver_parameters(case: dict[str, Any]) -> Iterator[None]:
    """Apply one case to the v3 solver and restore solver/legacy globals always."""
    capacity = float(case["capacity_kwh"])
    updates = {
        "CAP": capacity,
        "PMAX": float(case["power_kw"]),
        "ETA": float(case["eta_charge"]),
        "S_MIN": capacity * float(case["soc_min_fraction"]),
        "S_MAX": capacity * float(case["soc_max_fraction"]),
        "SOC0": capacity * float(case["initial_soc_fraction"]),
        "LAMBDA": float(case["lambda_eur_per_kwh"]),
    }
    solver = v3.solver
    legacy = getattr(solver, "_legacy", None)
    modules = [module for module in (solver, legacy) if module is not None]
    saved = [{key: getattr(module, key) for key in updates if hasattr(module, key)} for module in modules]
    try:
        for key, value in updates.items():
            setattr(solver, key, value)
        yield
    finally:
        for module, original in zip(modules, saved):
            for key, value in original.items():
                setattr(module, key, value)


@contextmanager
def _zero_throughput_charge_shortcut() -> Iterator[dict[str, int]]:
    """Omit stage 3 only when stage 2 already proves its global charge minimum.

    With nonnegative objective coefficients and variable lower bounds, exact
    zero first-step throughput implies exact zero first-step charge. The stage-2
    point is then feasible for the stage-3 throughput band and attains the
    tertiary objective's global lower bound of zero. This wrapper is used only
    for alternate cases; the baseline replay uses the unmodified v3 solver.
    """
    solver = v3.solver
    original = solver._solve_lp
    state: dict[str, Any] = {}
    stats = {
        "zero_throughput_charge_ordering_shortcuts": 0,
        "charge_ordering_no_presolve_retries": 0,
    }

    def solve_lp(objective: Any, *, A_ub: Any, b_ub: Any, A_eq: Any,
                 b_eq: Any, bounds: Any, stage: str) -> Any:
        if stage == "primary":
            state.clear()
        if stage == "first-action-throughput":
            result = original(
                objective, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq,
                b_eq=b_eq, bounds=bounds, stage=stage,
            )
            state["stage2_result"] = result
            state["throughput_objective"] = np.asarray(objective, dtype=float).reshape(-1).copy()
            return result
        if stage == "charge-ordering" and "stage2_result" in state:
            stage2 = state["stage2_result"]
            throughput_objective = state["throughput_objective"]
            charge_objective = np.asarray(objective, dtype=float).reshape(-1)
            charge_indices = np.flatnonzero(charge_objective)
            if getattr(stage2, "success", False) and len(charge_indices) == 1:
                charge_index = int(charge_indices[0])
                lower_bound = bounds[charge_index][0]
                stage2_x = np.asarray(stage2.x, dtype=float).reshape(-1)
                throughput = float(throughput_objective @ stage2_x)
                charge = float(charge_objective @ stage2_x)
                if (
                    lower_bound is not None
                    and float(lower_bound) == 0.0
                    and float(charge_objective[charge_index]) > 0.0
                    and float(throughput_objective[charge_index]) > 0.0
                    and np.all(charge_objective >= 0.0)
                    and np.all(throughput_objective >= 0.0)
                    and all(bound[0] is not None and float(bound[0]) >= 0.0 for bound in bounds)
                    and throughput == 0.0
                    and charge == 0.0
                    and float(stage2.fun) == 0.0
                ):
                    stats["zero_throughput_charge_ordering_shortcuts"] += 1
                    return stage2
        try:
            return original(
                objective, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq,
                b_eq=b_eq, bounds=bounds, stage=stage,
            )
        except RuntimeError as exc:
            if stage != "charge-ordering" or (
                "model_status is Unknown; primal_status is Infeasible" not in str(exc)
            ):
                raise
            retry_options = {**solver.SOLVER_OPTIONS, "presolve": False}
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore", solver.OptimizeWarning)
                    result = solver.linprog(
                        objective, A_ub=A_ub, b_ub=b_ub, A_eq=A_eq,
                        b_eq=b_eq, bounds=bounds, method="highs",
                        options=retry_options,
                    )
            except Exception as retry_exc:
                raise RuntimeError(
                    f"charge-ordering status-15 retry raised {type(retry_exc).__name__}: {retry_exc}"
                ) from exc
            if not result.success:
                raise RuntimeError(
                    f"charge-ordering status-15 retry failed: {result.message}"
                ) from exc
            if not np.isfinite(result.fun) or not np.isfinite(result.x).all():
                raise RuntimeError("charge-ordering status-15 retry returned non-finite values") from exc
            stats["charge_ordering_no_presolve_retries"] += 1
            return result

    solver._solve_lp = solve_lp
    try:
        yield stats
    finally:
        solver._solve_lp = original


def _assert_summary_matches(roundtrip: pd.DataFrame, expected: pd.DataFrame) -> None:
    if list(roundtrip["policy"].astype(str)) != list(v3.POLICIES):
        raise AssertionError("summary readback has missing, duplicate, or reordered policies")
    if list(expected["policy"].astype(str)) != list(v3.POLICIES):
        raise AssertionError("simulation summary has missing, duplicate, or reordered policies")
    numeric = [
        column for column in expected.columns
        if column != "policy" and pd.api.types.is_numeric_dtype(expected[column])
    ]
    for column in numeric:
        np.testing.assert_allclose(
            roundtrip[column].to_numpy(dtype=float),
            expected[column].to_numpy(dtype=float),
            rtol=0.0,
            atol=SUMMARY_TOLERANCE,
            err_msg=f"summary CSV readback differs in {column}",
        )


def _validate_case_result(result: dict[str, Any], case: dict[str, Any], *, full_panel: bool) -> None:
    hourly = result["hourly"]
    v3._validate_hourly(hourly, full_panel=full_panel)
    if list(result["summary"]["policy"].astype(str)) != list(v3.POLICIES):
        raise AssertionError("simulation did not return all nine v3 policies exactly once")
    if full_panel:
        if len(hourly) != v3.N_HOURS or len(hourly) != 8_568:
            raise AssertionError("sensitivity case did not use the 8,568-hour v3 panel")
        if result["bootstrap"] is None or len(result["bootstrap"]) != len(v3.CONTRASTS) * len(v3.BLOCK_DAYS):
            raise AssertionError("full sensitivity case lacks all v3 paired policy contrasts")
        boot = result["bootstrap"]
        if boot.duplicated(["policy_a", "policy_b", "block_days"]).any():
            raise AssertionError("case bootstrap contains duplicate contrast/block keys")
        expected_plans = v3.N_HOURS * (len(v3.POLICIES) - 1)
        diagnostics = result["solver_diagnostics"]
        if diagnostics.get("lp_plans") != expected_plans:
            raise AssertionError(f"unexpected LP-plan count: {diagnostics.get('lp_plans')} != {expected_plans}")
        if diagnostics.get("max_nonanticipativity_action_gap_kw", math.inf) > v3.solver.ACTION_TOL_KW:
            raise AssertionError("case failed scenario first-action non-anticipativity tolerance")
        allowed_gap = (
            float(diagnostics.get("max_primary_tolerance_eur", math.inf))
            + float(v3.solver.PRIMARY_GAP_CHECK_EUR)
            + 1e-12
        )
        if diagnostics.get("max_primary_objective_gap_eur", math.inf) > allowed_gap:
            raise AssertionError("case failed the declared lexicographic objective-gap tolerance")
    elif result["bootstrap"] is not None:
        raise AssertionError("bounded smoke unexpectedly returned full-panel bootstrap output")


def _verify_full_baseline_replay(*, progress: bool) -> dict[str, Any]:
    """Replay all 8,568 reference hours and compare to committed v3 artifacts."""
    manifest, reference_hourly, expected_inputs = _baseline_contract()
    reference_case = _parameter_cases()[0]
    started = time.monotonic()
    with _override_solver_parameters(reference_case):
        result = v3.simulate(progress=progress)
        _validate_case_result(result, reference_case, full_panel=True)
    if result["input_hashes"] != expected_inputs:
        raise AssertionError("full reference replay used different frozen input hashes")
    if result["forecast_versions"] != manifest["forecast_alignment"]["forecast_versions_by_variable"]:
        raise AssertionError("full reference replay forecast versions differ from committed v3")
    replay_hourly = result["hourly"].reset_index(drop=True)
    reference_hourly = reference_hourly.reset_index(drop=True)
    if not pd.to_datetime(replay_hourly.timestamp).equals(pd.to_datetime(reference_hourly.timestamp)):
        raise AssertionError("full reference replay timestamps differ from committed v3")
    input_maxima: dict[str, float] = {}
    for column in ("pv", "load", "price"):
        input_maxima[f"{column}_input"] = float(np.max(np.abs(
            replay_hourly[column].to_numpy(float) - reference_hourly[column].to_numpy(float)
        )))
    version_columns = ("forecast_version_pv", "forecast_version_load", "forecast_version_price")
    for column in version_columns:
        if not np.array_equal(replay_hourly[column].to_numpy(), reference_hourly[column].to_numpy()):
            raise AssertionError(f"full reference replay per-hour forecast versions differ: {column}")
    max_action_kw = 0.0
    for policy in v3.POLICIES:
        for suffix in ("c", "d", "g", "q"):
            delta = float(np.max(np.abs(replay_hourly[f"{policy}_{suffix}"].to_numpy(float) - reference_hourly[f"{policy}_{suffix}"].to_numpy(float))))
            max_action_kw = max(max_action_kw, delta)
    maxima: dict[str, float] = {**input_maxima, "action_kw": max_action_kw}
    for suffix, label in (("soc", "soc_kwh"), ("resid", "balance_residual_kwh"), ("cost", "hourly_cost_eur")):
        delta = max(
            float(np.max(np.abs(replay_hourly[f"{policy}_{suffix}"].to_numpy(float) - reference_hourly[f"{policy}_{suffix}"].to_numpy(float))))
            for policy in v3.POLICIES
        )
        maxima[label] = delta
    if max(maxima.values()) > 1e-6:
        raise AssertionError(f"full reference replay differs from committed trajectories: {maxima}")
    saved_summary = pd.read_csv(BASELINE_SUMMARY)
    _assert_summary_matches(saved_summary, result["summary"])
    saved_bootstrap = pd.read_csv(BASELINE_BOOTSTRAP)
    replay_bootstrap = result["bootstrap"]
    key = ["policy_a", "policy_b", "block_days"]
    joined = replay_bootstrap.merge(saved_bootstrap, on=key, suffixes=("_new", "_saved"), validate="one_to_one")
    if len(joined) != len(v3.CONTRASTS) * len(v3.BLOCK_DAYS):
        raise AssertionError("full reference replay bootstrap keys differ from the committed v3 outputs")
    bootstrap_columns = (
        "point_total_difference_eur", "pointwise_percentile_95_lower_eur",
        "pointwise_percentile_95_upper_eur", "max_t_simultaneous_95_lower_eur",
        "max_t_simultaneous_95_upper_eur", "bootstrap_standard_error_eur",
        "max_t_critical_95",
    )
    max_bootstrap_difference = 0.0
    for column in bootstrap_columns:
        delta = float(np.max(np.abs(joined[f"{column}_new"].to_numpy(float) - joined[f"{column}_saved"].to_numpy(float))))
        max_bootstrap_difference = max(max_bootstrap_difference, delta)
    if max_bootstrap_difference > 1e-6:
        raise AssertionError(f"full reference replay bootstrap differs by {max_bootstrap_difference}")
    return {
        "passed": True,
        "reference_manifest_sha256": sha256(BASELINE_MANIFEST),
        "input_hashes_match": True,
        "hours": len(replay_hourly),
        "policies": len(v3.POLICIES),
        "lp_plans": result["solver_diagnostics"]["lp_plans"],
        "max_abs_differences": maxima,
        "max_abs_bootstrap_difference": max_bootstrap_difference,
        "elapsed_seconds": round(time.monotonic() - started, 3),
        "tolerance": 1e-6,
    }


def _baseline_contract() -> tuple[dict[str, Any], pd.DataFrame, dict[str, str]]:
    if not BASELINE_MANIFEST.is_file() or sha256(BASELINE_MANIFEST) != BASELINE_MANIFEST_SHA256:
        raise RuntimeError("committed v3 reference manifest is missing or differs from the pinned baseline")
    manifest = json.loads(BASELINE_MANIFEST.read_text(encoding="utf-8"))
    if manifest.get("version") != "receding_horizon_full_horizon_v3":
        raise RuntimeError("unexpected v3 baseline manifest version")
    if int(manifest.get("panel", {}).get("hours", 0)) != 8_568:
        raise RuntimeError("unexpected v3 reference panel length")
    if manifest.get("policies") != list(v3.POLICIES):
        raise RuntimeError("v3 reference policy list differs from the runner")
    if manifest.get("contrasts") != [f"{a}_minus_{b}" for a, b in v3.CONTRASTS]:
        raise RuntimeError("v3 reference contrast list differs from the runner")
    forecast_manifest = json.loads(v3.FORECAST_MANIFEST.read_text(encoding="utf-8"))
    expected_inputs = manifest.get("input_sha256", {})
    paths = _baseline_input_paths(forecast_manifest)
    if set(paths) != set(expected_inputs):
        raise RuntimeError("v3 input-hash manifest has an unexpected key set")
    for key, path in paths.items():
        if not path.is_file() or sha256(path) != expected_inputs[key]:
            raise RuntimeError(f"frozen v3 input hash mismatch: {key}")
    actual_v3_hashes = v3._input_hashes(
        forecast_manifest,
        expected_inputs["cleaned_input"],
        expected_inputs["selected_horizon_export"],
    )
    if actual_v3_hashes != expected_inputs:
        raise RuntimeError("v3 input hash reconstruction differs from its baseline manifest")
    for filename, metadata in manifest.get("outputs", {}).items():
        path = v3.OUT / filename
        if not path.is_file() or sha256(path) != metadata.get("sha256") or path.stat().st_size != int(metadata.get("bytes", -1)):
            raise RuntimeError(f"v3 baseline output hash/size mismatch: {filename}")
    if set(manifest.get("outputs", {})) != {"receding_horizon_hourly.csv", "receding_horizon_summary.csv", "receding_horizon_bootstrap.csv", "design.md"}:
        raise RuntimeError("v3 baseline output manifest has an unexpected file set")

    hourly = pd.read_csv(BASELINE_HOURLY)
    v3._validate_hourly(hourly, full_panel=True)
    if list(hourly.timestamp.astype(str)) != list(pd.to_datetime(hourly.timestamp).astype(str)):
        raise AssertionError("v3 baseline timestamp serialization is not stable")
    with _override_solver_parameters(_parameter_cases()[0]):
        recomputed_summary = v3._summary(hourly)
    saved_summary = pd.read_csv(BASELINE_SUMMARY)
    _assert_summary_matches(saved_summary, recomputed_summary)
    return manifest, hourly, expected_inputs


def _source_hashes() -> dict[str, str]:
    paths = {
        "sensitivity_runner": Path(__file__).resolve(),
        "previous_sensitivity_runner": V2_SENSITIVITY_RUNNER,
        "v3_experiment_runner": Path(v3.__file__).resolve(),
        "v3_solver": Path(v3.solver.__file__).resolve(),
        "legacy_physics_and_executor": SRC / "revision_receding_horizon.py",
        "v2_parameter_grid_runner": Path(parameter_grid.__file__).resolve(),
        "v2_parameter_grid_manifest": GRID_MANIFEST,
        "v3_baseline_manifest": BASELINE_MANIFEST,
    }
    return {key: sha256(path) for key, path in paths.items()}


def _protocol_descriptor() -> dict[str, Any]:
    baseline_manifest, _, baseline_inputs = _baseline_contract()
    grid = _grid_contract()
    cases = grid["cases"]
    reference = cases[0]
    for key, solver_key in (
        ("capacity_kwh", "CAP"), ("power_kw", "PMAX"), ("eta_charge", "ETA"),
        ("lambda_eur_per_kwh", "LAMBDA"),
    ):
        if not math.isclose(float(reference[key]), float(getattr(v3.solver, solver_key)), rel_tol=0.0, abs_tol=1e-12):
            raise RuntimeError(f"reference case {key} differs from the v3 solver baseline")
    if not math.isclose(float(reference["capacity_kwh"]) * float(reference["soc_min_fraction"]), float(v3.solver.S_MIN), abs_tol=1e-12):
        raise RuntimeError("reference minimum SOC differs from the v3 solver baseline")
    if not math.isclose(float(reference["capacity_kwh"]) * float(reference["soc_max_fraction"]), float(v3.solver.S_MAX), abs_tol=1e-12):
        raise RuntimeError("reference maximum SOC differs from the v3 solver baseline")
    if not math.isclose(float(reference["capacity_kwh"]) * float(reference["initial_soc_fraction"]), float(v3.solver.SOC0), abs_tol=1e-12):
        raise RuntimeError("reference initial SOC differs from the v3 solver baseline")
    return {
        "schema_version": SCHEMA_VERSION,
        "baseline_manifest_sha256": sha256(BASELINE_MANIFEST),
        "baseline_input_sha256": baseline_inputs,
        "baseline_output_metadata": baseline_manifest["outputs"],
        "parameter_grid_manifest_sha256": grid["manifest_sha256"],
        "parameter_grid_source_sha256": grid["source_sha256"],
        "parameter_cases": cases,
        "reference_case_id": "baseline",
        "policies": list(v3.POLICIES),
        "policy_contrasts": [list(pair) for pair in v3.CONTRASTS],
        "estimands": ESTIMANDS,
        "bootstrap": {
            "method": "paired non-circular moving-block bootstrap of complete daily cost differences",
            "block_days": list(v3.BLOCK_DAYS),
            "replicates_per_block": v3.BOOTSTRAP_REPLICATES,
            "seed_by_block_days": {str(block): v3.BOOTSTRAP_SEED + block for block in v3.BLOCK_DAYS},
            "block_construction": "sample ceil(357/block_days) block starts uniformly with replacement from valid non-circular starts; concatenate blocks and truncate to exactly 357 complete days",
            "common_indices": "same sampled day indices across all cases, policies, and both estimand families within each block length",
            "max_t_calculation": "replicate totals are sums of resampled daily differences; each contrast SE is the sample SD of its replicate totals; studentized draws are centered at the observed panel-total point estimate; the critical value is the 95th percentile of the replicate-wise maximum absolute studentized draw within the family",
            "critical_value_monte_carlo": "95% binomial order-statistic bracket for the empirical 95th-percentile max-|t| critical value, reported in the paired-contrast CSV",
            "intervals": "pointwise percentile and max-|t| simultaneous 95% within each estimand family and block length; no adjustment across the two block lengths or families",
        },
        "solver_contract": {
            "implementation": "existing revision_receding_horizon_lexicographic_v2.py",
            "options": v3.solver.SOLVER_OPTIONS,
            "charge_ordering_status_15_retry": {
                "scope": "alternate sensitivity cases only; committed baseline replay uses the unchanged solver",
                "trigger": "the charge-ordering LP raises the reproduced HiGHS model_status Unknown / primal_status Infeasible status",
                "retry": "rerun the same objective, constraints, bounds, method=highs and primal/dual tolerances with presolve=False",
                "acceptance": "retry must report success and finite values; existing lexicographic objective/action-gap and full-panel physical validations still apply",
            },
            "scenario_count": v3.solver.S_SCEN,
            "scenario_seed": v3.solver.SEED,
            "case_overrides": ["CAP", "PMAX", "ETA", "S_MIN", "S_MAX", "SOC0", "LAMBDA"],
            "forecast_refit": False,
            "equivalent_zero_throughput_charge_ordering_shortcut": {
                "scope": "alternate sensitivity cases only; the committed baseline replay uses the unmodified v3 solver",
                "trigger": "stage-2 throughput and charge values are exactly zero; both objectives have nonnegative coefficients; the first-charge variable has positive coefficients in both objectives and a zero lower bound; all variable lower bounds are nonnegative",
                "proof": "the stage-2 point is feasible for the stage-3 throughput band and attains the global lower bound zero of the tertiary charge objective",
            },
        },
        "source_hashes": _source_hashes(),
    }


def _disk_estimate(case_count: int, baseline_hourly_bytes: int) -> dict[str, int]:
    estimated = int(math.ceil(baseline_hourly_bytes * PER_CASE_DISK_MULTIPLIER * case_count + FINAL_OUTPUT_OVERHEAD_BYTES))
    free = shutil.disk_usage(OUT.parent).free
    return {
        "free_bytes": int(free),
        "estimated_additional_bytes": estimated,
        "minimum_free_reserve_bytes": MIN_FREE_BYTES,
        "required_free_bytes": estimated + MIN_FREE_BYTES,
    }


def _preflight(*, run_full: bool = False, resume: bool = False) -> dict[str, Any]:
    if resume and not run_full:
        raise ValueError("--resume is only valid with --run-full")
    if run_full and resume and (not OUT.is_dir() or OUT.is_symlink()):
        raise RuntimeError(f"cannot resume; sensitivity output namespace is missing or symlinked: {OUT}")
    if run_full and not resume and (OUT.exists() or OUT.is_symlink()):
        raise FileExistsError(f"refusing to overwrite existing sensitivity namespace: {OUT}")
    if run_full and resume and (not CHECKPOINT.is_file() or CHECKPOINT.is_symlink()):
        raise RuntimeError(f"cannot resume without a regular checkpoint file: {CHECKPOINT}")
    protocol = _protocol_descriptor()
    baseline_manifest = json.loads(BASELINE_MANIFEST.read_text(encoding="utf-8"))
    disk = _disk_estimate(len(protocol["parameter_cases"]) - 1, int(baseline_manifest["outputs"]["receding_horizon_hourly.csv"]["bytes"]))
    required_free = MIN_FREE_BYTES if resume else disk["required_free_bytes"]
    if run_full and disk["free_bytes"] < required_free:
        raise OSError(
            f"insufficient workspace headroom: {disk['free_bytes']} free bytes, "
            f"{required_free} required including reserve"
        )
    return {
        "protocol": protocol,
        "protocol_sha256": _canonical_sha256(protocol),
        "protected_snapshot": _protected_snapshot(),
        "disk": disk,
        "output_namespace": OUT.relative_to(ROOT).as_posix(),
        "case_count": len(protocol["parameter_cases"]) - 1,
        "policy_count": len(v3.POLICIES),
        "baseline_hours": v3.N_HOURS,
    }


def _new_checkpoint(preflight: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA_VERSION,
        "status": "running",
        "protocol_sha256": preflight["protocol_sha256"],
        "protocol": preflight["protocol"],
        "protected_snapshot": preflight["protected_snapshot"],
        "baseline_replay": None,
        "completed_cases": {},
        "final_outputs": None,
    }


def _validate_checkpoint(state: dict[str, Any], preflight: dict[str, Any]) -> None:
    if state.get("schema_version") != SCHEMA_VERSION:
        raise RuntimeError("checkpoint schema differs; refuse resume")
    if state.get("protocol_sha256") != preflight["protocol_sha256"] or state.get("protocol") != preflight["protocol"]:
        raise RuntimeError("checkpoint source/input/grid/protocol hashes differ; refuse resume")
    if state.get("protected_snapshot") != preflight["protected_snapshot"]:
        raise RuntimeError("protected input snapshot differs from checkpoint; refuse resume")
    if not isinstance(state.get("completed_cases"), dict):
        raise RuntimeError("checkpoint completed_cases is invalid")
    if state.get("baseline_replay") is not None:
        replay = state["baseline_replay"]
        if replay.get("passed") is not True or replay.get("reference_manifest_sha256") != preflight["protocol"]["baseline_manifest_sha256"]:
            raise RuntimeError("checkpoint baseline replay proof is invalid")
    allowed = {case["case_id"] for case in preflight["protocol"]["parameter_cases"][1:]}
    if not set(state["completed_cases"]).issubset(allowed):
        raise RuntimeError("checkpoint contains undeclared case IDs")


def _file_metadata(path: Path, rows: int | None = None) -> dict[str, Any]:
    return {"sha256": sha256(path), "bytes": path.stat().st_size, "rows": rows}


def _case_manifest_path(case_id: str) -> Path:
    return CASES_DIR / case_id / "case_manifest.json"


def _verify_case_bundle(case: dict[str, Any], record: dict[str, Any], protocol_sha256: str) -> dict[str, Any]:
    case_dir = CASES_DIR / case["case_id"]
    manifest_path = _case_manifest_path(case["case_id"])
    if not case_dir.is_dir() or not manifest_path.is_file():
        raise RuntimeError(f"completed case directory is missing: {case['case_id']}")
    if sha256(manifest_path) != record.get("manifest_sha256"):
        raise RuntimeError(f"case manifest hash mismatch: {case['case_id']}")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("case_id") != case["case_id"] or manifest.get("parameter_case") != case:
        raise RuntimeError(f"case parameters differ from checkpoint: {case['case_id']}")
    if manifest.get("protocol_sha256") != protocol_sha256:
        raise RuntimeError(f"case protocol hash mismatch: {case['case_id']}")
    artifacts = manifest.get("artifacts", {})
    expected_names = {"hourly.csv", "summary.csv", "bootstrap.csv"}
    if set(artifacts) != expected_names:
        raise RuntimeError(f"case artifact set is incomplete: {case['case_id']}")
    for filename, metadata in artifacts.items():
        path = case_dir / filename
        if not path.is_file() or sha256(path) != metadata["sha256"] or path.stat().st_size != int(metadata["bytes"]):
            raise RuntimeError(f"case artifact hash/size mismatch: {case['case_id']}/{filename}")
    with _override_solver_parameters(case):
        hourly = pd.read_csv(case_dir / "hourly.csv")
        v3._validate_hourly(hourly, full_panel=True)
        summary = pd.read_csv(case_dir / "summary.csv")
        if len(hourly) != v3.N_HOURS or len(summary) != len(v3.POLICIES):
            raise RuntimeError(f"case artifact row-count mismatch: {case['case_id']}")
        _assert_summary_matches(summary, v3._summary(hourly))
    bootstrap = pd.read_csv(case_dir / "bootstrap.csv")
    if len(bootstrap) != len(v3.CONTRASTS) * len(v3.BLOCK_DAYS):
        raise RuntimeError(f"case bootstrap row-count mismatch: {case['case_id']}")
    if bootstrap.duplicated(["policy_a", "policy_b", "block_days"]).any():
        raise RuntimeError(f"case bootstrap keys are duplicated: {case['case_id']}")
    return manifest


def _record_for_manifest(case_id: str, manifest_path: Path) -> dict[str, Any]:
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    return {
        "case_id": case_id,
        "case_dir": manifest_path.parent.relative_to(ROOT).as_posix(),
        "manifest_sha256": sha256(manifest_path),
        "artifacts": manifest["artifacts"],
        "elapsed_seconds": manifest["elapsed_seconds"],
    }


def _write_case_bundle(case: dict[str, Any], result: dict[str, Any], protocol_sha256: str) -> dict[str, Any]:
    case_dir = CASES_DIR / case["case_id"]
    if case_dir.exists() or case_dir.is_symlink():
        raise FileExistsError(f"refusing to overwrite case output: {case_dir}")
    stage = Path(tempfile.mkdtemp(prefix=f".stage_{case['case_id']}_", dir=CASES_DIR))
    try:
        hourly_path = stage / "hourly.csv"
        summary_path = stage / "summary.csv"
        bootstrap_path = stage / "bootstrap.csv"
        result["hourly"].to_csv(hourly_path, index=False, float_format="%.10g")
        result["summary"].to_csv(summary_path, index=False, float_format="%.10g")
        result["bootstrap"].to_csv(bootstrap_path, index=False, float_format="%.10g")
        readback_hourly = pd.read_csv(hourly_path)
        v3._validate_hourly(readback_hourly, full_panel=True)
        readback_summary = pd.read_csv(summary_path)
        _assert_summary_matches(readback_summary, v3._summary(readback_hourly))
        if len(readback_hourly) != v3.N_HOURS or len(readback_summary) != len(v3.POLICIES):
            raise AssertionError("case CSV readback row count failed")
        readback_bootstrap = pd.read_csv(bootstrap_path)
        if len(readback_bootstrap) != len(v3.CONTRASTS) * len(v3.BLOCK_DAYS):
            raise AssertionError("case bootstrap CSV readback row count failed")
        artifacts = {
            "hourly.csv": _file_metadata(hourly_path, len(readback_hourly)),
            "summary.csv": _file_metadata(summary_path, len(readback_summary)),
            "bootstrap.csv": _file_metadata(bootstrap_path, len(readback_bootstrap)),
        }
        case_manifest = {
            "schema_version": SCHEMA_VERSION,
            "case_id": case["case_id"],
            "parameter_case": case,
            "protocol_sha256": protocol_sha256,
            "solver_diagnostics": result["solver_diagnostics"],
            "forecast_versions": result["forecast_versions"],
            "elapsed_seconds": round(float(result["elapsed_seconds"]), 3),
            "validation": {
                "hourly_rows": v3.N_HOURS,
                "policies": list(v3.POLICIES),
                "lp_plans": result["solver_diagnostics"]["lp_plans"],
                "zero_throughput_charge_ordering_shortcuts": result["solver_diagnostics"].get("zero_throughput_charge_ordering_shortcuts", 0),
                "charge_ordering_no_presolve_retries": result["solver_diagnostics"].get("charge_ordering_no_presolve_retries", 0),
                "shortcut_equivalence_verified_by_exact_zero_conditions": True,
                "readback_and_physical_summary_checks_passed": True,
                "common_seed_per_case": v3.solver.SEED,
            },
            "artifacts": artifacts,
        }
        manifest_path = stage / "case_manifest.json"
        manifest_path.write_text(json.dumps(_native(case_manifest), indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
        os.replace(stage, case_dir)
        return _record_for_manifest(case["case_id"], case_dir / "case_manifest.json")
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def _reconcile_orphans(state: dict[str, Any], preflight: dict[str, Any]) -> None:
    allowed_cases = {case["case_id"]: case for case in preflight["protocol"]["parameter_cases"][1:]}
    if CASES_DIR.is_symlink():
        raise RuntimeError(f"refusing symlinked case-output directory: {CASES_DIR}")
    CASES_DIR.mkdir(parents=True, exist_ok=True)
    for child in list(CASES_DIR.iterdir()):
        if child.is_symlink():
            raise RuntimeError(f"refusing symlinked item in case-output namespace: {child.name}")
        if child.name.startswith(".stage_") and child.is_dir():
            shutil.rmtree(child)
            continue
        if child.name not in allowed_cases or not child.is_dir():
            raise RuntimeError(f"unexpected item in sensitivity case namespace: {child.name}")
    for case_id, case in allowed_cases.items():
        case_dir = CASES_DIR / case_id
        if case_id in state["completed_cases"]:
            _verify_case_bundle(case, state["completed_cases"][case_id], preflight["protocol_sha256"])
        elif case_dir.exists():
            manifest_path = _case_manifest_path(case_id)
            if not manifest_path.is_file():
                raise RuntimeError(f"orphan case directory is incomplete: {case_id}")
            record = _record_for_manifest(case_id, manifest_path)
            _verify_case_bundle(case, record, preflight["protocol_sha256"])
            state["completed_cases"][case_id] = record
            _atomic_write_json(CHECKPOINT, state)


def _read_cost_panel(path: Path) -> pd.DataFrame:
    cost_cols = [f"{policy}_cost" for policy in v3.POLICIES]
    frame = pd.read_csv(path, usecols=["timestamp", *cost_cols])
    if len(frame) != v3.N_HOURS:
        raise ValueError(f"unexpected cost panel length in {path}: {len(frame)}")
    timestamp = pd.to_datetime(frame["timestamp"])
    if timestamp.duplicated().any() or not timestamp.is_monotonic_increasing:
        raise ValueError(f"duplicate or unordered timestamps in {path}")
    if not (timestamp.diff().dropna() == pd.Timedelta(hours=1)).all():
        raise ValueError(f"non-hourly timestamp sequence in {path}")
    values = frame[cost_cols].to_numpy(dtype=float)
    if not np.isfinite(values).all():
        raise ValueError(f"non-finite policy cost in {path}")
    return frame.assign(timestamp=timestamp)


def _daily_cost_matrix(hourly: pd.DataFrame) -> np.ndarray:
    if len(hourly) == 0 or len(hourly) % 24:
        raise ValueError("paired sensitivity requires complete daily cost totals")
    n_days = len(hourly) // 24
    costs = np.column_stack([
        hourly[f"{policy}_cost"].to_numpy(dtype=float) for policy in v3.POLICIES
    ])
    if not np.isfinite(costs).all():
        raise ValueError("paired sensitivity received non-finite hourly costs")
    return costs.reshape(n_days, 24, len(v3.POLICIES)).sum(axis=1)


def _quantile_mc_bracket(values: np.ndarray, quantile: float = 0.95) -> tuple[float, float]:
    """Order-statistic 95% Monte Carlo bracket for an empirical quantile."""
    from scipy.stats import binom

    ordered = np.sort(np.asarray(values, dtype=float))
    n = len(ordered)
    if n < 2 or not 0.0 < quantile < 1.0:
        raise ValueError("invalid Monte Carlo quantile dimensions")
    low_rank = max(1, int(binom.ppf(0.025, n, quantile)))
    high_rank = min(n, int(binom.ppf(0.975, n, quantile)) + 1)
    return float(ordered[low_rank - 1]), float(ordered[high_rank - 1])


def paired_sensitivity_bootstrap(
    baseline_hourly: pd.DataFrame,
    case_hourlies: dict[str, pd.DataFrame],
    *,
    block_days: tuple[int, ...] | list[int] = v3.BLOCK_DAYS,
    replicates: int = v3.BOOTSTRAP_REPLICATES,
    seed: int = v3.BOOTSTRAP_SEED,
) -> pd.DataFrame:
    """Estimate paired policy-cost changes and difference-in-differences.

    One common set of non-circular block indices is used across all cases,
    policies, and both estimand families for each block length.
    """
    if not case_hourlies:
        raise ValueError("at least one non-reference case is required")
    if replicates < 2:
        raise ValueError("at least two bootstrap replicates are required")
    cases = list(case_hourlies)
    if len(set(cases)) != len(cases):
        raise ValueError("case IDs must be unique")
    base_times = pd.to_datetime(baseline_hourly["timestamp"])
    baseline_daily = _daily_cost_matrix(baseline_hourly)
    n_days = baseline_daily.shape[0]
    pidx = {policy: index for index, policy in enumerate(v3.POLICIES)}
    direct_keys: list[dict[str, Any]] = []
    direct_values: list[np.ndarray] = []
    contrast_keys: list[dict[str, Any]] = []
    contrast_values: list[np.ndarray] = []
    for case_id, hourly in case_hourlies.items():
        if not pd.to_datetime(hourly["timestamp"]).reset_index(drop=True).equals(base_times.reset_index(drop=True)):
            raise ValueError(f"case timestamps differ from reference: {case_id}")
        daily = _daily_cost_matrix(hourly)
        for policy in v3.POLICIES:
            i = pidx[policy]
            direct_values.append(daily[:, i] - baseline_daily[:, i])
            direct_keys.append({
                "family": "policy_cost_change",
                "case_id": case_id,
                "policy": policy,
                "policy_a": policy,
                "policy_b": "reference_same_policy",
                "estimand": f"{policy}: case minus reference",
                "negative_favors_case": True,
            })
        for policy_a, policy_b in v3.CONTRASTS:
            case_contrast = daily[:, pidx[policy_a]] - daily[:, pidx[policy_b]]
            base_contrast = baseline_daily[:, pidx[policy_a]] - baseline_daily[:, pidx[policy_b]]
            contrast_values.append(case_contrast - base_contrast)
            contrast_keys.append({
                "family": "policy_contrast_change",
                "case_id": case_id,
                "policy": "",
                "policy_a": policy_a,
                "policy_b": policy_b,
                "estimand": f"change in {policy_a} minus {policy_b} contrast",
                "negative_favors_policy_a_change": True,
            })
    direct_daily = np.column_stack(direct_values)
    contrast_daily = np.column_stack(contrast_values)
    families = (
        ("policy_cost_change", direct_daily, direct_keys),
        ("policy_contrast_change", contrast_daily, contrast_keys),
    )
    rows: list[dict[str, Any]] = []
    for days in block_days:
        indices = v3.noncircular_block_indices(n_days, int(days), replicates, int(seed) + int(days))
        for family_name, daily_values, keys in families:
            point = daily_values.sum(axis=0)
            draws = daily_values[indices].sum(axis=1)
            if not np.isfinite(draws).all():
                raise AssertionError("non-finite paired bootstrap draw")
            standard_error = draws.std(axis=0, ddof=1)
            pointwise = np.quantile(draws, [0.025, 0.975], axis=0)
            varying = standard_error > 0
            studentized = np.zeros_like(draws)
            studentized[:, varying] = np.abs((draws[:, varying] - point[varying]) / standard_error[varying])
            max_t_draws = studentized.max(axis=1)
            max_t_critical = float(np.quantile(max_t_draws, 0.95))
            max_t_mc_low, max_t_mc_high = _quantile_mc_bracket(max_t_draws, 0.95)
            family_size = len(keys)
            for j, key in enumerate(keys):
                rows.append({
                    **key,
                    "block_days": int(days),
                    "replicates": int(replicates),
                    "seed": int(seed) + int(days),
                    "family_size": family_size,
                    "point_total_difference_eur": float(point[j]),
                    "pointwise_percentile_95_lower_eur": float(pointwise[0, j]),
                    "pointwise_percentile_95_upper_eur": float(pointwise[1, j]),
                    "max_t_simultaneous_95_lower_eur": float(point[j] - max_t_critical * standard_error[j]),
                    "max_t_simultaneous_95_upper_eur": float(point[j] + max_t_critical * standard_error[j]),
                    "bootstrap_standard_error_eur": float(standard_error[j]),
                    "max_t_critical_95": max_t_critical,
                    "max_t_critical_mc95_lower": max_t_mc_low,
                    "max_t_critical_mc95_upper": max_t_mc_high,
                    "max_t_critical_mc_replicates": int(replicates),
                    "interval_method": "paired non-circular moving-block bootstrap of complete daily differences; max-|t| simultaneous within estimand family and block length",
                })
    expected_rows = (len(direct_keys) + len(contrast_keys)) * len(block_days)
    result = pd.DataFrame(rows)
    if len(result) != expected_rows or result.duplicated(["family", "case_id", "estimand", "block_days"]).any():
        raise AssertionError("paired sensitivity bootstrap rows are incomplete or duplicated")
    return result


def _case_policy_cost_table(cases: list[dict[str, Any]]) -> pd.DataFrame:
    frames = []
    for case in cases:
        if case["case_id"] == "baseline":
            path = BASELINE_SUMMARY
        else:
            path = CASES_DIR / case["case_id"] / "summary.csv"
        summary = pd.read_csv(path)
        if list(summary["policy"].astype(str)) != list(v3.POLICIES):
            raise AssertionError(f"policy summary incomplete for {case['case_id']}")
        columns = parameter_grid._case_columns(case)
        for key, value in columns.items():
            summary[key] = value
        frames.append(summary)
    result = pd.concat(frames, ignore_index=True)
    result = result[["case_id", *[c for c in result.columns if c != "case_id"]]]
    if len(result) != len(cases) * len(v3.POLICIES) or result.duplicated(["case_id", "policy"]).any():
        raise AssertionError("policy cost table is incomplete or duplicated")
    return result


def _design_text(protocol: dict[str, Any], contrast_rows: int, policy_rows: int) -> str:
    cases = protocol["parameter_cases"]
    return "\n".join([
        "# Full-horizon v3 battery-parameter sensitivity",
        "",
        "This is a conditional re-optimization sensitivity under the committed full-horizon v3 forecast-to-control protocol. It uses the same hash-verified 2023 data and forecasts, the same nine policies, solver options, 20-scenario construction, random seed, price convention, throughput proxy, lower-bound-only terminal rule, and complete 8,568-hour / 357-day evaluation panel. Forecasts are not refit. The reference is the committed v3 run; nine alternate parameter cases are defined by the already committed v2 parameter-grid manifest and are kept in a separate v3 output namespace.",
        "",
        "## Prespecified paired estimands",
        "",
        "1. For each alternate case × each of the nine policies, the case's total daily modeled cost minus the same policy's reference-case cost (81 contrasts).",
        "2. For each alternate case × each of the 11 existing v3 policy contrasts, the case contrast minus its reference-case counterpart (99 difference-in-differences). A negative value means the contrast's signed value moved in favor of its first-listed policy relative to the reference case.",
        "",
        "Complete daily cost differences are paired by the same 2023 dates. For each 7- and 14-day block length, 5,000 replicates sample ceil(357/block length) valid non-circular block starts uniformly with replacement; blocks are concatenated and truncated to exactly 357 days. The same sampled indices are applied across all cases, policies and both estimand families. Each replicate total is the sum of its sampled daily differences. Pointwise intervals are 2.5th/97.5th percentiles. For max-|t| intervals, each contrast's standard error is the sample SD of replicate totals; studentized draws are centered at the observed panel-total estimate; the family critical value is the 95th percentile of replicate-wise maximum absolute studentized draws. A 95% binomial order-statistic Monte Carlo bracket for each critical value is reported. Max-|t| intervals control the family across 81 policy-cost changes or 99 policy-contrast changes separately for each block length. There is no adjustment across the two block lengths or the two estimand families. The paired intervals quantify temporal-block variability conditional on this one realized site-year and frozen forecast path; they do not include model-training/selection uncertainty, uncertainty in the physical parameters, or inference to other years/sites.",
        "",
        "## Interpretation limits",
        "",
        "The 2.4 kWh / 2.4 kW / η=0.95 / 10–90% reference is an assumed model setting, not a verified installed specification. The alternate values are stress scenarios. Capacity changes also scale absolute SOC bounds and initial stored energy because SOC fractions and the 50% initial fraction are held fixed; results therefore combine the declared changes in capacity, power, efficiency, and SOC window rather than identifying an installed-device effect. The no-battery path is retained as a negative-control policy, but its ledger SOC is not a physical endpoint and comparisons are not terminal-inventory-neutral. Symmetric charge/discharge efficiency is used; asymmetric efficiency is not tested. No retail-bill, validated aging-cost, or controller-superiority claim follows.",
        "",
        f"Outputs contain {policy_rows} policy-cost rows and {contrast_rows} paired bootstrap rows. Each case directory preserves its nine-policy hourly trajectory, summary, 11-contrast v3 bootstrap and hash-verified case manifest. The checkpoint is retained for restart/audit; it is not the legacy v2 checkpoint.",
        "",
        "The alternate-case runner omits its final charge-ordering LP only when the preceding throughput solve returns exact zero throughput and exact zero charge at the charge variable's nonnegative zero lower bound; in that case the tertiary objective has already reached its global lower bound. If HiGHS returns the reproduced Unknown/Infeasible status for charge ordering, the runner retries the identical LP with presolve disabled; objective, constraints, bounds, method, and feasibility tolerances are unchanged. The committed full baseline replay uses the unchanged v3 solver. This is a solver fallback, not a relaxed feasibility tolerance.",
        "",
        "Reproduce with `python3 src/revision_receding_horizon_full_horizon_v3_battery_sensitivity_v3.py --preflight-only`, then `--smoke`, then `--run-full`; resume an interrupted run only with `--run-full --resume`.",
        "",
    ])


def _write_final_outputs(preflight: dict[str, Any], baseline_replay: dict[str, Any]) -> dict[str, Any]:
    protocol = preflight["protocol"]
    cases = protocol["parameter_cases"]
    baseline = _read_cost_panel(BASELINE_HOURLY)
    case_hourlies = {
        case["case_id"]: _read_cost_panel(CASES_DIR / case["case_id"] / "hourly.csv")
        for case in cases[1:]
    }
    paired = paired_sensitivity_bootstrap(baseline, case_hourlies)
    policy_costs = _case_policy_cost_table(cases)
    if len(policy_costs) != 90 or len(paired) != 360:
        raise AssertionError(f"unexpected final row counts: policy={len(policy_costs)}, paired={len(paired)}")
    stage = Path(tempfile.mkdtemp(prefix=".v3_battery_sensitivity_final_", dir=OUT))
    names = ("policy_costs.csv", "paired_sensitivity_contrasts.csv", "design.md", "manifest.json")
    try:
        policy_path = stage / names[0]
        paired_path = stage / names[1]
        design_path = stage / names[2]
        manifest_path = stage / names[3]
        policy_costs.to_csv(policy_path, index=False, float_format="%.10g")
        paired.to_csv(paired_path, index=False, float_format="%.10g")
        design_path.write_text(_design_text(protocol, len(paired), len(policy_costs)), encoding="utf-8")
        if len(pd.read_csv(policy_path)) != 90 or len(pd.read_csv(paired_path)) != 360:
            raise AssertionError("final aggregate CSV readback row counts failed")
        output_metadata = {
            names[0]: _file_metadata(policy_path, len(policy_costs)),
            names[1]: _file_metadata(paired_path, len(paired)),
            names[2]: _file_metadata(design_path, None),
        }
        case_records = {}
        for case in cases[1:]:
            manifest_case = json.loads(_case_manifest_path(case["case_id"]).read_text(encoding="utf-8"))
            case_records[case["case_id"]] = {
                "case_manifest_sha256": sha256(_case_manifest_path(case["case_id"])),
                "artifacts": manifest_case["artifacts"],
                "solver_diagnostics": manifest_case["solver_diagnostics"],
            }
        final_manifest = {
            "version": "receding_horizon_full_horizon_v3_battery_sensitivity_v3",
            "analysis": "conditional re-optimization sensitivity; no forecast refit or external data",
            "panel": {"site_years": 1, "hours": v3.N_HOURS, "complete_days": v3.N_DAYS},
            "reference_manifest_sha256": protocol["baseline_manifest_sha256"],
            "baseline_replay_validation": baseline_replay,
            "input_sha256": protocol["baseline_input_sha256"],
            "source_sha256": protocol["source_hashes"],
            "parameter_grid_manifest_sha256": protocol["parameter_grid_manifest_sha256"],
            "parameter_cases": cases,
            "policies": protocol["policies"],
            "policy_contrasts": protocol["policy_contrasts"],
            "estimands": protocol["estimands"],
            "bootstrap": protocol["bootstrap"],
            "solver_contract": protocol["solver_contract"],
            "case_artifacts": case_records,
            "protected_snapshot_sha256": _canonical_sha256(preflight["protected_snapshot"]),
            "limitations": [
                "conditional on one frozen site-year and the committed forecast path; no training/model-selection or cross-year/site inference",
                "parameter cases are scenarios, not verified installed specifications",
                "capacity cases co-vary capacity with absolute SOC bounds and initial inventory via the fixed fractional window",
                "no-battery ledger SOC is a placeholder and comparisons are not terminal-inventory-neutral",
                "no retail-bill or validated battery-aging-cost inference",
                "no adjustment across block lengths or between the two estimand families",
            ],
            "validation": {
                "all_cases_complete": True,
                "full_reference_replay_passed": baseline_replay.get("passed") is True,
                "case_count": len(cases) - 1,
                "policies_per_case": len(v3.POLICIES),
                "lp_plans_per_case": v3.N_HOURS * (len(v3.POLICIES) - 1),
                "policy_cost_rows": len(policy_costs),
                "paired_bootstrap_rows": len(paired),
                "zero_throughput_charge_ordering_shortcuts": sum(
                    int(case_record["solver_diagnostics"].get("zero_throughput_charge_ordering_shortcuts", 0))
                    for case_record in case_records.values()
                ),
                "charge_ordering_no_presolve_retries": sum(
                    int(case_record["solver_diagnostics"].get("charge_ordering_no_presolve_retries", 0))
                    for case_record in case_records.values()
                ),
                "readback_row_counts_passed": True,
            },
            "outputs": output_metadata,
        }
        manifest_path.write_text(json.dumps(_native(final_manifest), indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
        for name in names:
            os.replace(stage / name, OUT / name)
        for name, metadata in output_metadata.items():
            path = OUT / name
            if sha256(path) != metadata["sha256"] or path.stat().st_size != metadata["bytes"]:
                raise AssertionError(f"published aggregate hash check failed: {name}")
        return {
            "manifest": OUT / "manifest.json",
            "manifest_sha256": sha256(OUT / "manifest.json"),
            "outputs": output_metadata,
            "policy_cost_rows": len(policy_costs),
            "paired_bootstrap_rows": len(paired),
        }
    finally:
        if stage.exists():
            shutil.rmtree(stage)


@contextmanager
def _run_lock() -> Iterator[None]:
    if not OUT.is_dir():
        raise FileNotFoundError(f"sensitivity namespace is missing: {OUT}")
    lock_path = OUT / ".runner.lock"
    with lock_path.open("a+") as handle:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError("another v3 battery-sensitivity process holds the run lock") from exc
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _initialize_namespace(preflight: dict[str, Any]) -> None:
    if OUT.exists() or OUT.is_symlink():
        raise FileExistsError(f"refusing to overwrite existing sensitivity namespace: {OUT}")
    OUT.parent.mkdir(parents=True, exist_ok=True)
    stage = Path(tempfile.mkdtemp(prefix=".v3_battery_sensitivity_init_", dir=OUT.parent))
    try:
        (stage / "cases").mkdir()
        _atomic_write_json(stage / "checkpoint.json", _new_checkpoint(preflight))
        os.rename(stage, OUT)
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def _resume_state(preflight: dict[str, Any]) -> dict[str, Any]:
    if not CHECKPOINT.is_file() or CHECKPOINT.is_symlink():
        raise FileNotFoundError(f"sensitivity checkpoint is missing: {CHECKPOINT}")
    state = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
    _validate_checkpoint(state, preflight)
    return state


def _remaining_disk_check(pending_cases: int, baseline_hourly_bytes: int) -> dict[str, int]:
    budget = _disk_estimate(pending_cases, baseline_hourly_bytes)
    if budget["free_bytes"] < budget["required_free_bytes"]:
        raise OSError(
            f"workspace headroom fell below safe budget before next case: "
            f"{budget['free_bytes']} free, {budget['required_free_bytes']} required"
        )
    return budget


def _run_full(preflight: dict[str, Any], *, resume: bool, no_progress: bool) -> dict[str, Any]:
    if resume:
        if not OUT.is_dir():
            raise FileNotFoundError(f"cannot resume missing sensitivity namespace: {OUT}")
    else:
        _initialize_namespace(preflight)
    with _run_lock():
        state = _resume_state(preflight) if resume else _resume_state(preflight)
        _reconcile_orphans(state, preflight)
        _verify_protected_snapshot(state["protected_snapshot"], "sensitivity start")
        cases = preflight["protocol"]["parameter_cases"][1:]
        baseline_manifest = json.loads(BASELINE_MANIFEST.read_text(encoding="utf-8"))
        baseline_bytes = int(baseline_manifest["outputs"]["receding_horizon_hourly.csv"]["bytes"])
        if state.get("baseline_replay") is None:
            _remaining_disk_check(len(cases), baseline_bytes)
            print("[baseline] full 8,568-hour replay required before any alternate case", flush=True)
            replay = _verify_full_baseline_replay(progress=not no_progress)
            _verify_protected_snapshot(state["protected_snapshot"], "full baseline replay")
            state["baseline_replay"] = replay
            _atomic_write_json(CHECKPOINT, state)
            print(f"[baseline] full replay passed in {replay['elapsed_seconds']:.1f}s; max differences {replay['max_abs_differences']}", flush=True)
        for case in cases:
            case_id = case["case_id"]
            if case_id in state["completed_cases"]:
                print(f"[{case_id}] verified complete checkpoint; skipping", flush=True)
                continue
            pending = len([candidate for candidate in cases if candidate["case_id"] not in state["completed_cases"]])
            _remaining_disk_check(pending, baseline_bytes)
            _verify_protected_snapshot(state["protected_snapshot"], f"before case {case_id}")
            started = time.monotonic()
            with _override_solver_parameters(case):
                with _zero_throughput_charge_shortcut() as shortcut_stats:
                    result = v3.simulate(progress=not no_progress)
                result["solver_diagnostics"]["zero_throughput_charge_ordering_shortcuts"] = shortcut_stats[
                    "zero_throughput_charge_ordering_shortcuts"
                ]
                result["solver_diagnostics"]["charge_ordering_no_presolve_retries"] = shortcut_stats[
                    "charge_ordering_no_presolve_retries"
                ]
                _validate_case_result(result, case, full_panel=True)
                record = _write_case_bundle(case, result, preflight["protocol_sha256"])
            _verify_protected_snapshot(state["protected_snapshot"], f"after case {case_id}")
            state["completed_cases"][case_id] = record
            state["status"] = "running"
            _atomic_write_json(CHECKPOINT, state)
            print(f"[{case_id}] complete in {time.monotonic() - started:.1f}s; atomic case and checkpoint verified", flush=True)
        expected = {case["case_id"] for case in cases}
        if set(state["completed_cases"]) != expected:
            raise AssertionError("checkpoint does not contain every declared v3 sensitivity case")
        final = _write_final_outputs(preflight, state["baseline_replay"])
        _verify_protected_snapshot(state["protected_snapshot"], "finalization")
        state["status"] = "complete"
        state["final_outputs"] = {
            "manifest_sha256": final["manifest_sha256"],
            "outputs": final["outputs"],
        }
        _atomic_write_json(CHECKPOINT, state)
        print(json.dumps(_native(final), indent=2), flush=True)
        return final


def _smoke(preflight: dict[str, Any]) -> dict[str, Any]:
    before = preflight["protected_snapshot"]
    cases = preflight["protocol"]["parameter_cases"]
    baseline_manifest, baseline_hourly, _ = _baseline_contract()
    reference = baseline_hourly.iloc[:48].reset_index(drop=True)
    reports = []
    for case in (cases[0], cases[1]):
        with _override_solver_parameters(case):
            if case["case_id"] == "baseline":
                result = v3.simulate(limit_hours=48, progress=False)
            else:
                with _zero_throughput_charge_shortcut() as shortcut_stats:
                    result = v3.simulate(limit_hours=48, progress=False)
                result["solver_diagnostics"]["zero_throughput_charge_ordering_shortcuts"] = shortcut_stats[
                    "zero_throughput_charge_ordering_shortcuts"
                ]
                result["solver_diagnostics"]["charge_ordering_no_presolve_retries"] = shortcut_stats[
                    "charge_ordering_no_presolve_retries"
                ]
            _validate_case_result(result, case, full_panel=False)
        if len(result["hourly"]) != 48 or result["solver_diagnostics"].get("lp_plans") != 48 * (len(v3.POLICIES) - 1):
            raise AssertionError(f"48-hour smoke failed for {case['case_id']}")
        if case["case_id"] == "baseline":
            actual = result["hourly"].reset_index(drop=True)
            if not pd.to_datetime(actual.timestamp).equals(pd.to_datetime(reference.timestamp)):
                raise AssertionError("reference smoke timestamps differ from committed v3 baseline")
            columns = [f"{policy}_{suffix}" for policy in v3.POLICIES for suffix in ("c", "d", "g", "q", "soc", "cost", "resid")]
            for column in columns:
                np.testing.assert_allclose(actual[column].to_numpy(float), reference[column].to_numpy(float), rtol=0.0, atol=1e-6, err_msg=column)
        reports.append({
            "case_id": case["case_id"],
            "hours": len(result["hourly"]),
            "policies": len(result["summary"]),
            "lp_plans": result["solver_diagnostics"]["lp_plans"],
            "zero_throughput_charge_ordering_shortcuts": result["solver_diagnostics"].get(
                "zero_throughput_charge_ordering_shortcuts", 0
            ),
            "charge_ordering_no_presolve_retries": result["solver_diagnostics"].get(
                "charge_ordering_no_presolve_retries", 0
            ),
            "max_balance_residual_kwh": float(result["summary"]["max_abs_balance_residual_kwh"].max()),
        })
    _verify_protected_snapshot(before, "48-hour smoke")
    return {
        "reference_manifest_sha256": sha256(BASELINE_MANIFEST),
        "baseline_replay": "first 48 hours match committed hourly trajectories within 1e-6",
        "case_smokes": reports,
        "protected_inputs_unchanged": True,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    actions = parser.add_mutually_exclusive_group(required=True)
    actions.add_argument("--preflight-only", action="store_true", help="verify baseline, hashes and disk budget; do not simulate")
    actions.add_argument("--smoke", action="store_true", help="run 48-hour reference and one alternate case; write nothing")
    actions.add_argument("--run-full", action="store_true", help="run all nine full-panel alternate cases")
    parser.add_argument("--resume", action="store_true", help="resume a valid existing checkpoint (only with --run-full)")
    parser.add_argument("--no-progress", action="store_true", help="suppress hourly simulation progress messages")
    args = parser.parse_args()
    if args.resume and not args.run_full:
        parser.error("--resume is valid only with --run-full")
    try:
        preflight = _preflight(run_full=args.run_full, resume=args.resume)
        if args.preflight_only:
            print(json.dumps(_native({
                "status": "preflight_passed",
                "protocol_sha256": preflight["protocol_sha256"],
                "baseline_manifest_sha256": preflight["protocol"]["baseline_manifest_sha256"],
                "case_count": preflight["case_count"],
                "policy_count": preflight["policy_count"],
                "disk": preflight["disk"],
                "output_namespace": preflight["output_namespace"],
                "protected_checkpoint_hashes": {
                    key: value for key, value in preflight["protected_snapshot"].items()
                    if key.endswith(".battery_parameter_sensitivity_checkpoint.json")
                    or key.endswith(".battery_parameter_sensitivity_v2_checkpoint.json")
                },
            }), indent=2), flush=True)
        elif args.smoke:
            print(json.dumps(_native({"status": "smoke_passed", **_smoke(preflight)}), indent=2), flush=True)
        else:
            result = _run_full(preflight, resume=args.resume, no_progress=args.no_progress)
            if not result:
                return 1
    except Exception as exc:
        print(f"ERROR: {type(exc).__name__}: {exc}", file=__import__("sys").stderr, flush=True)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

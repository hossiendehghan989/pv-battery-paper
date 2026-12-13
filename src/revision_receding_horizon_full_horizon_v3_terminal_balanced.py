#!/usr/bin/env python3
"""Checkpointed cyclic-boundary sensitivity for frozen full-horizon v3.

This analysis changes only the planned 24-hour terminal SOC bound: for every
LP scenario, S_H is fixed to the current origin SOC S_0. The first action is
still executed and realized SOC is carried into the next hourly re-solve. The
runner writes only to a new, collision-protected namespace and checkpoints
complete 24-hour chunks so an interrupted day is replayed from its last commit.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
import csv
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

import numpy as np
import pandas as pd
import scipy

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

import revision_receding_horizon_full_horizon_v3 as v3  # noqa: E402
import revision_receding_horizon_full_horizon_v3_battery_sensitivity as paired_helper  # noqa: E402

OUT = ROOT / "results" / "revision" / "receding_horizon_full_horizon_v3_terminal_balanced_v1"
WORK = OUT / "work"
PROGRESS_CSV = WORK / "progress_hourly.csv"
CHECKPOINT = WORK / "checkpoint.json"
LOCK = OUT / ".runner.lock"
FINAL = OUT / "final"
SCHEMA = "v3_terminal_balanced_daily_checkpoint_v1"
BASELINE_MANIFEST_SHA256 = "15e7abb3646191ce2e39818ba5afcd6a7a23673722e804c672a5c82f401cd2b3"
RESERVE_BYTES = 256 * 1024 * 1024
FINAL_ESTIMATE_BYTES = 4 * 3_754_865 + 16 * 1024 * 1024
SUMMARY_TOLERANCE = 1e-5
TERMINAL_TOLERANCE_KWH = 1e-7

HOURLY_COLUMNS = [
    "t", "origin_index", "timestamp", "pv", "load", "price",
    "forecast_version_pv", "forecast_version_load", "forecast_version_price",
    *[
        f"{policy}_{suffix}"
        for policy in v3.POLICIES
        for suffix in ("c", "d", "g", "q", "soc", "cost", "resid")
    ],
]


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
            raise ValueError("non-finite value cannot enter a checkpoint or manifest")
        return value
    return str(value)


def _canonical_bytes(value: Any) -> bytes:
    return json.dumps(_native(value), sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")


def _canonical_sha256(value: Any) -> str:
    return hashlib.sha256(_canonical_bytes(value)).hexdigest()


def _atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.tmp.{os.getpid()}.{time.time_ns()}")
    try:
        with temporary.open("x", encoding="utf-8") as handle:
            json.dump(_native(payload), handle, indent=2, sort_keys=True, allow_nan=False)
            handle.write("\n")
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
        directory_fd = os.open(path.parent, os.O_RDONLY)
        try:
            os.fsync(directory_fd)
        finally:
            os.close(directory_fd)
    finally:
        temporary.unlink(missing_ok=True)


def _header_bytes() -> bytes:
    from io import StringIO

    buffer = StringIO(newline="")
    csv.writer(buffer, lineterminator="\n").writerow(HOURLY_COLUMNS)
    return buffer.getvalue().encode("utf-8")


def _protected_snapshot() -> dict[str, str | None]:
    """Hash v3-protected paths, all frozen v3 outputs, and old sensitivity state."""
    snapshot: dict[str, str | None] = dict(v3._protected_hashes())
    baseline_outputs = [v3.OUT / name for name in (
        "manifest.json", "receding_horizon_hourly.csv", "receding_horizon_summary.csv",
        "receding_horizon_bootstrap.csv", "design.md",
    )]
    for path in baseline_outputs:
        snapshot[path.relative_to(ROOT).as_posix()] = sha256(path) if path.is_file() else None
    old_paths = [
        ROOT / "results/revision/.battery_parameter_sensitivity_checkpoint.json",
        ROOT / "results/revision/.battery_parameter_sensitivity_v2_checkpoint.json",
        ROOT / "results/revision/receding_horizon_full_horizon_v3_battery_sensitivity_v1",
        ROOT / "results/revision/receding_horizon_full_horizon_v3_battery_sensitivity_v2",
        ROOT / "results/revision/receding_horizon_full_horizon_v3_battery_sensitivity_v3",
    ]
    for root in old_paths:
        if root.is_file() or root.is_symlink():
            key = root.relative_to(ROOT).as_posix()
            snapshot[key] = f"symlink:{os.readlink(root)}" if root.is_symlink() else sha256(root)
        elif root.is_dir():
            snapshot[root.relative_to(ROOT).as_posix() + "/"] = "directory"
            for path in sorted(root.rglob("*")):
                key = path.relative_to(ROOT).as_posix()
                if path.is_symlink():
                    snapshot[key] = f"symlink:{os.readlink(path)}"
                elif path.is_file():
                    snapshot[key] = sha256(path)
                elif path.is_dir():
                    snapshot[key + "/"] = "directory"
        else:
            snapshot[root.relative_to(ROOT).as_posix()] = None
    return dict(sorted(snapshot.items()))


def _verify_protected(expected: dict[str, str | None], stage: str) -> None:
    actual = _protected_snapshot()
    if actual != expected:
        changed = sorted(key for key in set(actual) | set(expected) if actual.get(key) != expected.get(key))
        raise AssertionError(f"protected outputs/checkpoints changed during {stage}: {changed[:20]}")


def _assert_summary_matches(saved: pd.DataFrame, expected: pd.DataFrame) -> None:
    if list(saved.policy.astype(str)) != list(v3.POLICIES) or list(expected.policy.astype(str)) != list(v3.POLICIES):
        raise AssertionError("summary is missing, duplicated, or reorders policies")
    for column in expected.columns:
        if column == "policy" or not pd.api.types.is_numeric_dtype(expected[column]):
            continue
        np.testing.assert_allclose(
            saved[column].to_numpy(dtype=float), expected[column].to_numpy(dtype=float),
            rtol=0.0, atol=SUMMARY_TOLERANCE, err_msg=f"summary mismatch in {column}",
        )


def _load_contract() -> dict[str, Any]:
    manifest_path = v3.OUT / "manifest.json"
    if not manifest_path.is_file() or sha256(manifest_path) != BASELINE_MANIFEST_SHA256:
        raise RuntimeError("frozen v3 baseline manifest is missing or differs from the pinned hash")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("version") != "receding_horizon_full_horizon_v3" or manifest.get("panel", {}).get("hours") != v3.N_HOURS:
        raise RuntimeError("unexpected frozen v3 baseline contract")
    if manifest.get("policies") != list(v3.POLICIES) or manifest.get("contrasts") != [f"{a}_minus_{b}" for a, b in v3.CONTRASTS]:
        raise RuntimeError("frozen v3 policy/contrast contract differs from the runner")
    expected_outputs = {"receding_horizon_hourly.csv", "receding_horizon_summary.csv", "receding_horizon_bootstrap.csv", "design.md"}
    if set(manifest.get("outputs", {})) != expected_outputs:
        raise RuntimeError("frozen v3 output manifest has an unexpected file set")
    for name, meta in manifest["outputs"].items():
        path = v3.OUT / name
        if not path.is_file() or sha256(path) != meta.get("sha256") or path.stat().st_size != int(meta.get("bytes", -1)):
            raise RuntimeError(f"frozen v3 output hash/size mismatch: {name}")

    arrays, forecast_manifest, data, cleaned_hash = v3.forecast_audit.load_archived_forecasts()
    selected_hash = v3.forecast_audit.verify_selected_export(arrays, data)
    if len(data) != 8_760 or cleaned_hash != v3.forecast_audit.EXPECTED_CLEANED_SHA256:
        raise AssertionError("frozen v3 cleaned input failed its provenance contract")
    input_hashes = v3._input_hashes(forecast_manifest, cleaned_hash, selected_hash)
    if input_hashes != manifest.get("input_sha256"):
        raise AssertionError("frozen v3 input hash reconstruction differs from its manifest")
    hourly_path = v3.OUT / "receding_horizon_hourly.csv"
    reference = pd.read_csv(hourly_path)
    v3._validate_hourly(reference, full_panel=True)
    summary = pd.read_csv(v3.OUT / "receding_horizon_summary.csv")
    _assert_summary_matches(summary, v3._summary(reference))
    boot = pd.read_csv(v3.OUT / "receding_horizon_bootstrap.csv")
    if len(boot) != len(v3.CONTRASTS) * len(v3.BLOCK_DAYS) or boot.duplicated(["policy_a", "policy_b", "block_days"]).any():
        raise AssertionError("frozen v3 bootstrap rows or keys are invalid")
    return {
        "manifest": manifest,
        "manifest_sha256": sha256(manifest_path),
        "baseline_hourly": reference,
        "input_hashes": input_hashes,
        "arrays": arrays,
        "forecast_manifest": forecast_manifest,
        "data": data,
        "actual": {variable: data[variable].to_numpy(dtype=float) for variable in v3.VARIABLES},
        "times": pd.to_datetime(data.date),
        "forecast_versions_expected": manifest["forecast_alignment"]["forecast_versions_by_variable"],
    }


def _source_hashes() -> dict[str, str]:
    paths = {
        "terminal_balanced_runner": Path(__file__).resolve(),
        "v3_runner": Path(v3.__file__).resolve(),
        "v3_lexicographic_solver": Path(v3.solver.__file__).resolve(),
        "legacy_physics_executor": SRC / "revision_receding_horizon.py",
        "forecast_loader": Path(v3.forecast_audit.__file__).resolve(),
        "paired_bootstrap_runner": Path(paired_helper.__file__).resolve(),
        "v3_baseline_manifest": v3.OUT / "manifest.json",
    }
    return {key: sha256(path) for key, path in paths.items()}


def _protocol_descriptor(contract: dict[str, Any]) -> dict[str, Any]:
    return {
        "schema_version": SCHEMA,
        "baseline_v3_manifest_sha256": contract["manifest_sha256"],
        "baseline_input_sha256": contract["input_hashes"],
        "baseline_output_sha256": {name: value["sha256"] for name, value in contract["manifest"]["outputs"].items()},
        "policies": list(v3.POLICIES),
        "contrasts": [list(pair) for pair in v3.CONTRASTS],
        "panel": {"hours": v3.N_HOURS, "complete_days": v3.N_DAYS, "start_index": v3.T_START, "end_index": v3.T_END},
        "changed_assumption_only": "for each optimized 24-hour LP scenario, bind the terminal SOC variable to that scenario's fixed origin SOC bound; all other model, objective, forecast, execution, and tie-break code remains unchanged",
        "terminal_equality": {"formula": "S_H = S_0", "per_plan": True, "per_scenario": True, "tolerance_kwh": TERMINAL_TOLERANCE_KWH},
        "no_battery_policy": "unchanged no-action accounting baseline; its constant SOC is only a ledger placeholder, not a physical matched endpoint",
        "bootstrap": {
            "helper": "existing paired_sensitivity_bootstrap",
            "block_days": list(v3.BLOCK_DAYS),
            "replicates": v3.BOOTSTRAP_REPLICATES,
            "seed": v3.BOOTSTRAP_SEED,
            "families": ["9 policy-cost changes", "11 policy-contrast changes"],
            "simultaneity": "max-|t| within each estimand family and block length; no adjustment across block lengths or families",
        },
        "checkpoint": {"unit_hours": 24, "complete_chunks_expected": v3.N_DAYS, "atomic_checkpoint": True, "lost_work_on_interruption": "at most the current incomplete 24-hour day"},
        "source_sha256": _source_hashes(),
    }


def _disk_budget() -> dict[str, int]:
    free = int(shutil.disk_usage(ROOT).free)
    required = RESERVE_BYTES + FINAL_ESTIMATE_BYTES
    return {
        "free_bytes": free,
        "reserve_bytes": RESERVE_BYTES,
        "estimated_new_artifact_bytes": FINAL_ESTIMATE_BYTES,
        "required_bytes": required,
        "passes": free >= required,
    }


def _empty_terminal_stats() -> dict[str, Any]:
    return {"lp_plans": 0, "scenario_terminal_checks": 0, "max_terminal_gap_kwh": 0.0}


def _balanced_bounds(bounds: Any, nvars: int, horizon: int) -> tuple[list[Any], list[float]]:
    """Copy LP bounds and bind each scenario's terminal SOC to its origin SOC."""
    nv_s = 5 * horizon + 1
    if len(bounds) != nvars or nvars % nv_s:
        raise ValueError("LP bounds do not match the expected scenario-major SOC layout")
    balanced = list(bounds)
    targets: list[float] = []
    for scenario in range(nvars // nv_s):
        offset = scenario * nv_s
        start_index = offset + 4 * horizon
        terminal_index = offset + 5 * horizon
        start_bound = bounds[start_index]
        if start_bound[0] is None or start_bound[1] is None or not math.isclose(float(start_bound[0]), float(start_bound[1]), rel_tol=0.0, abs_tol=1e-12):
            raise ValueError("plan-origin SOC must be a fixed bound before terminal balancing")
        target = float(start_bound[0])
        if target < v3.solver.S_MIN - 1e-12 or target > v3.solver.S_MAX + 1e-12:
            raise ValueError("plan-origin SOC lies outside the frozen SOC operating window")
        balanced[terminal_index] = (target, target)
        targets.append(target)
    return balanced, targets


@contextmanager
def _terminal_balance_solver(stats: dict[str, Any]) -> Iterator[None]:
    """Temporarily wrap only the LP bounds; restore the solver on every exit."""
    solver = v3.solver
    original = solver.lexicographic_lp

    def lexicographic_with_terminal_equality(primary_objective: Any, *args: Any, **kwargs: Any):
        bounds = kwargs.get("bounds")
        if bounds is None:
            raise ValueError("lexicographic LP call did not provide bounds")
        primary = np.asarray(primary_objective, dtype=float).reshape(-1)
        balanced, targets = _balanced_bounds(bounds, len(primary), solver.H)
        call_kwargs = dict(kwargs)
        call_kwargs["bounds"] = balanced
        result, detail = original(primary_objective, *args, **call_kwargs)
        nv_s = 5 * solver.H + 1
        gaps = []
        for scenario, target in enumerate(targets):
            terminal_index = scenario * nv_s + 5 * solver.H
            gaps.append(abs(float(result.x[terminal_index]) - target))
        maximum = max(gaps, default=0.0)
        stats["lp_plans"] += 1
        stats["scenario_terminal_checks"] += len(gaps)
        stats["max_terminal_gap_kwh"] = max(float(stats["max_terminal_gap_kwh"]), maximum)
        if maximum > TERMINAL_TOLERANCE_KWH:
            raise AssertionError(f"planned terminal SOC equality failed: {maximum} kWh")
        return result, detail

    solver.lexicographic_lp = lexicographic_with_terminal_equality
    try:
        yield
    finally:
        solver.lexicographic_lp = original


def _new_simulation_state() -> dict[str, Any]:
    rng = np.random.default_rng(v3.solver.SEED)
    return {
        "next_panel_offset": 0,
        "soc": {policy: float(v3.solver.SOC0) for policy in v3.POLICIES},
        "rng_state": rng.bit_generator.state,
        "forecast_versions": {variable: [] for variable in v3.VARIABLES},
    }


def _simulate_range(
    contract: dict[str, Any], state: dict[str, Any], start_offset: int, stop_offset: int,
    lp_det: Any, lp_scen: Any,
) -> list[dict[str, Any]]:
    arrays = contract["arrays"]
    actual = contract["actual"]
    times = contract["times"]
    soc = {key: float(value) for key, value in state["soc"].items()}
    rng = np.random.default_rng(v3.solver.SEED)
    rng.bit_generator.state = state["rng_state"]
    versions_seen = {key: set(values) for key, values in state["forecast_versions"].items()}
    records: list[dict[str, Any]] = []

    for offset in range(start_offset, stop_offset):
        t = v3.T_START + offset
        origin = t - 1
        _, _, targets = v3.diagonal_indices(origin)
        qpaths, versions = v3.select_quantile_paths(arrays, origin)
        for variable, version in versions.items():
            versions_seen[variable].add(int(version))
        baseline_paths = v3.deterministic_baselines(actual, origin, targets)
        for family, policy in v3.QUANTILE_TO_POLICY.items():
            baseline_paths[policy] = {variable: qpaths[family][variable][:, 9].copy() for variable in v3.VARIABLES}
        baseline_paths["clairvoyant_det"] = {variable: actual[variable][targets].copy() for variable in v3.VARIABLES}

        plans = {"no_battery": (0.0, 0.0)}
        for policy, forecasts in baseline_paths.items():
            plans[policy] = v3.solver.solve_plan(
                forecasts["pv"][None, :], forecasts["load"][None, :], forecasts["price"][None, :],
                soc[policy], lp_det,
            )
        scenario_pv, scenario_load, scenario_price = v3.solver.scenario_trajs(qpaths["adaptive_cqr"], rng)
        plans["adaptive_scenario"] = v3.solver.solve_plan(
            scenario_pv, scenario_load, scenario_price, soc["adaptive_scenario"], lp_scen,
        )

        pv_t, load_t, price_t = (float(actual[variable][t]) for variable in v3.VARIABLES)
        row: dict[str, Any] = {
            "t": t,
            "origin_index": origin,
            "timestamp": times.iloc[t],
            "pv": pv_t,
            "load": load_t,
            "price": price_t,
            "forecast_version_pv": versions["pv"],
            "forecast_version_load": versions["load"],
            "forecast_version_price": versions["price"],
        }
        for policy in v3.POLICIES:
            c_plan, d_plan = plans[policy]
            execution = v3.solver.execute(c_plan, d_plan, pv_t, load_t, price_t, soc[policy])
            soc[policy] = float(execution["soc_next"])
            for key in ("c", "d", "g", "q", "soc_next", "cost", "resid"):
                row[f"{policy}_{'soc' if key == 'soc_next' else key}"] = execution[key]
        records.append(row)

    state["soc"] = soc
    state["rng_state"] = rng.bit_generator.state
    state["forecast_versions"] = {variable: sorted(values_seen) for variable, values_seen in versions_seen.items()}
    state["next_panel_offset"] = stop_offset
    return records


def _empty_checkpoint(preflight: dict[str, Any], smoke: dict[str, Any]) -> dict[str, Any]:
    header = _header_bytes()
    return {
        "schema_version": SCHEMA,
        "status": "running",
        "protocol": preflight["protocol"],
        "protocol_sha256": preflight["protocol_sha256"],
        "protected_snapshot": preflight["protected_snapshot"],
        "smoke_validation": smoke,
        "created_utc": pd.Timestamp.now(tz="UTC").isoformat(),
        "header_bytes": len(header),
        "header_sha256": hashlib.sha256(header).hexdigest(),
        "chunks": [],
        **_new_simulation_state(),
        "solver_diagnostics": {"lp_plans": 0, "max_primary_objective_gap_eur": 0.0, "max_primary_tolerance_eur": 0.0, "max_nonanticipativity_action_gap_kw": 0.0, "max_first_action_throughput_kw": 0.0},
        "terminal_constraint_stats": _empty_terminal_stats(),
        "elapsed_seconds": 0.0,
        "final_manifest_sha256": None,
    }


def _validate_progress(progress_path: Path, state: dict[str, Any], protocol_sha256: str) -> pd.DataFrame:
    if state.get("schema_version") != SCHEMA or state.get("protocol_sha256") != protocol_sha256:
        raise RuntimeError("checkpoint schema or protocol hash mismatch; refusing resume")
    if state.get("protocol", {}).get("source_sha256") != _source_hashes():
        raise RuntimeError("runner/source hashes changed since checkpoint; refusing resume")
    if not progress_path.is_file() or progress_path.is_symlink():
        raise RuntimeError("checkpoint progress CSV is missing or not a regular file")
    header = _header_bytes()
    if state.get("header_bytes") != len(header) or state.get("header_sha256") != hashlib.sha256(header).hexdigest():
        raise RuntimeError("checkpoint CSV header differs from the current schema")
    expected_offset = len(header)
    expected_hours = 0
    with progress_path.open("r+b") as handle:
        if handle.read(len(header)) != header:
            raise RuntimeError("progress CSV header is corrupted")
        for chunk in state.get("chunks", []):
            if int(chunk.get("start_byte", -1)) != expected_offset or int(chunk.get("rows", -1)) != 24:
                raise RuntimeError("checkpoint chunks are not contiguous 24-hour commits")
            end = int(chunk.get("end_byte", -1))
            if end <= expected_offset:
                raise RuntimeError("checkpoint chunk has an invalid byte range")
            handle.seek(expected_offset)
            payload = handle.read(end - expected_offset)
            if len(payload) != end - expected_offset or hashlib.sha256(payload).hexdigest() != chunk.get("sha256"):
                raise RuntimeError("committed progress chunk hash mismatch")
            if payload.count(b"\n") != 24:
                raise RuntimeError("committed progress chunk does not contain 24 rows")
            expected_offset = end
            expected_hours += 24
        next_offset = int(state.get("next_panel_offset", -1))
        if expected_hours != next_offset or next_offset > v3.N_HOURS or next_offset % 24:
            raise RuntimeError("checkpoint hour offset does not match complete chunk commits")
        handle.seek(0, os.SEEK_END)
        file_size = handle.tell()
        if file_size < expected_offset:
            raise RuntimeError("progress CSV is shorter than its last atomic checkpoint")
        if file_size > expected_offset:
            handle.truncate(expected_offset)
            handle.flush()
            os.fsync(handle.fileno())
    frame = pd.read_csv(progress_path)
    if list(frame.columns) != HOURLY_COLUMNS or len(frame) != expected_hours:
        raise RuntimeError("progress CSV readback does not match the checkpoint")
    if expected_hours:
        v3._validate_hourly(frame, full_panel=False)
        v3._summary(frame)
        if not np.array_equal(frame.t.to_numpy(dtype=int), np.arange(v3.T_START, v3.T_START + expected_hours)):
            raise RuntimeError("progress CSV t indices differ from the checkpoint")
        for policy in v3.POLICIES:
            saved_soc = float(state["soc"][policy])
            if abs(saved_soc - float(frame[f"{policy}_soc"].iloc[-1])) > 1e-8:
                raise RuntimeError(f"checkpoint SOC does not match the last committed row: {policy}")
    diagnostics = state.get("solver_diagnostics", {})
    terminal = state.get("terminal_constraint_stats", {})
    if diagnostics.get("lp_plans") != expected_hours * (len(v3.POLICIES) - 1):
        raise RuntimeError("checkpoint solver diagnostics do not match committed hours")
    if terminal.get("lp_plans") != diagnostics.get("lp_plans") or terminal.get("scenario_terminal_checks") != expected_hours * 27:
        raise RuntimeError("checkpoint terminal-constraint counts do not match committed hours")
    if float(terminal.get("max_terminal_gap_kwh", math.inf)) > TERMINAL_TOLERANCE_KWH:
        raise RuntimeError("checkpoint terminal equality tolerance failed")
    return frame


def _runtime_reference() -> dict[str, Any]:
    elapsed = []
    for version in ("v1", "v2", "v3"):
        root = ROOT / "results" / "revision" / f"receding_horizon_full_horizon_v3_battery_sensitivity_{version}" / "cases"
        if not root.is_dir():
            continue
        for path in root.glob("*/case_manifest.json"):
            try:
                value = float(json.loads(path.read_text(encoding="utf-8")).get("elapsed_seconds"))
            except (OSError, ValueError, TypeError, json.JSONDecodeError):
                continue
            if math.isfinite(value) and value > 0:
                elapsed.append(value)
    if not elapsed:
        return {"available_cases": 0, "median_minutes": None, "range_minutes": None}
    return {
        "available_cases": len(elapsed),
        "median_minutes": round(float(np.median(elapsed)) / 60, 2),
        "range_minutes": [round(float(min(elapsed)) / 60, 2), round(float(max(elapsed)) / 60, 2)],
    }


def _preflight(*, resume: bool = False) -> tuple[dict[str, Any], dict[str, Any]]:
    if resume:
        if not OUT.is_dir() or OUT.is_symlink():
            raise RuntimeError(f"cannot resume absent or symlinked namespace: {OUT}")
    elif OUT.exists() or OUT.is_symlink():
        raise FileExistsError(f"refusing to reuse existing output namespace: {OUT}; use --resume only for this run")
    contract = _load_contract()
    protocol = _protocol_descriptor(contract)
    budget = _disk_budget()
    if not budget["passes"]:
        raise OSError(f"disk budget failed: {budget['free_bytes']} free bytes, {budget['required_bytes']} required including reserve")
    preflight = {
        "protocol": protocol,
        "protocol_sha256": _canonical_sha256(protocol),
        "protected_snapshot": _protected_snapshot(),
        "disk_budget": budget,
        "runtime_reference": _runtime_reference(),
        "output_namespace": OUT.relative_to(ROOT).as_posix(),
    }
    return preflight, contract


@contextmanager
def _exclusive_run_lock() -> Iterator[None]:
    OUT.mkdir(parents=True, exist_ok=True)
    with LOCK.open("a+") as handle:
        try:
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError as exc:
            raise RuntimeError(f"another terminal-balanced runner holds {LOCK}") from exc
        try:
            yield
        finally:
            fcntl.flock(handle.fileno(), fcntl.LOCK_UN)


def _compare_common_outputs(balanced: pd.DataFrame, baseline: pd.DataFrame) -> dict[str, float]:
    if not pd.to_datetime(balanced.timestamp).reset_index(drop=True).equals(pd.to_datetime(baseline.timestamp).reset_index(drop=True)):
        raise AssertionError("terminal-balanced timestamps differ from frozen v3")
    maxima = {}
    for column in ("t", "origin_index", "forecast_version_pv", "forecast_version_load", "forecast_version_price"):
        if not np.array_equal(balanced[column].to_numpy(), baseline[column].to_numpy()):
            raise AssertionError(f"terminal-balanced index/version differs from v3: {column}")
    for column in ("pv", "load", "price"):
        delta = float(np.max(np.abs(balanced[column].to_numpy(dtype=float) - baseline[column].to_numpy(dtype=float))))
        maxima[column] = delta
        if delta > 1e-12:
            raise AssertionError(f"terminal-balanced input differs from v3: {column}")
    for suffix in ("c", "d", "g", "q", "soc", "cost", "resid"):
        column = f"no_battery_{suffix}"
        delta = float(np.max(np.abs(balanced[column].to_numpy(dtype=float) - baseline[column].to_numpy(dtype=float))))
        maxima[column] = delta
        if delta > 1e-12:
            raise AssertionError(f"no-battery reference changed: {column}")
    return maxima


def _run_smoke(contract: dict[str, Any]) -> dict[str, Any]:
    """No-write 48-hour comparison and a real terminal-bound equality check."""
    baseline = v3.simulate(limit_hours=48, progress=False)
    baseline_hourly = baseline["hourly"].reset_index(drop=True)
    state = _new_simulation_state()
    stats = _empty_terminal_stats()
    v3.solver.reset_diagnostics()
    lp_det = v3.solver.build_lp(1)
    lp_scen = v3.solver.build_lp(v3.solver.S_SCEN)
    with _terminal_balance_solver(stats):
        rows = _simulate_range(contract, state, 0, 48, lp_det, lp_scen)
    balanced = pd.DataFrame(rows, columns=HOURLY_COLUMNS)
    v3._validate_hourly(balanced, full_panel=False)
    v3._summary(balanced)
    maxima = _compare_common_outputs(balanced, baseline_hourly)
    diagnostics = v3.solver.diagnostics()
    expected_plans = 48 * (len(v3.POLICIES) - 1)
    expected_scenario_checks = 48 * 27
    if diagnostics["lp_plans"] != expected_plans or stats["lp_plans"] != expected_plans:
        raise AssertionError("48-hour smoke has an unexpected LP plan count")
    if stats["scenario_terminal_checks"] != expected_scenario_checks or stats["max_terminal_gap_kwh"] > TERMINAL_TOLERANCE_KWH:
        raise AssertionError("48-hour smoke failed per-scenario terminal equality")
    if diagnostics["max_nonanticipativity_action_gap_kw"] > v3.solver.ACTION_TOL_KW:
        raise AssertionError("48-hour smoke failed scenario nonanticipativity")
    return {
        "passed": True,
        "hours": 48,
        "lp_plans": diagnostics["lp_plans"],
        "scenario_terminal_checks": stats["scenario_terminal_checks"],
        "max_terminal_gap_kwh": stats["max_terminal_gap_kwh"],
        "common_input_and_no_battery_max_abs_difference": maxima,
        "output_written": False,
    }


def _save_daily_chunk(rows: list[dict[str, Any]], state: dict[str, Any]) -> None:
    frame = pd.DataFrame(rows, columns=HOURLY_COLUMNS)
    payload = frame.to_csv(index=False, header=False, float_format="%.10g", lineterminator="\n").encode("utf-8")
    with PROGRESS_CSV.open("ab") as handle:
        start = handle.tell()
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
        end = handle.tell()
    state["chunks"].append({
        "start_byte": start,
        "end_byte": end,
        "rows": len(frame),
        "sha256": hashlib.sha256(payload).hexdigest(),
        "panel_start_offset": int(state["next_panel_offset"]) - len(frame),
        "panel_end_offset_exclusive": int(state["next_panel_offset"]),
    })
    _atomic_json(CHECKPOINT, state)


def _assert_bootstrap(bundle: pd.DataFrame, baseline_summary: pd.DataFrame, balanced_summary: pd.DataFrame) -> None:
    expected_rows = (len(v3.POLICIES) + len(v3.CONTRASTS)) * len(v3.BLOCK_DAYS)
    if len(bundle) != expected_rows or bundle.duplicated(["family", "case_id", "estimand", "block_days"]).any():
        raise AssertionError("paired bootstrap has missing or duplicate estimands")
    required = [
        "point_total_difference_eur", "pointwise_percentile_95_lower_eur", "pointwise_percentile_95_upper_eur",
        "max_t_simultaneous_95_lower_eur", "max_t_simultaneous_95_upper_eur",
        "max_t_critical_mc95_lower", "max_t_critical_mc95_upper", "bootstrap_standard_error_eur",
    ]
    if not np.isfinite(bundle[required].to_numpy(dtype=float)).all():
        raise AssertionError("paired bootstrap contains non-finite estimates or intervals")
    if (bundle["pointwise_percentile_95_lower_eur"] > bundle["pointwise_percentile_95_upper_eur"]).any():
        raise AssertionError("paired percentile interval endpoints are reversed")
    if (bundle["max_t_simultaneous_95_lower_eur"] > bundle["max_t_simultaneous_95_upper_eur"]).any():
        raise AssertionError("paired simultaneous interval endpoints are reversed")
    if (bundle["max_t_critical_mc95_lower"] > bundle["max_t_critical_mc95_upper"]).any():
        raise AssertionError("max-|t| Monte Carlo bracket endpoints are reversed")
    for block in v3.BLOCK_DAYS:
        one = bundle[bundle.block_days == block]
        if len(one) != len(v3.POLICIES) + len(v3.CONTRASTS):
            raise AssertionError(f"unexpected paired bootstrap family sizes at {block} days")
        direct = one[one.family == "policy_cost_change"].set_index("policy")
        for policy in v3.POLICIES:
            expected = float(
                balanced_summary.loc[balanced_summary.policy == policy, "modeled_total_cost_eur"].iloc[0]
                - baseline_summary.loc[baseline_summary.policy == policy, "modeled_total_cost_eur"].iloc[0]
            )
            observed = float(direct.loc[policy, "point_total_difference_eur"])
            if abs(expected - observed) > 1e-5:
                raise AssertionError(f"paired point estimate differs from summary for {policy}, {block}-day blocks")
        if len(one[one.family == "policy_contrast_change"]) != len(v3.CONTRASTS):
            raise AssertionError("paired policy-contrast family is incomplete")


def _artifact_meta(path: Path, rows: int | None = None) -> dict[str, Any]:
    return {"sha256": sha256(path), "bytes": path.stat().st_size, "rows": rows}


def _build_analysis(
    baseline_summary: pd.DataFrame, balanced_summary: pd.DataFrame, paired: pd.DataFrame,
    terminal_stats: dict[str, Any], solver_diagnostics: dict[str, Any],
) -> str:
    b = baseline_summary.set_index("policy")
    c = balanced_summary.set_index("policy")
    lines = [
        "# Terminal-balanced planning-boundary sensitivity for frozen v3",
        "",
        "## Finding",
        "",
        "This is a versioned diagnostic of the 24-hour planning boundary, not a real-world inventory valuation or bill-saving estimate. Every optimized 24-hour LP fixes planned terminal SOC to the current origin SOC, separately in every scenario. The v3 objective, tie-break, forecasts, constraints, first-action execution, and hourly re-solving remain unchanged. Realized SOC is still carried forward; the equality does not require whole-panel or year-end SOC to equal its initial value.",
        "",
        "## Modeled proxy and realized SOC",
        "",
        "`Modeled-cost change` is terminal-balanced minus frozen v3 for the same policy. Negative values mean a lower modeled proxy under this boundary condition; they are not savings. No-battery SOC remains a nonphysical ledger placeholder.",
        "",
        "| Policy | v3 proxy (€) | Balanced proxy (€) | Change (€) | v3 end SOC (kWh) | Balanced end SOC (kWh) | Balanced year-end change from 1.2 kWh (kWh) |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for policy in v3.POLICIES:
        lines.append(
            f"| {policy} | {b.loc[policy, 'modeled_total_cost_eur']:.6f} | {c.loc[policy, 'modeled_total_cost_eur']:.6f} | "
            f"{c.loc[policy, 'modeled_total_cost_eur'] - b.loc[policy, 'modeled_total_cost_eur']:+.6f} | "
            f"{b.loc[policy, 'end_soc_kwh']:.6f} | {c.loc[policy, 'end_soc_kwh']:.6f} | {c.loc[policy, 'terminal_soc_change_kwh']:+.6f} |"
        )
    lines += [
        "",
        "## Paired temporal-block uncertainty",
        "",
        "The CSV gives paired 7- and 14-day non-circular moving-block intervals for the nine same-policy cost changes and 11 changes in v3 policy contrasts (difference-in-differences), using 5,000 replicates. Max-|t| intervals are simultaneous within each estimand family and block length; they are not adjusted across families or the two block lengths. These quantify temporal-block variability conditional on this one site-year and these frozen forecast paths, not inference to other years/sites, nor model-training/selection uncertainty.",
        "",
        "| Policy cost change | Block days | Point (€) | Pointwise 95% (€) | Max-|t| simultaneous 95% (€) |",
        "|---|---:|---:|---:|---:|",
    ]
    direct = paired[paired.family == "policy_cost_change"]
    for row in direct.itertuples(index=False):
        lines.append(
            f"| {row.policy} | {row.block_days} | {row.point_total_difference_eur:+.2f} | "
            f"[{row.pointwise_percentile_95_lower_eur:+.2f}, {row.pointwise_percentile_95_upper_eur:+.2f}] | "
            f"[{row.max_t_simultaneous_95_lower_eur:+.2f}, {row.max_t_simultaneous_95_upper_eur:+.2f}] |"
        )
    lines += [
        "",
        "## Validation and limits",
        "",
        f"- {v3.N_HOURS:,} hourly rows, {len(v3.POLICIES)} policies, and {solver_diagnostics['lp_plans']:,} LP plans were validated. Planned terminal SOC was checked in {terminal_stats['scenario_terminal_checks']:,} plan-scenarios; the maximum absolute equality residual was {terminal_stats['max_terminal_gap_kwh']:.3g} kWh (tolerance {TERMINAL_TOLERANCE_KWH:g} kWh).",
        f"- Solver diagnostics: maximum primary-objective gap {solver_diagnostics['max_primary_objective_gap_eur']:.3g} EUR per plan; maximum first-action nonanticipativity gap {solver_diagnostics['max_nonanticipativity_action_gap_kw']:.3g} kW.",
        "- This condition asks how the same rolling controller behaves when each *plan* may not consume net modeled inventory over its 24-hour horizon. It does not establish that the current LP is the correct economic boundary rule, that the receding-horizon realized path is terminal-neutral, or that initial stored energy has zero value.",
        "- The no-battery policy is not inventory-matched physically. PV/load unit and interval semantics, battery installation/aging validation, retail tariff/settlement, and any real bill remain unresolved. Do not call these modeled-cost differences savings.",
        "- Reproduce with `python3 src/revision_receding_horizon_full_horizon_v3_terminal_balanced.py --preflight-only`, then `--smoke`, then `--run-full`; resume only an interrupted run using `--resume`.",
        "",
    ]
    return "\n".join(lines)


def _validate_final_bundle(protocol_sha256: str, expected_manifest_sha: str | None = None) -> dict[str, Any]:
    manifest_path = FINAL / "manifest.json"
    if not FINAL.is_dir() or FINAL.is_symlink() or not manifest_path.is_file():
        raise RuntimeError("completed final bundle is missing or symlinked")
    if expected_manifest_sha and sha256(manifest_path) != expected_manifest_sha:
        raise RuntimeError("final bundle manifest differs from completed checkpoint")
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("protocol_sha256") != protocol_sha256 or manifest.get("version") != "receding_horizon_full_horizon_v3_terminal_balanced_v1":
        raise RuntimeError("final bundle protocol/version mismatch")
    outputs = manifest.get("outputs", {})
    expected_names = {
        "receding_horizon_hourly.csv", "receding_horizon_summary.csv", "receding_horizon_bootstrap.csv",
        "paired_terminal_change_bootstrap.csv", "analysis.md",
    }
    if set(outputs) != expected_names or {p.name for p in FINAL.iterdir()} != expected_names | {"manifest.json"}:
        raise RuntimeError("final bundle has missing or unexpected artifacts")
    for name, metadata in outputs.items():
        path = FINAL / name
        if not path.is_file() or sha256(path) != metadata["sha256"] or path.stat().st_size != int(metadata["bytes"]):
            raise RuntimeError(f"final artifact hash/size mismatch: {name}")
    hourly = pd.read_csv(FINAL / "receding_horizon_hourly.csv")
    v3._validate_hourly(hourly, full_panel=True)
    summary = pd.read_csv(FINAL / "receding_horizon_summary.csv")
    _assert_summary_matches(summary, v3._summary(hourly))
    if len(pd.read_csv(FINAL / "receding_horizon_bootstrap.csv")) != len(v3.CONTRASTS) * len(v3.BLOCK_DAYS):
        raise RuntimeError("final internal policy bootstrap row-count mismatch")
    paired = pd.read_csv(FINAL / "paired_terminal_change_bootstrap.csv")
    expected_rows = (len(v3.POLICIES) + len(v3.CONTRASTS)) * len(v3.BLOCK_DAYS)
    if len(paired) != expected_rows:
        raise RuntimeError("final paired sensitivity bootstrap row-count mismatch")
    return {"manifest": manifest, "manifest_sha256": sha256(manifest_path), "hourly_rows": len(hourly), "paired_rows": len(paired)}


def _finalize(contract: dict[str, Any], state: dict[str, Any], protocol_sha256: str) -> dict[str, Any]:
    if FINAL.exists() or FINAL.is_symlink():
        verified = _validate_final_bundle(protocol_sha256, state.get("final_manifest_sha256"))
        state["status"] = "complete"
        state["final_manifest_sha256"] = verified["manifest_sha256"]
        _atomic_json(CHECKPOINT, state)
        return verified
    for orphan in OUT.glob(".final_stage_*"):
        if orphan.is_dir() and not orphan.is_symlink():
            shutil.rmtree(orphan)
        else:
            raise RuntimeError(f"unexpected finalization artifact: {orphan}")

    hourly = pd.read_csv(PROGRESS_CSV)
    if len(hourly) != v3.N_HOURS:
        raise AssertionError("progress CSV is not a complete 8,568-hour panel")
    v3._validate_hourly(hourly, full_panel=True)
    if list(hourly.columns) != HOURLY_COLUMNS:
        raise AssertionError("progress CSV column contract changed")
    maxima = _compare_common_outputs(hourly, contract["baseline_hourly"])
    if maxima and max(maxima.values()) > 1e-12:
        raise AssertionError("common baseline inputs/no-battery path changed")
    summary = v3._summary(hourly)
    baseline_summary = pd.read_csv(v3.OUT / "receding_horizon_summary.csv")
    _assert_summary_matches(baseline_summary, v3._summary(contract["baseline_hourly"]))
    internal_bootstrap = v3._bootstrap(hourly)
    paired = paired_helper.paired_sensitivity_bootstrap(
        contract["baseline_hourly"], {"terminal_balanced": hourly},
        block_days=v3.BLOCK_DAYS, replicates=v3.BOOTSTRAP_REPLICATES, seed=v3.BOOTSTRAP_SEED,
    )
    terminal_stats = state["terminal_constraint_stats"]
    solver_diagnostics = state["solver_diagnostics"]
    expected_plans = v3.N_HOURS * (len(v3.POLICIES) - 1)
    expected_scenario_checks = v3.N_HOURS * 27
    if solver_diagnostics.get("lp_plans") != expected_plans or terminal_stats.get("lp_plans") != expected_plans:
        raise AssertionError("full run LP-plan total differs from 68,544")
    if terminal_stats.get("scenario_terminal_checks") != expected_scenario_checks:
        raise AssertionError("full run terminal constraint count differs from 231,336")
    if terminal_stats.get("max_terminal_gap_kwh", math.inf) > TERMINAL_TOLERANCE_KWH:
        raise AssertionError("full run exceeded terminal SOC equality tolerance")
    if solver_diagnostics.get("max_nonanticipativity_action_gap_kw", math.inf) > v3.solver.ACTION_TOL_KW:
        raise AssertionError("full run violated scenario first-action nonanticipativity")
    allowed_primary_gap = float(solver_diagnostics["max_primary_tolerance_eur"]) + v3.solver.PRIMARY_GAP_CHECK_EUR + 1e-12
    if solver_diagnostics.get("max_primary_objective_gap_eur", math.inf) > allowed_primary_gap:
        raise AssertionError("full run exceeded the declared primary-objective tolerance")
    _assert_bootstrap(paired, baseline_summary, summary)
    if len(internal_bootstrap) != len(v3.CONTRASTS) * len(v3.BLOCK_DAYS):
        raise AssertionError("balanced-path policy bootstrap is incomplete")
    expected_versions = contract["forecast_versions_expected"]
    if state["forecast_versions"] != expected_versions:
        raise AssertionError("full-run forecast versions differ from the frozen baseline")

    stage = Path(tempfile.mkdtemp(prefix=".final_stage_", dir=OUT))
    try:
        paths = {
            "receding_horizon_hourly.csv": stage / "receding_horizon_hourly.csv",
            "receding_horizon_summary.csv": stage / "receding_horizon_summary.csv",
            "receding_horizon_bootstrap.csv": stage / "receding_horizon_bootstrap.csv",
            "paired_terminal_change_bootstrap.csv": stage / "paired_terminal_change_bootstrap.csv",
            "analysis.md": stage / "analysis.md",
        }
        hourly.to_csv(paths["receding_horizon_hourly.csv"], index=False, float_format="%.10g")
        summary.to_csv(paths["receding_horizon_summary.csv"], index=False, float_format="%.10g")
        internal_bootstrap.to_csv(paths["receding_horizon_bootstrap.csv"], index=False, float_format="%.10g")
        paired.to_csv(paths["paired_terminal_change_bootstrap.csv"], index=False, float_format="%.10g")
        paths["analysis.md"].write_text(_build_analysis(baseline_summary, summary, paired, terminal_stats, solver_diagnostics), encoding="utf-8")
        read_hourly = pd.read_csv(paths["receding_horizon_hourly.csv"])
        v3._validate_hourly(read_hourly, full_panel=True)
        read_summary = pd.read_csv(paths["receding_horizon_summary.csv"])
        _assert_summary_matches(read_summary, v3._summary(read_hourly))
        read_internal_bootstrap = pd.read_csv(paths["receding_horizon_bootstrap.csv"])
        read_paired = pd.read_csv(paths["paired_terminal_change_bootstrap.csv"])
        if len(read_internal_bootstrap) != 22 or len(read_paired) != 40:
            raise AssertionError("staged CSV readback row counts failed")
        _assert_bootstrap(read_paired, baseline_summary, read_summary)

        output_metadata = {
            name: _artifact_meta(path, len(pd.read_csv(path)) if path.suffix == ".csv" else None)
            for name, path in paths.items()
        }
        chunk_hashes = [{key: chunk[key] for key in (
            "panel_start_offset", "panel_end_offset_exclusive", "rows", "sha256", "start_byte", "end_byte"
        )} for chunk in state["chunks"]]
        manifest = {
            "version": "receding_horizon_full_horizon_v3_terminal_balanced_v1",
            "scope": "Separate cyclic planning-boundary sensitivity under frozen full-horizon v3; no forecast refit or external data.",
            "protocol_sha256": protocol_sha256,
            "baseline_v3_manifest_sha256": contract["manifest_sha256"],
            "input_sha256": contract["input_hashes"],
            "source_sha256": state["protocol"]["source_sha256"],
            "panel": {"hours": v3.N_HOURS, "complete_days": v3.N_DAYS, "start_index": v3.T_START, "end_index": v3.T_END,
                      "start_timestamp": str(hourly.timestamp.iloc[0]), "end_timestamp": str(hourly.timestamp.iloc[-1])},
            "policies": list(v3.POLICIES),
            "terminal_condition": {
                "equation": "planned SOC at horizon end equals origin SOC",
                "applied_to": "every optimized 24-hour LP plan and each deterministic/scenario LP trajectory",
                "checked_plan_count": terminal_stats["lp_plans"],
                "checked_scenario_plan_count": terminal_stats["scenario_terminal_checks"],
                "max_abs_residual_kwh": terminal_stats["max_terminal_gap_kwh"],
                "tolerance_kwh": TERMINAL_TOLERANCE_KWH,
                "realized_year_end_soc_is_not_constrained": True,
            },
            "unchanged_v3_contract": {
                "objective": "modeled wholesale-price import cost plus throughput proxy; existing numerical lexicographic first-action tie-break",
                "horizon_hours": v3.H,
                "forecast_paths_frozen": True,
                "forecast_versions_by_variable": state["forecast_versions"],
                "first_action_only_executed": True,
                "realized_soc_carried_forward_and_plan_resolved_hourly": True,
                "scenario_construction_and_seed_unchanged": True,
                "no_battery_soc": "constant ledger placeholder; not a physical endpoint",
            },
            "solver_diagnostics": solver_diagnostics,
            "paired_bootstrap": {
                "method": "existing paired non-circular moving-block bootstrap of complete daily differences",
                "block_days": list(v3.BLOCK_DAYS), "replicates": v3.BOOTSTRAP_REPLICATES,
                "seed_by_block_days": {str(days): v3.BOOTSTRAP_SEED + days for days in v3.BLOCK_DAYS},
                "families": {"policy_cost_change": len(v3.POLICIES), "policy_contrast_change": len(v3.CONTRASTS)},
                "max_t_simultaneous_within_family_and_block_length": True,
                "not_adjusted_across_families_or_block_lengths": True,
                "single_site_year_and_frozen_forecast_conditioning": True,
            },
            "checkpointing": {
                "complete_24_hour_chunks": len(chunk_hashes),
                "chunk_records": chunk_hashes,
                "header_sha256": state["header_sha256"],
                "atomic_checkpoint_and_chunk_hashes_verified": True,
                "only_current_incomplete_day_can_be_replayed": True,
            },
            "validation": {
                "pre_run_smoke": state["smoke_validation"],
                "common_input_and_no_battery_max_abs_differences": maxima,
                "hourly_rows": len(read_hourly), "summary_rows": len(read_summary),
                "internal_policy_bootstrap_rows": len(read_internal_bootstrap), "paired_bootstrap_rows": len(read_paired),
                "readback_physical_balance_soc_cost_hash_and_interval_checks_passed": True,
                "protected_outputs_and_checkpoints_unchanged": True,
            },
            "environment": {"python": platform.python_version(), "numpy": np.__version__, "pandas": pd.__version__, "scipy": scipy.__version__},
            "elapsed_seconds": round(float(state["elapsed_seconds"]), 3),
            "outputs": output_metadata,
            "limits": [
                "a planning-boundary sensitivity, not a validated real-world terminal valuation rule",
                "does not guarantee realized end-of-year SOC equals initial SOC",
                "no-battery SOC is only a ledger placeholder and is not physically inventory-matched",
                "does not establish an actual retail bill or bill savings",
                "single site-year; no inference to other years/sites",
                "no forecast training, selection, or forecast-generation uncertainty",
                "PV/load scale and interval semantics remain unresolved",
            ],
        }
        (stage / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8")
        os.rename(stage, FINAL)
    finally:
        if stage.exists():
            shutil.rmtree(stage, ignore_errors=True)
    verified = _validate_final_bundle(protocol_sha256)
    state["status"] = "complete"
    state["final_manifest_sha256"] = verified["manifest_sha256"]
    _atomic_json(CHECKPOINT, state)
    return verified


def _initialize_namespace(preflight: dict[str, Any], smoke: dict[str, Any]) -> dict[str, Any]:
    unexpected = {path.name for path in OUT.iterdir()} - {LOCK.name}
    if unexpected:
        raise RuntimeError(f"new output namespace is not empty: {sorted(unexpected)}")
    if WORK.exists() or WORK.is_symlink() or FINAL.exists() or FINAL.is_symlink():
        raise RuntimeError("new output namespace contains an unexpected work/final path")
    WORK.mkdir()
    header = _header_bytes()
    with PROGRESS_CSV.open("xb") as handle:
        handle.write(header)
        handle.flush()
        os.fsync(handle.fileno())
    state = _empty_checkpoint(preflight, smoke)
    _atomic_json(CHECKPOINT, state)
    return state


def _run_full(preflight: dict[str, Any], contract: dict[str, Any], *, resume: bool, smoke: dict[str, Any] | None = None) -> dict[str, Any]:
    if not resume:
        if OUT.exists() or OUT.is_symlink():
            raise FileExistsError(f"refusing to overwrite terminal-balanced namespace: {OUT}")
        if smoke is None:
            smoke = _run_smoke(contract)
        # Claim the versioned namespace exclusively before taking its lock.
        # If another process won the race, mkdir fails instead of reusing it.
        OUT.mkdir()
    with _exclusive_run_lock():
        if resume:
            if not CHECKPOINT.is_file() or CHECKPOINT.is_symlink():
                if FINAL.is_dir():
                    return _validate_final_bundle(preflight["protocol_sha256"])
                raise RuntimeError("resume requested but no valid checkpoint exists")
            state = json.loads(CHECKPOINT.read_text(encoding="utf-8"))
            if state.get("protocol_sha256") != preflight["protocol_sha256"] or state.get("protocol") != preflight["protocol"]:
                raise RuntimeError("current inputs/source hashes differ from checkpoint; refusing resume")
            if state.get("protected_snapshot") != preflight["protected_snapshot"]:
                raise RuntimeError("protected outputs/checkpoints differ from the checkpoint snapshot")
            if state.get("status") == "complete":
                verified = _validate_final_bundle(preflight["protocol_sha256"], state.get("final_manifest_sha256"))
                _verify_protected(state["protected_snapshot"], "completed-run verification")
                return verified
            progress = _validate_progress(PROGRESS_CSV, state, preflight["protocol_sha256"])
            del progress
        else:
            state = _initialize_namespace(preflight, smoke or {})

        if FINAL.exists():
            verified = _validate_final_bundle(preflight["protocol_sha256"], state.get("final_manifest_sha256"))
            state["status"] = "complete"
            state["final_manifest_sha256"] = verified["manifest_sha256"]
            _atomic_json(CHECKPOINT, state)
            _verify_protected(state["protected_snapshot"], "final-bundle recovery")
            return verified

        start_offset = int(state["next_panel_offset"])
        if start_offset < v3.N_HOURS:
            solver = v3.solver
            if start_offset:
                solver._DIAGNOSTICS = dict(state["solver_diagnostics"])
            else:
                solver.reset_diagnostics()
            stats = dict(state["terminal_constraint_stats"])
            lp_det = solver.build_lp(1)
            lp_scen = solver.build_lp(solver.S_SCEN)
            rng_started = time.monotonic()
            prior_elapsed = float(state["elapsed_seconds"])
            with _terminal_balance_solver(stats):
                for day_start in range(start_offset, v3.N_HOURS, 24):
                    free = shutil.disk_usage(ROOT).free
                    if free < RESERVE_BYTES + 8 * 1024 * 1024:
                        state["solver_diagnostics"] = solver.diagnostics()
                        state["terminal_constraint_stats"] = stats
                        state["elapsed_seconds"] = prior_elapsed + time.monotonic() - rng_started
                        _atomic_json(CHECKPOINT, state)
                        raise OSError("workspace reserve approached; complete-day checkpoint preserved for --resume")
                    day_end = min(day_start + 24, v3.N_HOURS)
                    if day_end - day_start != 24:
                        raise AssertionError("v3 panel unexpectedly ends with a partial day")
                    rows = _simulate_range(contract, state, day_start, day_end, lp_det, lp_scen)
                    state["solver_diagnostics"] = solver.diagnostics()
                    state["terminal_constraint_stats"] = dict(stats)
                    state["elapsed_seconds"] = prior_elapsed + time.monotonic() - rng_started
                    _save_daily_chunk(rows, state)
                    done = int(state["next_panel_offset"])
                    if done % 168 == 0 or done == v3.N_HOURS:
                        elapsed = max(float(state["elapsed_seconds"]), 1e-9)
                        speed = done / elapsed
                        remaining_minutes = (v3.N_HOURS - done) / speed / 60 if speed else math.inf
                        print(
                            f"terminal-balanced progress {done}/{v3.N_HOURS} hours; "
                            f"{speed:.1f} h/s; elapsed {elapsed/60:.1f} min; "
                            f"ETA {remaining_minutes:.1f} min",
                            flush=True,
                        )
            state["status"] = "simulation_complete"
            state["solver_diagnostics"] = solver.diagnostics()
            state["terminal_constraint_stats"] = stats
            state["elapsed_seconds"] = prior_elapsed + time.monotonic() - rng_started
            _atomic_json(CHECKPOINT, state)
        if int(state["next_panel_offset"]) != v3.N_HOURS:
            raise AssertionError("simulation did not reach the frozen panel endpoint")
        _verify_protected(state["protected_snapshot"], "pre-finalization check")
        result = _finalize(contract, state, preflight["protocol_sha256"])
        _verify_protected(state["protected_snapshot"], "terminal-balanced full run")
        print(json.dumps({
            "output_dir": str(FINAL),
            "manifest_sha256": result["manifest_sha256"],
            "hours": result["hourly_rows"],
            "paired_bootstrap_rows": result["paired_rows"],
            "elapsed_seconds": state["elapsed_seconds"],
            "protected_outputs_and_checkpoints_unchanged": True,
        }, indent=2, sort_keys=True), flush=True)
        return result


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    action = parser.add_mutually_exclusive_group(required=True)
    action.add_argument("--preflight-only", action="store_true")
    action.add_argument("--smoke", action="store_true")
    action.add_argument("--run-full", action="store_true")
    action.add_argument("--resume", action="store_true", help="resume only an interrupted run in this versioned namespace")
    args = parser.parse_args(argv)
    preflight, contract = _preflight(resume=args.resume)
    if args.preflight_only:
        print(json.dumps({
            "protocol_sha256": preflight["protocol_sha256"],
            "output_namespace": preflight["output_namespace"],
            "disk_budget": preflight["disk_budget"],
            "runtime_reference": preflight["runtime_reference"],
            "baseline_manifest_sha256": contract["manifest_sha256"],
            "baseline_hours": v3.N_HOURS,
            "protected_files_count": len(preflight["protected_snapshot"]),
            "run_writes_nothing": True,
        }, indent=2, sort_keys=True))
        return 0
    if args.smoke:
        before = preflight["protected_snapshot"]
        smoke = _run_smoke(contract)
        _verify_protected(before, "48-hour no-write smoke")
        print(json.dumps(smoke, indent=2, sort_keys=True))
        return 0
    if args.run_full:
        if OUT.exists() or OUT.is_symlink():
            raise FileExistsError(f"refusing to overwrite existing namespace: {OUT}; use --resume only for this run")
        smoke = _run_smoke(contract)
        _verify_protected(preflight["protected_snapshot"], "pre-run smoke")
        if not smoke.get("passed"):
            raise AssertionError("pre-run smoke failed")
        _run_full(preflight, contract, resume=False, smoke=smoke)
        return 0
    if args.resume:
        _run_full(preflight, contract, resume=True)
        return 0
    raise AssertionError("unhandled CLI action")


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Audit terminal-SOC accounting in frozen receding-horizon v3 outputs.

This is a bounded accounting diagnostic, not an optimizer rerun. It verifies
pinned v3 artifacts, reconciles serialized SOC changes with aggregate battery
flows, and reports unadjusted modeled-cost contrasts. It assigns no monetary
value to terminal inventory.

Run from the repository root:
    python3 src/revision_terminal_inventory_audit.py

The script refuses to overwrite its versioned output directory.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Iterable

ROOT = Path(__file__).resolve().parents[1]
V3_DIR = ROOT / "results" / "revision" / "receding_horizon_full_horizon_v3"
OUT_DIR = ROOT / "results" / "revision" / "terminal_inventory_audit_v1"
PINNED_V3_MANIFEST_SHA256 = "15e7abb3646191ce2e39818ba5afcd6a7a23673722e804c672a5c82f401cd2b3"
EXPECTED_POLICIES = (
    "no_battery",
    "target_hour_persistence_det",
    "origin_persistence_det",
    "seven_day_mean_det",
    "hour_season_empirical_q50_det",
    "boosted_q50_det",
    "adaptive_q50_det",
    "adaptive_scenario",
    "clairvoyant_det",
)
SOC_FLOW_TOL_KWH = 1e-6
COST_RECONCILIATION_TOL_EUR = 1e-5


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def assert_output_path_unused(path: Path) -> None:
    """Fail closed for an existing file, directory, or symlink."""
    if path.exists() or path.is_symlink():
        raise FileExistsError(f"refusing to overwrite versioned output path: {path}")


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as stream:
        return list(csv.DictReader(stream))


def _verify_frozen_v3() -> tuple[dict, dict[str, str]]:
    manifest_path = V3_DIR / "manifest.json"
    manifest_hash = sha256_file(manifest_path)
    if manifest_hash != PINNED_V3_MANIFEST_SHA256:
        raise AssertionError(
            "frozen v3 manifest SHA-256 differs from the audited baseline: "
            f"{manifest_hash}"
        )
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if manifest.get("version") != "receding_horizon_full_horizon_v3":
        raise AssertionError("unexpected v3 manifest version")
    if tuple(manifest.get("policies", ())) != EXPECTED_POLICIES:
        raise AssertionError("v3 policy list differs from the pinned audit contract")

    hashes = {"manifest.json": manifest_hash}
    for name, expected in manifest["outputs"].items():
        path = V3_DIR / name
        actual = sha256_file(path)
        if actual != expected["sha256"] or path.stat().st_size != expected["bytes"]:
            raise AssertionError(f"frozen v3 output failed manifest verification: {name}")
        hashes[name] = actual
    required = {
        "design.md",
        "receding_horizon_hourly.csv",
        "receding_horizon_summary.csv",
        "receding_horizon_bootstrap.csv",
    }
    if set(manifest["outputs"]) != required:
        raise AssertionError("unexpected set of frozen v3 output artifacts")
    return manifest, hashes


def build_accounting_rows(
    summary_by_policy: dict[str, dict[str, str]],
    hourly_by_policy: dict[str, dict[str, float | int | None]],
    *,
    policy_order: Iterable[str],
    initial_soc_kwh: float,
    eta: float,
) -> list[dict[str, str | float | int]]:
    """Reconcile saved summaries and hourly aggregates into audit rows."""
    policies = tuple(policy_order)
    if set(summary_by_policy) != set(policies) or set(hourly_by_policy) != set(policies):
        raise AssertionError("policy rows do not match the declared v3 policy list")
    if "no_battery" not in policies:
        raise AssertionError("no-battery accounting baseline is required")
    no_battery_cost = float(summary_by_policy["no_battery"]["modeled_total_cost_eur"])
    rows: list[dict[str, str | float | int]] = []

    for policy in policies:
        summary = summary_by_policy[policy]
        hourly = hourly_by_policy[policy]
        n_hours = int(summary["hours"])
        if int(hourly["rows"]) != n_hours:
            raise AssertionError(f"hour count mismatch for {policy}")
        start_soc = float(summary["start_soc_kwh"])
        end_soc = float(summary["end_soc_kwh"])
        if not math.isclose(start_soc, initial_soc_kwh, abs_tol=1e-10, rel_tol=0.0):
            raise AssertionError(f"unexpected initial modeled SOC for {policy}")
        if not math.isclose(float(hourly["last_soc_kwh"]), end_soc, abs_tol=1e-10, rel_tol=0.0):
            raise AssertionError(f"hourly terminal SOC does not match summary for {policy}")

        charge = float(hourly["charge_kwh"])
        discharge = float(hourly["discharge_kwh"])
        hourly_cost = float(hourly["modeled_total_cost_eur"])
        summary_cost = float(summary["modeled_total_cost_eur"])
        summary_change = end_soc - start_soc
        flow_change = eta * charge - discharge / eta
        if abs(flow_change - summary_change) > SOC_FLOW_TOL_KWH:
            raise AssertionError(f"aggregate SOC transition does not reconcile for {policy}")
        if abs(float(summary["terminal_soc_change_kwh"]) - summary_change) > SOC_FLOW_TOL_KWH:
            raise AssertionError(f"saved terminal SOC change does not reconcile for {policy}")
        if abs(hourly_cost - summary_cost) > COST_RECONCILIATION_TOL_EUR:
            raise AssertionError(f"hourly and summary modeled cost do not reconcile for {policy}")
        if abs(charge - float(summary["charge_kwh"])) > COST_RECONCILIATION_TOL_EUR:
            raise AssertionError(f"hourly and summary charge do not reconcile for {policy}")
        if abs(discharge - float(summary["discharge_kwh"])) > COST_RECONCILIATION_TOL_EUR:
            raise AssertionError(f"hourly and summary discharge do not reconcile for {policy}")

        if policy == "no_battery":
            if abs(charge) > 1e-12 or abs(discharge) > 1e-12:
                raise AssertionError("no-battery path has nonzero battery actions")
            if abs(summary_change) > 1e-10:
                raise AssertionError("no-battery ledger placeholder is not unchanged")
            path_type = "ledger placeholder; no physical battery endpoint"
            depletion = 0.0
        else:
            path_type = "modeled battery path; SOC in model units"
            depletion = max(0.0, start_soc - end_soc)

        # Report the frozen summary metric after independently reconciling it
        # against serialized hourly costs; this also makes the baseline's
        # self-contrast exactly zero rather than a floating-point residual.
        cost = summary_cost

        rows.append({
            "policy": policy,
            "path_type": path_type,
            "hours": n_hours,
            "initial_soc_kwh": start_soc,
            "end_soc_kwh": end_soc,
            "terminal_soc_change_kwh": summary_change,
            "initial_minus_end_soc_kwh": depletion,
            "charge_kwh": charge,
            "discharge_kwh": discharge,
            "modeled_total_cost_eur": cost,
            "no_battery_minus_policy_modeled_cost_eur": no_battery_cost - cost,
        })
    return rows


def _load_hourly_aggregates(manifest: dict) -> dict[str, dict[str, float | int | None]]:
    policies = tuple(manifest["policies"])
    initial_t = int(manifest["panel"]["start_index"])
    expected_hours = int(manifest["panel"]["hours"])
    aggregates: dict[str, dict[str, float | int | None]] = {
        policy: {
            "rows": 0,
            "charge_kwh": 0.0,
            "discharge_kwh": 0.0,
            "modeled_total_cost_eur": 0.0,
            "last_soc_kwh": None,
        }
        for policy in policies
    }
    hourly_path = V3_DIR / "receding_horizon_hourly.csv"
    position = 0
    with hourly_path.open(newline="", encoding="utf-8") as stream:
        for row in csv.DictReader(stream):
            expected_t = initial_t + position
            if int(row["t"]) != expected_t:
                raise AssertionError("frozen v3 hourly index is not contiguous")
            for policy in policies:
                aggregate = aggregates[policy]
                aggregate["rows"] = int(aggregate["rows"]) + 1
                aggregate["charge_kwh"] = float(aggregate["charge_kwh"]) + float(row[f"{policy}_c"])
                aggregate["discharge_kwh"] = float(aggregate["discharge_kwh"]) + float(row[f"{policy}_d"])
                aggregate["modeled_total_cost_eur"] = float(aggregate["modeled_total_cost_eur"]) + float(row[f"{policy}_cost"])
                aggregate["last_soc_kwh"] = float(row[f"{policy}_soc"])
            position += 1
    if any(int(aggregate["rows"]) != expected_hours for aggregate in aggregates.values()):
        raise AssertionError("frozen v3 hourly row count does not match its manifest")
    return aggregates


def load_audit() -> tuple[dict, list[dict[str, str | float | int]], dict[str, str]]:
    """Verify frozen artifacts and return the v3 manifest, audit rows, and hashes."""
    manifest, hashes = _verify_frozen_v3()
    summary_rows = _read_csv(V3_DIR / "receding_horizon_summary.csv")
    summary_by_policy = {row["policy"]: row for row in summary_rows}
    if len(summary_rows) != len(EXPECTED_POLICIES):
        raise AssertionError("unexpected number of v3 summary rows")
    aggregates = _load_hourly_aggregates(manifest)
    physics = manifest["physics"]
    rows = build_accounting_rows(
        summary_by_policy,
        aggregates,
        policy_order=manifest["policies"],
        initial_soc_kwh=float(physics["initial_soc_kwh"]),
        eta=float(physics["efficiency_charge_and_discharge"]),
    )
    return manifest, rows, hashes


def _csv_bytes(rows: list[dict[str, str | float | int]]) -> bytes:
    from io import StringIO

    fields = (
        "policy",
        "path_type",
        "hours",
        "initial_soc_kwh",
        "end_soc_kwh",
        "terminal_soc_change_kwh",
        "initial_minus_end_soc_kwh",
        "charge_kwh",
        "discharge_kwh",
        "modeled_total_cost_eur",
        "no_battery_minus_policy_modeled_cost_eur",
    )
    buffer = StringIO(newline="")
    writer = csv.DictWriter(buffer, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({
            key: (format(value, ".12g") if isinstance(value, float) else value)
            for key, value in row.items()
        })
    return buffer.getvalue().encode("utf-8")


def _build_report(manifest: dict, rows: list[dict[str, str | float | int]], v3_hashes: dict[str, str]) -> str:
    by_policy = {str(row["policy"]): row for row in rows}
    battery_rows = [row for row in rows if row["policy"] != "no_battery"]
    depleted = [row for row in battery_rows if float(row["initial_minus_end_soc_kwh"]) > 1e-7]
    near_floor = [row for row in battery_rows if abs(float(row["end_soc_kwh"]) - float(manifest["physics"]["soc_min_kwh"])) < 1e-5]
    no_battery_cost = float(by_policy["no_battery"]["modeled_total_cost_eur"])
    contrasts = [float(row["no_battery_minus_policy_modeled_cost_eur"]) for row in battery_rows]
    lines = [
        "# Frozen v3 terminal-inventory accounting audit (v1)",
        "",
        "## Finding",
        "",
        f"The saved v3 panel contains {len(rows)} policies over {int(manifest['panel']['hours']):,} hours. The solver starts every ledger/model path at {float(manifest['physics']['initial_soc_kwh']):.3f} kWh, but each 24-hour LP constrains terminal planned SOC only to be at least {float(manifest['physics']['soc_min_kwh']):.2f} kWh; it does not require equality with the starting SOC.",
        "",
        f"Among the eight modeled battery paths, {len(near_floor)} end at the 0.24 kWh lower bound to saved-output precision and are about 0.96 kWh below their 1.2 kWh initial modeled SOC. Origin persistence ends at 1.054695 kWh, a 0.145305 kWh decline. The no-battery row has zero charge/discharge and a constant 1.2 kWh ledger placeholder; it has no physical battery endpoint and must not be read as a matched storage inventory.",
        "",
        "## Saved trajectories and unadjusted proxy-cost contrasts",
        "",
        "`No-battery minus policy` is the frozen modeled-proxy total for the no-battery row minus the policy's modeled-proxy total. A positive number means the battery policy's raw modeled proxy is lower in this run; it is not a bill saving or a terminal-inventory-adjusted contrast.",
        "",
        "| Policy | Start SOC (kWh) | End SOC (kWh) | Change (kWh) | Modeled proxy (€) | No-battery minus policy (€) |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            f"| {row['policy']} | {float(row['initial_soc_kwh']):.6f} | {float(row['end_soc_kwh']):.6f} | "
            f"{float(row['terminal_soc_change_kwh']):+.6f} | {float(row['modeled_total_cost_eur']):.6f} | "
            f"{float(row['no_battery_minus_policy_modeled_cost_eur']):+.6f} |"
        )
    lines += [
        "",
        f"Across the battery paths, the unadjusted modeled-cost contrasts range from €{min(contrasts):.6f} to €{max(contrasts):.6f} below the no-battery modeled proxy (including the small origin-persistence contrast). These are the frozen objective totals, not economic savings estimates.",
        "",
        "## What this does and does not establish",
        "",
        "- The serialized hourly charge/discharge totals reconcile with each saved terminal SOC change under the manifest's 0.95 efficiency within 1e-6 kWh; hourly cost sums reconcile with the frozen summary within 1e-5 EUR. The no-battery path's zero actions and unchanged ledger placeholder are confirmed from the hourly file.",
        "- The observed model-state direction is unambiguous: battery paths deplete their starting SOC, while the no-battery placeholder stays constant. Treating the initial stored energy as free can favor battery-path proxy costs; assigning a future value or replacement cost to lower terminal SOC would move those costs in the opposite direction. The net euro effect is not identified by these outputs.",
        "- No euro value is assigned to terminal SOC. The saved v3 files contain no terminal continuation rule, marginal inventory value, matched terminal-state counterfactual, or price/settlement rule for valuing stored energy at the boundary. PV/load physical units and interval meaning also remain unresolved, so SOC is reported as model-state arithmetic, not verified physical battery behavior.",
        "- A no-battery policy cannot be made physically inventory-matched by comparing its constant SOC ledger placeholder to a battery state. Closing the battery-versus-no-battery economic gate requires a declared common accounting boundary and documented initial/terminal inventory valuation or continuation rule, followed by a versioned revaluation or rerun. For battery-controller comparisons, a matched battery terminal-state condition can be tested separately; it is not equivalent to a physical no-battery endpoint.",
        "- The older `sensitivity_analyses.csv` terminal-SOC rows are a separate historical sensitivity and are not used as a v3 correction or valuation here.",
        "",
        "## Provenance and reproduction",
        "",
        "This is a read-only accounting audit: it reads the frozen v3 output set and writes only to its new versioned directory; no optimizer was run and no inventory valuation was performed. The script uses only the Python standard library:",
        "",
        "```bash",
        "python3 src/revision_terminal_inventory_audit.py",
        "```",
        "",
        f"Pinned v3 manifest SHA-256: `{v3_hashes['manifest.json']}`.",
        "",
        "| Frozen v3 artifact | SHA-256 |",
        "|---|---|",
    ]
    for name in sorted(v3_hashes):
        lines.append(f"| `{name}` | `{v3_hashes[name]}` |")
    lines += [""]
    return "\n".join(lines)


def write_audit(output_dir: Path = OUT_DIR) -> dict:
    manifest, rows, v3_hashes = load_audit()
    output_dir = Path(output_dir).resolve()
    if output_dir.parent != OUT_DIR.parent.resolve():
        raise ValueError("versioned audit outputs must remain under results/revision")
    assert_output_path_unused(output_dir)
    output_dir.mkdir(parents=True)
    table_path = output_dir / "policy_inventory_accounting.csv"
    report_path = output_dir / "audit.md"
    table_path.write_bytes(_csv_bytes(rows))
    report_path.write_text(_build_report(manifest, rows, v3_hashes), encoding="utf-8")

    _, after_hashes = _verify_frozen_v3()
    if after_hashes != v3_hashes:
        raise AssertionError("frozen v3 artifact hashes changed during the audit")

    manifest_path = output_dir / "manifest.json"
    audit_manifest = {
        "version": "terminal_inventory_audit_v1",
        "scope": "Read-only accounting reconciliation of frozen receding-horizon v3 SOC and modeled-cost outputs",
        "optimizer_rerun": False,
        "terminal_inventory_euro_value_assigned": False,
        "v3_manifest_sha256": v3_hashes["manifest.json"],
        "v3_artifact_sha256": v3_hashes,
        "checks": {
            "policy_rows": len(rows),
            "hourly_rows_per_policy": int(manifest["panel"]["hours"]),
            "soc_flow_tolerance_kwh": SOC_FLOW_TOL_KWH,
            "cost_reconciliation_tolerance_eur": COST_RECONCILIATION_TOL_EUR,
            "pinned_v3_manifest_and_recorded_output_hashes_verified": True,
            "frozen_v3_unchanged_during_audit": True,
            "no_battery_actions_zero": True,
            "no_battery_soc_is_placeholder": True,
        },
        "script_sha256": sha256_file(Path(__file__).resolve()),
        "outputs": {
            "audit.md": {"sha256": sha256_file(report_path), "bytes": report_path.stat().st_size},
            "policy_inventory_accounting.csv": {"sha256": sha256_file(table_path), "bytes": table_path.stat().st_size},
        },
    }
    manifest_path.write_text(json.dumps(audit_manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return audit_manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=OUT_DIR)
    args = parser.parse_args(argv)
    audit_manifest = write_audit(args.output_dir)
    print(json.dumps({
        "output_dir": str(args.output_dir.resolve()),
        "policies": audit_manifest["checks"]["policy_rows"],
        "hours": audit_manifest["checks"]["hourly_rows_per_policy"],
        "v3_manifest_sha256": audit_manifest["v3_manifest_sha256"],
        "terminal_inventory_euro_value_assigned": False,
    }, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

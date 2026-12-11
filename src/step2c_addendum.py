#!/usr/bin/env python3
"""No-fit STEP 2c post-processing of hash-verified STEP 2b forecast arrays.

The script consumes three completed runtime NPZ files and never imports/calls the
training runner. It writes only a compact addendum and compressed quantile panel.
"""
from __future__ import annotations

import argparse
import gzip
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT.parent / "step2b_runtime_reproduction"
OUT = ROOT / "results/step2c"
EXPECTED = {
    "pv": "55b6cdb3016a0482d081051646c60a7f7a47bbff732d352f4c3669ce6b381364",
    "load": "cb527359cb90ffdf7e61ce759d30b976c5d5f8d45cf83fd7effa96299dcf3bda",
    "price": "d3d3a50ec967cab6661e4e68f8ce28185db0e5f9d462b1345b458c4441458707",
}
VARS = ("pv", "load", "price")
HORIZONS = (1, 6, 12, 24)
NOMINAL = (0.50, 0.80, 0.90)
Q = np.round(np.arange(0.05, 1.0, 0.05), 2)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def validate_sources(runtime: Path, source_results: Path) -> tuple[dict[str, Path], dict[str, dict]]:
    paths, hashes = {}, {}
    for var in VARS:
        p = runtime / f"{var}_forecasts.npz"
        completion = json.loads((source_results / f"{var}_completion.json").read_text())
        actual = sha256(p)
        expected = EXPECTED[var]
        manifest_expected = completion["forecast_artifact_sha256"]
        match = actual == expected == manifest_expected
        paths[var] = p
        hashes[var] = {"expected_original_sha256": expected,
                       "completion_manifest_sha256": manifest_expected,
                       "regenerated_sha256": actual,
                       "matches_original_and_manifest": match,
                       "source_file": str(p.relative_to(ROOT.parent))}
        with np.load(p) as z:
            assert set(z.files) == {"raw", "adaptive_cqr", "empirical", "versions"}
            assert z["adaptive_cqr"].shape == (8592, 24, 19)
            assert np.isfinite(z["adaptive_cqr"]).all()
            assert np.all(np.diff(z["adaptive_cqr"], axis=-1) >= -1e-6)
    return paths, hashes


def interval_indices(level: float) -> tuple[int, int]:
    low_q = (1.0 - level) / 2.0
    lo = int(np.argmin(np.abs(Q - low_q)))
    hi = int(np.argmin(np.abs(Q - (1.0 - low_q))))
    assert np.isclose(Q[lo], low_q) and np.isclose(Q[hi], 1.0 - low_q)
    return lo, hi


def markdown_table(frame: pd.DataFrame, float_columns: tuple[str, ...] = ()) -> str:
    columns = list(frame.columns)
    lines = ["| " + " | ".join(columns) + " |",
             "| " + " | ".join(["---"] * len(columns)) + " |"]
    for _, row in frame.iterrows():
        cells = []
        for col in columns:
            value = row[col]
            if col in float_columns:
                value = f"{float(value):.6f}"
            cells.append(str(value))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def run(runtime: Path, source_results: Path, original_results: Path, out: Path) -> dict:
    paths, hashes = validate_sources(runtime, source_results)
    original_manifest = json.loads((original_results / "manifest.json").read_text())
    original_input_hash = original_manifest["input_model_columns_only_sha256"]
    assert original_input_hash == json.loads((source_results / "manifest.json").read_text())["input_model_columns_only_sha256"]
    # Keep the original STEP2b result panel authoritative if the exact artifacts do not match.
    exact = all(x["matches_original_and_manifest"] for x in hashes.values())
    label = "original_hash_match" if exact else "separate_deterministic_reproduction_hash_mismatch"
    frame = pd.read_csv(ROOT / "data/cleaned_2023_hourly.csv", parse_dates=["date"])
    assert len(frame) == 8760
    y_by_var = {"pv": frame.pv_kw.to_numpy()[168:],
                "load": frame.load_kw.to_numpy()[168:],
                "price": frame.price_eur_per_kwh.to_numpy()[168:]}
    dates = frame.date.iloc[168:].reset_index(drop=True)
    index = np.arange(168, 8760, dtype=int)
    rows = []
    forecasts = {}
    versions = {}
    for var in VARS:
        with np.load(paths[var]) as z:
            forecasts[var] = z["adaptive_cqr"].copy()
            versions[var] = z["versions"].copy()
    for var in VARS:
        values = forecasts[var]
        assert values.shape == (8592, 24, 19)
        for h in HORIZONS:
            lo_idx, hi_idx = 0, len(Q)-1
            pred = values[:, h-1, :]
            actual = y_by_var[var]
            origin = index-h
            origin_ts = frame.date.to_numpy()[origin]
            exported = pd.DataFrame({
                "target_timestamp": dates.astype(str),
                "target_index": index,
                "origin_timestamp": pd.to_datetime(origin_ts).astype(str),
                "origin_index": origin,
                "variable": var,
                "model": "adaptive_cqr",
                "horizon_h": h,
                "actual": actual,
                "actual_unit": "kW_working_scale" if var in ("pv", "load") else "EUR/kWh",
                **{f"q{int(round(q*100)):02d}": pred[:, j].astype(np.float32) for j, q in enumerate(Q)},
                "model_version": versions[var][:, h-1],
            })
            rows.append(exported)
    # Check coverage within output panel against frozen aggregate tables.
    panel = pd.concat(rows, ignore_index=True)
    coverage_rows = []
    for var in VARS:
        actual = y_by_var[var]
        for h in HORIZONS:
            pred = forecasts[var][:, h-1, :]
            for level in NOMINAL:
                li, ui = interval_indices(level)
                covered = (actual >= pred[:, li]) & (actual <= pred[:, ui])
                original = pd.read_csv(original_results / "coverage_width.csv")
                existing = original[(original.variable == var) & (original.model == "adaptive_cqr") &
                                    (original.horizon_h == h) & np.isclose(original.nominal, level)]
                if len(existing) == 1:
                    # Values here are source-of-truth diagnostics; for hash mismatch do not overwrite originals.
                    assert abs(covered.mean() - existing.coverage.iloc[0]) <= 1/8592 + 1e-12 or not exact
    # Construct PV strata table after independent export panel exists.
    coverage_rows = []
    for h in range(1, 25):
        pred = forecasts["pv"][:, h-1, :]
        actual = y_by_var["pv"]
        for level in NOMINAL:
            li, ui = interval_indices(level)
            covered = (actual >= pred[:, li]) & (actual <= pred[:, ui])
            for stratum, mask in (("PV-positive_daylight_proxy", actual > 0), ("PV-zero_night_proxy", actual == 0)):
                n = int(mask.sum())
                covered_n = int(np.sum(covered & mask))
                cv = covered_n/n
                coverage_rows.append({"variable":"pv", "model":"adaptive_cqr", "horizon_h":h,
                    "nominal":level, "stratum":stratum, "n":n, "covered_n":covered_n,
                    "coverage":cv, "coverage_error_pp":100*(cv-level),
                    "within_3pp":abs(cv-level)<=.030000000000001,
                    "lower_quantile":Q[li], "upper_quantile":Q[ui],
                    "actual_zero_and_lower_endpoint_zero_n":int(np.sum(mask & (actual==0) & (pred[:,li]==0)))})
    pv_table = pd.DataFrame(coverage_rows)
    assert len(pv_table) == 144
    # Quantile forecast panel is deliberately small and independent of model code.
    gz_path = out / "primary_quantile_forecasts_h01_h06_h12_h24.csv.gz"
    out.mkdir(parents=True, exist_ok=True)
    panel.to_csv(gz_path, index=False, compression={"method":"gzip", "compresslevel":9, "mtime":0}, float_format="%.9g")
    pv_path = out / "pv_positive_zero_coverage.csv"
    pv_table.to_csv(pv_path, index=False)
    scores = pd.read_csv(original_results / "scores.csv")
    pit = scores[(scores.model == "adaptive_cqr")][["variable","horizon_h","n","pit_ks_distance"]]
    pit = pit.sort_values(["variable", "horizon_h"])
    assert len(pit) == 72
    pit.to_csv(out / "primary_pit_ks_selected_horizons.csv", index=False)
    verdicts = pd.read_csv(original_results / "primary_calibration_verdicts.csv")
    verdicts["inclusive_coverage_pass"] = verdicts.max_abs_error_pp <= 3.0000000000001
    verdicts["pv_positive_all_levels_within_3pp"] = pd.Series([pd.NA]*len(verdicts), dtype="object")
    pvpos = pv_table[pv_table.stratum == "PV-positive_daylight_proxy"].groupby("horizon_h").within_3pp.all()
    for idx_v, row in verdicts[verdicts.variable == "pv"].iterrows():
        verdicts.loc[idx_v, "pv_positive_all_levels_within_3pp"] = bool(pvpos.loc[row.horizon_h])
        if not bool(pvpos.loc[row.horizon_h]):
            verdicts.loc[idx_v, "verdict"] = "passes the inclusive-coverage criterion; not conditionally calibrated" if bool(verdicts.loc[idx_v, "inclusive_coverage_pass"]) else "does not pass the inclusive-coverage criterion; not conditionally calibrated"
        else:
            verdicts.loc[idx_v, "verdict"] = "passes the inclusive-coverage criterion; PV-positive subgroup diagnostic is within ±3 pp" if bool(verdicts.loc[idx_v, "inclusive_coverage_pass"]) else "does not pass the inclusive-coverage criterion; PV-positive subgroup diagnostic is within ±3 pp"
    verdict_path = out / "primary_calibration_verdicts_step2c.csv"
    verdicts.to_csv(verdict_path, index=False)
    # Compare rerun coverage/CRPS/pinball against preserved STEP2b aggregate artifacts.
    deltas = []
    orig_scores = pd.read_csv(original_results / "scores.csv")
    orig_cov = pd.read_csv(original_results / "coverage_width.csv")
    try:
        import sys
        sys.path.insert(0, str(ROOT / "src"))
        import step2b_core as core
        for var in VARS:
            actual = y_by_var[var]
            for h in HORIZONS:
                pred = forecasts[var][:, h-1, :]
                computed = {"crps": float(core.crps(actual, pred).mean()),
                            "pinball_mean": float(core.pinball(actual, pred).mean())}
                old = orig_scores[(orig_scores.variable==var)&(orig_scores.model=="adaptive_cqr")&(orig_scores.horizon_h==h)].iloc[0]
                for metric, value in computed.items():
                    deltas.append({"variable":var,"horizon_h":h,"metric":metric,"original":float(old[metric]),"reproduction":value,"absolute_difference":abs(value-float(old[metric]))})
                for level in NOMINAL:
                    li, ui = interval_indices(level)
                    cv = float(((actual>=pred[:,li])&(actual<=pred[:,ui])).mean())
                    oldcv = float(orig_cov[(orig_cov.variable==var)&(orig_cov.model=="adaptive_cqr")&(orig_cov.horizon_h==h)&np.isclose(orig_cov.nominal,level)].coverage.iloc[0])
                    deltas.append({"variable":var,"horizon_h":h,"metric":f"coverage{int(level*100)}","original":oldcv,"reproduction":cv,"absolute_difference":abs(cv-oldcv)})
    except Exception as exc:
        raise RuntimeError(f"No-modeling metric comparison failed: {exc}") from exc
    delta_frame = pd.DataFrame(deltas)
    delta_path = out / "reproduction_vs_step2b_metrics.csv"
    delta_frame.to_csv(delta_path, index=False)
    report = out / "STEP2C_ADDENDUM.md"
    status = "original forecast artifact hashes match all completion manifests" if exact else "deterministic reproduction hashes differ; original STEP2b numbers and files remain authoritative and unchanged"
    report.write_text(f"""# STEP 2c addendum — forecast diagnostics and reproducible quantiles

**Provenance:** {status}. The frozen STEP 2b specification was replayed unchanged using the same source code, pinned requirements, seeds, input panel, and 8,592 targets. No new parameters or model changes were introduced. This file is a post-processing addendum; the original STEP 2b tables remain unchanged.

## PV coverage by realized-output stratum

`PV-positive_daylight_proxy` means target PV > 0; `PV-zero_night_proxy` means target PV == 0. These are outcome-conditioned proxies, not astronomical day/night labels or formal conditional-calibration groups. For each stratum, coverage is the empirical mean of `(actual >= lower) & (actual <= upper)`; exact equality at either boundary counts as covered. Forecasts are physically clipped at zero, so an exact-zero realization is included whenever the interval lower bound is zero (and the upper bound is nonnegative). This inclusive atom can raise pooled coverage without demonstrating calibration on positive-generation targets. The table `pv_positive_zero_coverage.csv` reports counts and the number of zero realizations with a zero lower endpoint.

There are 8,592 target hours per horizon; the retained panel contains {int((y_by_var['pv']>0).sum())} PV-positive and {int((y_by_var['pv']==0).sum())} exact-zero targets. The complete selected-horizon quantile export has {len(panel):,} rows.

{markdown_table(pv_table, ("coverage", "coverage_error_pp"))}

## Primary verdict wording

`primary_calibration_verdicts_step2c.csv` preserves the pooled inclusive-coverage boolean. A PV horizon is labelled **“passes the inclusive-coverage criterion; not conditionally calibrated”** if its pooled criterion passes but not all PV-positive coverages are within ±3 percentage points. The PV-positive diagnostic is descriptive and does not establish conditional calibration even when within tolerance.

## PIT KS distance

`primary_pit_ks_selected_horizons.csv` reports the existing randomized-generalized-PIT KS distance in all 72 variable/horizon combinations. It is descriptive only; no IID p-value is reported because the rolling-origin panel is temporally dependent.

{markdown_table(pit, ("pit_ks_distance",))}

## Forecast export

`primary_quantile_forecasts_h01_h06_h12_h24.csv.gz` contains all 19 adaptive-CQR quantiles q=.05:.05:.95, target timestamp, origin timestamp/index, actual value, units, model version, and horizon for PV, load, and price. It covers 8,592 targets per variable/horizon and is sufficient to recompute inclusive coverage independently. The NPZ files and fitted models are not included in the ZIP.

## Deterministic reproduction audit

`reproduction_hashes.json` records original expected, completion-manifest and regenerated NPZ SHA-256 values. **Hash status: {label}.** `reproduction_vs_step2b_metrics.csv` reports absolute differences in coverage, CRPS and pinball for each exported variable/horizon/level. If hashes differ, this reproduction is explicitly separate and no original STEP 2b number is replaced.
""", encoding="utf-8")
    (out / "reproduction_hashes.json").write_text(json.dumps({"hash_status":label,"all_exact_hashes_match":exact,"variables":hashes,"forecast_export_sha256":sha256(gz_path),"forecast_export_rows":len(panel),"quantiles":Q.tolist(),"horizons":list(HORIZONS),"npz_included_in_zip":False},indent=2)+"\n")
    artifacts = []
    for p in sorted(out.iterdir()):
        if p.is_file() and p.name != "artifact_manifest.csv":
            artifacts.append({"relative_path":p.relative_to(ROOT).as_posix(),"bytes":p.stat().st_size,"sha256":sha256(p)})
    pd.DataFrame(artifacts).to_csv(out / "artifact_manifest.csv",index=False)
    return {"hash_status":label,"all_exact_hashes_match":exact,"rows":len(panel),"gz_bytes":gz_path.stat().st_size,"eligible_step3_site_years":json.loads((ROOT/"results/step3/manifest.json").read_text())["eligible_external_site_years"]}


def main() -> int:
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime",type=Path,default=RUNTIME)
    parser.add_argument("--source-results",type=Path,default=ROOT/"results/step2b_reproduction")
    parser.add_argument("--original-results",type=Path,default=ROOT/"results/step2b")
    parser.add_argument("--output",type=Path,default=OUT)
    args=parser.parse_args()
    print(json.dumps(run(args.runtime,args.source_results,args.original_results,args.output),indent=2))
    return 0

if __name__=="__main__":
    raise SystemExit(main())

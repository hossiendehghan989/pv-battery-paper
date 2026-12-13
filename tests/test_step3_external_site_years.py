import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
import step3_external_site_years as step3  # noqa: E402


def test_current_step3_registry_has_no_eligible_site_year_and_all_required_gates_are_explicit():
    rows = step3.read_registry(ROOT / "data/external_sites/candidate_registry.csv")
    assessed = step3.assess(rows)
    assert len(rows) >= 3
    assert sum(int(row["eligible_site_years"]) for row in assessed) == 0
    for row in assessed:
        assert row["all_gates_pass"] == "false"
        assert row["unmet_gates"]
        assert set(row[gate] for gate in step3.REQUIRED_GATES) <= step3.ALLOWED
        statuses = set(row[gate] for gate in step3.REQUIRED_GATES)
        assert "unverified" not in statuses
        if "not_attempted" in statuses:
            assert "not attempted" in row["decision_reason"].lower()


def test_ukpn_source_level_pairing_and_market_path_do_not_close_archive_gates():
    rows = step3.read_registry(ROOT / "data/external_sites/candidate_registry.csv")
    ukpn = next(row for row in rows if row["candidate_id"] == "ukpn_pv")
    assert ukpn["paired_pv_load"] == "not_attempted"
    assert ukpn["same_market_official_day_ahead_price"] == "not_attempted"
    assert "Ofgem" in ukpn["decision_reason"]
    assert "NESO" in ukpn["decision_reason"]
    assessed = step3.assess([ukpn])[0]
    assert assessed["all_gates_pass"] == "false"
    assert assessed["eligible_site_years"] == "0"


def test_site_year_with_one_open_gate_is_not_eligible():
    row = {
        "candidate_id": "fixture",
        "candidate_description": "fixture",
        "region": "fixture",
        "candidate_site_years": "2",
        "source_url": "https://example.org/data",
        "evidence_file": "fixture.md",
        "decision_reason": "fixture",
        **{gate: "pass" for gate in step3.REQUIRED_GATES},
    }
    row["same_market_official_day_ahead_price"] = "not_attempted"
    row["decision_reason"] = "Not attempted: fixture reason."
    assessed = step3.assess([row])[0]
    assert assessed["all_gates_pass"] == "false"
    assert assessed["eligible_site_years"] == "0"
    assert assessed["unmet_gates"] == "same_market_official_day_ahead_price"


def test_step3_runner_writes_only_gate_artifacts(tmp_path):
    registry = ROOT / "data/external_sites/candidate_registry.csv"
    manifest = step3.run(registry, tmp_path / "results")
    assert manifest["eligible_external_site_years"] == 0
    assert manifest["all_candidates_not_eligible"]
    with (tmp_path / "results" / "external_site_year_gate_matrix.csv").open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert rows and all(r["eligible_site_years"] == "0" for r in rows)
    saved = json.loads((tmp_path / "results" / "manifest.json").read_text())
    assert "no forecasting" in saved["scope"]
    assert (tmp_path / "results" / "STEP3_GATE_REPORT.md").is_file()


def test_registry_rejects_unrecognized_gate_status(tmp_path):
    registry = tmp_path / "registry.csv"
    fields = list(step3.REQUIRED_COLUMNS)
    row = {field: "x" for field in fields}
    row.update({
        "candidate_id": "one",
        "candidate_site_years": "0",
        "source_url": "https://example.org/source",
        "evidence_file": "evidence.md",
        "decision_reason": "reason",
        **{gate: "pass" for gate in step3.REQUIRED_GATES},
    })
    row["units_semantics"] = "maybe"
    with registry.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerow(row)
    with pytest.raises(ValueError, match="invalid 'units_semantics' status"):
        step3.read_registry(registry)

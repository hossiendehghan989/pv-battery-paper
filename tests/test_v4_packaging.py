import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from v4_package_zip import build_zip  # noqa: E402


def test_zip_policy_excludes_python_artifacts_and_omitted_raw_sources(tmp_path):
    project = tmp_path / "project"
    (project / "src").mkdir(parents=True)
    (project / "src" / "tool.py").write_text("print('ok')\n", encoding="utf-8")
    (project / "src" / "__pycache__").mkdir()
    (project / "src" / "__pycache__" / "tool.cpython-312.pyc").write_bytes(b"bytecode")
    (project / ".pytest_cache" / "v" / "cache").mkdir(parents=True)
    (project / ".pytest_cache" / "v" / "cache" / "lastfailed").write_text("{}")
    (project / ".venv" / "bin").mkdir(parents=True)
    (project / ".venv" / "bin" / "python").write_text("placeholder")
    (project / "data" / "omie_official").mkdir(parents=True)
    (project / "data" / "omie_official" / "daily.1").write_text("raw")
    (project / "data").mkdir(exist_ok=True)
    (project / "data" / "Dataset.xlsx").write_bytes(b"raw workbook")
    (project / "data" / "external").mkdir(parents=True)
    (project / "data" / "external" / "manifest.csv").write_text("relative_path\n")
    (project / "data" / "external_sites" / "raw").mkdir(parents=True)
    (project / "data" / "external_sites" / "raw" / "candidate.csv").write_text("raw candidate data")
    (project / "results" / "information_value_ablation").mkdir(parents=True)
    (project / "results" / "information_value_ablation" / "superseded.csv.gz").write_bytes(b"duplicate")

    output = tmp_path / "deliverable.zip"
    count, _ = build_zip(project, output)

    with zipfile.ZipFile(output) as archive:
        names = set(archive.namelist())
    assert count == 2
    assert "project/src/tool.py" in names
    assert "project/data/external/manifest.csv" in names
    assert not any("__pycache__" in name or name.endswith(".pyc") for name in names)
    assert not any(".pytest_cache" in name or ".venv" in name for name in names)
    assert not any("omie_official" in name or name.endswith("Dataset.xlsx") for name in names)
    assert not any("external_sites/raw" in name for name in names)
    assert not any("results/information_value_ablation/" in name for name in names)

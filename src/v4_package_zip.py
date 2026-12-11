#!/usr/bin/env python3
"""Build clean project ZIPs with one enforced exclusion policy.

The source manifest and fetch utility are included, while raw external data,
Python caches/bytecode, environments, partial downloads, and nested ZIPs are
excluded. This is the project packaging entry point for all future step ZIPs.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import zipfile

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def excluded(relative: Path) -> bool:
    parts = relative.parts
    name = relative.name
    if any(part in {'.git', '.step2b_runtime', 'step2b_runtime', 'raw_attempts'} for part in parts):
        return True
    if name.endswith(('.pkl', '.tmp')) or name == 'porto_2023_head20.csv':
        return True
    if "__pycache__" in parts or name.endswith((".pyc", ".pyo", ".pyd")):
        return True
    if any(part in {".pytest_cache", ".mypy_cache", ".ruff_cache", ".coverage", "htmlcov"} for part in parts):
        return True
    if any(part in {".venv", "venv", "ENV"} or part.startswith(".venv-") for part in parts):
        return True
    if name in {".DS_Store", "Thumbs.db"} or name.endswith(".part"):
        return True
    if name.endswith(".zip"):
        return True
    # Raw sources are deliberately fetched on demand and verified by manifest.
    if parts[:2] == ("data", "omie_official"):
        return True
    if parts[:1] == ("data",) and name in {"Dataset.xlsx", "Dataset_v1.1.xlsx"}:
        return True
    # STEP 3 candidate raw files must never become review-package payloads.
    # Small registries, schemas and license/evidence text may live alongside
    # them under data/external_sites/, but raw measurements stay in raw/.
    if parts[:3] == ("data", "external_sites", "raw"):
        return True
    # The full deterministic replay is retained for local provenance; compact
    # Step 2c exports and hash/delta reports are the review deliverables.
    if parts[:2] == ("results", "step2b_reproduction"):
        return True
    if parts == ("results", "step2b_reproduction.log"):
        return True
    # The pre-final information-value ablation outputs are superseded by the
    # audited *_final directory and duplicate multi-megabyte CSV.GZ payloads.
    if parts[:2] == ("results", "information_value_ablation"):
        return True
    return False


def build_zip(project_root: str | Path, output: str | Path) -> tuple[int, int]:
    root = Path(project_root).resolve()
    destination = Path(output).resolve()
    if not root.is_dir():
        raise FileNotFoundError(f"Project root not found: {root}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    files = sorted(p for p in root.rglob("*") if p.is_file() and not excluded(p.relative_to(root)))
    count = 0
    with zipfile.ZipFile(destination, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for path in files:
            relative = path.relative_to(root)
            archive_name = Path(root.name) / relative
            archive.write(path, archive_name.as_posix())
            count += 1
    size = destination.stat().st_size
    if size > 25_000_000:
        destination.unlink()
        raise ValueError(f'Review ZIP exceeds strict 25 MB limit: {size} bytes')
    return count, size


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=PROJECT_ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    count, size = build_zip(args.root, args.output)
    print(f"Created {args.output}: files={count}, bytes={size}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

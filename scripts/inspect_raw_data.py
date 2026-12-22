#!/usr/bin/env python3
"""
Inspect raw datasets in data/raw/.

Usage (from repository root):
    python scripts/inspect_raw_data.py

Lists available files and, for CSV/JSON/Parquet files, prints schema summary.
Does not modify data. Safe to run with an empty data/raw/ directory.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
RAW_DATA_DIR = REPO_ROOT / "data" / "raw"

SUPPORTED_EXTENSIONS = {".csv", ".json", ".parquet", ".xlsx"}


def inspect_csv(path: Path) -> None:
    import pandas as pd

    df = pd.read_csv(path, nrows=5)
    print(f"  Rows (sample): {len(df)} shown, full count requires full read")
    print(f"  Columns ({len(df.columns)}): {list(df.columns)}")
    print(f"  Dtypes:\n{df.dtypes.to_string()}")
    print(f"  Sample rows:\n{df.head(3).to_string()}\n")


def inspect_json(path: Path) -> None:
    with path.open(encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        print(f"  Type: JSON array, length={len(data)}")
        if data:
            print(f"  First item keys: {list(data[0].keys()) if isinstance(data[0], dict) else type(data[0])}")
    elif isinstance(data, dict):
        print(f"  Type: JSON object, keys={list(data.keys())}")
    print()


def inspect_parquet(path: Path) -> None:
    import pandas as pd

    df = pd.read_parquet(path)
    print(f"  Rows: {len(df)}")
    print(f"  Columns ({len(df.columns)}): {list(df.columns)}")
    print(f"  Dtypes:\n{df.dtypes.to_string()}\n")


def main() -> int:
    print(f"Data inspection — {RAW_DATA_DIR}\n")

    if not RAW_DATA_DIR.exists():
        print("Directory does not exist. Create data/raw/ and add datasets.")
        return 1

    files = sorted(
        p for p in RAW_DATA_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTENSIONS
    )

    if not files:
        print("No supported data files found in data/raw/.")
        print(f"Supported extensions: {', '.join(sorted(SUPPORTED_EXTENSIONS))}")
        print("\nSee data/README.md for required fields and placement instructions.")
        return 0

    for path in files:
        print(f"--- {path.name} ---")
        ext = path.suffix.lower()
        try:
            if ext == ".csv":
                inspect_csv(path)
            elif ext == ".json":
                inspect_json(path)
            elif ext == ".parquet":
                inspect_parquet(path)
            elif ext == ".xlsx":
                import pandas as pd
                df = pd.read_excel(path, nrows=5)
                print(f"  Columns: {list(df.columns)}\n")
            else:
                print(f"  Skipping unsupported type: {ext}\n")
        except Exception as exc:
            print(f"  Error reading file: {exc}\n")

    print("Inspection complete. Map columns to internal schema in Phase 2.")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Tests for data preprocessing pipeline."""

import pandas as pd
import pytest

from ml.preprocessing.clean import clean_dataframe
from ml.preprocessing.inspect import discover_raw_files, run_inspection
from ml.preprocessing.mapping import ColumnMapping, SchemaMappingDocument, suggest_mappings
from ml.preprocessing.paths import RAW_DATA_DIR


def test_discover_raw_files_synthetic_package() -> None:
    files = discover_raw_files(RAW_DATA_DIR)
    names = {f.name for f in files}
    assert "ir_train.csv" in names
    assert "trains.json" in names
    assert len(files) >= 6


def test_run_inspection_synthetic_package() -> None:
    summary = run_inspection(RAW_DATA_DIR)
    assert summary.file_count >= 6
    assert summary.status in {"ok", "error"}
    ir_train = next(f for f in summary.files if f.filename == "ir_train.csv")
    assert ir_train.row_count == 20_000


def test_suggest_mappings_with_sample_columns() -> None:
    raw_cols = ["train_no", "stn_code", "STA", "ATA", "delay_minutes"]
    mappings = suggest_mappings("sample.csv", raw_cols)
    by_internal = {m.internal_column: m for m in mappings}
    assert by_internal["train_id"].original_column == "train_no"
    assert by_internal["station_id"].original_column == "stn_code"
    assert by_internal["current_delay"].original_column == "delay_minutes"


def test_clean_dataframe_derives_delay() -> None:
    df = pd.DataFrame(
        {
            "train_no": ["12627", "12627"],
            "stn_code": ["NDLS", "CNB"],
            "STA": ["2024-01-01 10:00:00", "2024-01-01 14:00:00"],
            "ATA": ["2024-01-01 10:15:00", "2024-01-01 14:30:00"],
        }
    )
    mapping_doc = SchemaMappingDocument(
        status="test",
        source_files=["test.csv"],
        column_mappings=[
            ColumnMapping("train_no", "train_id", "test.csv", "exact_alias"),
            ColumnMapping("stn_code", "station_id", "test.csv", "exact_alias"),
            ColumnMapping("STA", "scheduled_arrival", "test.csv", "exact_alias"),
            ColumnMapping("ATA", "actual_arrival", "test.csv", "exact_alias"),
        ],
        available_internal_fields=["train_id", "station_id", "scheduled_arrival", "actual_arrival"],
        missing_internal_fields=[],
        missing_required_for_eta=["station_sequence"],
        notes=[],
    )
    cleaned, report = clean_dataframe(df, mapping_doc, "test.csv")
    assert "current_delay" in cleaned.columns
    assert cleaned["current_delay"].iloc[0] == pytest.approx(15.0)
    assert report.output_rows == 2

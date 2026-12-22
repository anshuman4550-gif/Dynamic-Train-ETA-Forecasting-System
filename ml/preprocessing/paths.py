"""Repository path constants for the data pipeline."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
RAW_DATA_DIR = REPO_ROOT / "data" / "raw"
PROCESSED_DATA_DIR = REPO_ROOT / "data" / "processed"
SAMPLE_DATA_DIR = REPO_ROOT / "data" / "sample"
DATA_PACKAGE_README = REPO_ROOT / "data" / "DATA_README.md"

SUPPORTED_EXTENSIONS = {".csv", ".json", ".parquet", ".xlsx", ".xls"}

# Phase 2 artifacts
INSPECTION_REPORT_PATH = PROCESSED_DATA_DIR / "inspection_report.json"
SCHEMA_MAPPING_PATH = PROCESSED_DATA_DIR / "schema_mapping.json"
PROFILE_REPORT_PATH = PROCESSED_DATA_DIR / "profile_report.json"
QUALITY_REPORT_PATH = PROCESSED_DATA_DIR / "quality_report.json"
FEATURE_MANIFEST_PATH = PROCESSED_DATA_DIR / "feature_manifest.json"
CLEANED_DATA_PATH = PROCESSED_DATA_DIR / "train_movements_cleaned.parquet"

# Synthetic package paths (read-only sources)
ETA_TRAINING_SYNTHETIC_PATH = PROCESSED_DATA_DIR / "eta_training_synthetic.csv"
REALTIME_SIMULATION_PATH = PROCESSED_DATA_DIR / "realtime_simulation_sample.csv"
ETA_TRAINING_READY_PATH = PROCESSED_DATA_DIR / "eta_training_ready.csv"

IR_TRAIN_PATH = RAW_DATA_DIR / "ir_train.csv"
IR_TEST_PATH = RAW_DATA_DIR / "ir_test.csv"
IR_DATA_DICT_PATH = RAW_DATA_DIR / "ir_data_dictionary.csv"
TRAINS_JSON_PATH = RAW_DATA_DIR / "trains.json"
STATIONS_JSON_PATH = RAW_DATA_DIR / "stations.json"
SCHEDULES_JSON_PATH = RAW_DATA_DIR / "schedules.json"

# Documentation
DATA_DICTIONARY_PATH = REPO_ROOT / "docs" / "data_dictionary.md"
DATA_PROFILE_PATH = REPO_ROOT / "docs" / "data_profile.md"
DATA_GAP_REPORT_PATH = REPO_ROOT / "docs" / "data_gap_report.md"

SYNTHETIC_DISCLAIMER = (
    "SYNTHETIC / SIMULATED prototype data — NOT official Indian Railways operational data."
)

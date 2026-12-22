"""End-to-end data pipeline: inspect → profile → quality → model-ready → document."""

from __future__ import annotations

import logging
import sys

from ml.preprocessing.docs_generator import write_all_docs
from ml.preprocessing.eta_ready import prepare_eta_training_ready
from ml.preprocessing.inspect import inspection_to_dict, run_inspection, save_inspection_report
from ml.preprocessing.leakage import FEATURE_COLUMNS, PRIMARY_TARGET
from ml.preprocessing.mapping import build_mapping_from_inspection, save_schema_mapping
from ml.preprocessing.paths import (
    DATA_DICTIONARY_PATH,
    DATA_GAP_REPORT_PATH,
    DATA_PROFILE_PATH,
    ETA_TRAINING_READY_PATH,
    ETA_TRAINING_SYNTHETIC_PATH,
    FEATURE_MANIFEST_PATH,
    INSPECTION_REPORT_PATH,
    PROCESSED_DATA_DIR,
    PROFILE_REPORT_PATH,
    QUALITY_REPORT_PATH,
    SCHEMA_MAPPING_PATH,
)
from ml.preprocessing.profile import profile_synthetic_package, save_profile_report
from ml.preprocessing.quality import run_quality_checks, save_quality_report

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)


def run_pipeline() -> int:
    """Run Phase 2 pipeline on SIH26028 synthetic data package."""

    PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)

    if not ETA_TRAINING_SYNTHETIC_PATH.exists():
        logger.error("Missing primary dataset: %s", ETA_TRAINING_SYNTHETIC_PATH)
        return 1

    logger.info("Step 1: Inspecting raw CSV files...")
    inspection = run_inspection()
    save_inspection_report(inspection, INSPECTION_REPORT_PATH)
    logger.info("  %s", inspection.message)

    mapping_doc = build_mapping_from_inspection(inspection.files)
    save_schema_mapping(mapping_doc, SCHEMA_MAPPING_PATH)

    logger.info("Step 2: Profiling full synthetic package...")
    profile = profile_synthetic_package()
    save_profile_report(profile, PROFILE_REPORT_PATH)
    for ds in profile.datasets:
        logger.info("  %s: %s rows × %s cols", ds.name, f"{ds.row_count:,}", ds.column_count)

    logger.info("Step 3: Running data quality checks...")
    quality = run_quality_checks()
    save_quality_report(quality, QUALITY_REPORT_PATH)
    logger.info(
        "  Issues: %d total (%d warnings, %d errors)",
        quality.summary["total_issues"],
        quality.summary["warnings"],
        quality.summary["errors"],
    )

    logger.info("Step 4: Preparing model-ready dataset...")
    ready_df, manifest = prepare_eta_training_ready()
    logger.info("  Saved %s (%d rows × %d cols)", ETA_TRAINING_READY_PATH, len(ready_df), len(ready_df.columns))
    logger.info("  Features: %d | Target: %s", len(FEATURE_COLUMNS), PRIMARY_TARGET)
    logger.info("  Manifest: %s", FEATURE_MANIFEST_PATH)

    logger.info("Step 5: Writing documentation...")
    write_all_docs(profile, quality, DATA_PROFILE_PATH, DATA_DICTIONARY_PATH, DATA_GAP_REPORT_PATH)
    logger.info("  %s", DATA_PROFILE_PATH)
    logger.info("  %s", DATA_DICTIONARY_PATH)
    logger.info("  %s", DATA_GAP_REPORT_PATH)

    return 0


def main() -> None:
    sys.exit(run_pipeline())


if __name__ == "__main__":
    main()

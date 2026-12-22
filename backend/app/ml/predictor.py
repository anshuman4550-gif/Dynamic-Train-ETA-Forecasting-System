"""ML prediction wrapper — delegates to DynamicEtaEngine."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

from app.core.config import settings

logger = logging.getLogger(__name__)

# Ensure repo root on path for ml.* imports when running uvicorn from backend/
_REPO = settings.repo_root
if str(_REPO) not in sys.path:
    sys.path.insert(0, str(_REPO))

_engine = None
_engine_error: str | None = None


def get_eta_engine():
    """Lazy-load singleton DynamicEtaEngine."""
    global _engine, _engine_error
    if _engine is not None:
        return _engine
    if _engine_error is not None:
        raise RuntimeError(_engine_error)

    try:
        from ml.services.eta_engine import DynamicEtaEngine

        model_path = settings.ml_model_path
        if not model_path.exists():
            raise FileNotFoundError(f"Model not found: {model_path}")

        _engine = DynamicEtaEngine(model_path=model_path)
        logger.info("Loaded DynamicEtaEngine from %s", model_path)
        return _engine
    except Exception as exc:
        _engine_error = str(exc)
        logger.error("Failed to load ETA engine: %s", exc)
        raise


def is_model_loaded() -> bool:
    """Return whether the ML engine singleton is loaded (does not trigger load)."""
    return _engine is not None


def reset_engine() -> None:
    """Reset singleton (for tests)."""
    global _engine, _engine_error
    _engine = None
    _engine_error = None

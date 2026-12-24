"""Singleton loader for the trained food-freshness TFLite model."""

from __future__ import annotations

import logging
from pathlib import Path
from threading import Lock
from typing import Any

try:
    from ai_edge_litert.interpreter import Interpreter
except ImportError:  # Local fallback for platforms without LiteRT wheels (e.g., Intel macOS)
    import tensorflow as tf

    Interpreter = tf.lite.Interpreter  # type: ignore[assignment,misc]

from app.core.config import settings


logger = logging.getLogger(__name__)

_model: Any | None = None
_model_lock = Lock()
inference_lock = Lock()
_backend_root = Path(__file__).resolve().parents[2]


class ModelLoadError(RuntimeError):
    """Raised when the configured TFLite model cannot be loaded."""


def get_model() -> Any:
    """Load the configured TFLite interpreter once and return the cached instance.

    Raises:
        ModelLoadError: If the model file is missing or LiteRT cannot load it.
    """
    global _model

    if _model is not None:
        return _model

    with _model_lock:
        if _model is not None:
            return _model

        model_path = _resolve_model_path(settings.MODEL_PATH)
        if not model_path.is_file():
            raise ModelLoadError(f"Model file was not found: {model_path}")

        try:
            interpreter = Interpreter(model_path=str(model_path))
            interpreter.allocate_tensors()
            _model = interpreter
        except (OSError, ValueError, TypeError, RuntimeError) as exc:
            logger.exception("Unable to load food-freshness TFLite model")
            raise ModelLoadError(f"Failed to load model from: {model_path}") from exc

        logger.info("Loaded food-freshness TFLite model from %s", model_path)
        return _model


def _resolve_model_path(configured_path: str) -> Path:
    """Resolve relative model paths against the backend directory."""
    path = Path(configured_path).expanduser()
    return path if path.is_absolute() else _backend_root / path

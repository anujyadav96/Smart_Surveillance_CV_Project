import sys
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
if str(ROOT) not in sys.path:  # lets the backend import the ml_model package
    sys.path.insert(0, str(ROOT))

from ml_model.predict import ModelNotTrainedError, Predictor  # noqa: E402

from app.config import settings  # noqa: E402

_predictor: Predictor | None = None
_lock = threading.Lock()


def get_predictor() -> Predictor:
    global _predictor
    with _lock:
        if _predictor is None:
            _predictor = Predictor(settings.model_path, settings.confidence_threshold)
        return _predictor


def reset_predictor() -> None:
    global _predictor
    with _lock:
        _predictor = None


def model_info() -> dict | None:
    """Metadata + test-set metrics of the loaded model, or None if no model is trained yet."""
    try:
        return get_predictor().meta
    except ModelNotTrainedError:
        return None


__all__ = ["get_predictor", "reset_predictor", "model_info", "ModelNotTrainedError"]

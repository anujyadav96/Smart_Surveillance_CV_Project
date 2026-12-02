"""Inference + explainability. Used by the CLI and by the FastAPI backend."""
from __future__ import annotations

import sys
from pathlib import Path

import joblib
import numpy as np

try:  # works both as `ml_model.predict` (backend) and as a script
    from ml_model.preprocess import clean_text
except ImportError:  # pragma: no cover
    from preprocess import clean_text

DEFAULT_MODEL_PATH = Path(__file__).resolve().parent / "models" / "model.joblib"


class ModelNotTrainedError(RuntimeError):
    pass


class Predictor:
    def __init__(self, path: str | Path = DEFAULT_MODEL_PATH, threshold: float = 0.65):
        path = Path(path)
        if not path.exists():
            raise ModelNotTrainedError(f"No trained model at {path}. Run: python train.py")
        bundle = joblib.load(path)
        self.pipeline = bundle["pipeline"]
        self.meta = bundle["meta"]
        self.threshold = threshold
        self.vectorizer = self.pipeline.named_steps["tfidf"]
        self.clf = self.pipeline.named_steps["clf"]
        self.features = self.vectorizer.get_feature_names_out()
        self.weights = self._weights()

    def _weights(self) -> np.ndarray:
        """Per-word weight; positive pushes toward Real (class 1), negative toward Fake (class 0)."""
        if hasattr(self.clf, "coef_"):
            return np.asarray(self.clf.coef_[0])
        if hasattr(self.clf, "feature_log_prob_"):
            return np.asarray(self.clf.feature_log_prob_[1] - self.clf.feature_log_prob_[0])
        raise ValueError("Unsupported classifier for explanations")

    @property
    def model_name(self) -> str:
        return self.meta["model_name"]

    @property
    def model_version(self) -> str:
        return self.meta["model_version"]

    def _p_real(self, X) -> float:
        if hasattr(self.clf, "predict_proba"):
            return float(self.clf.predict_proba(X)[0][1])
        d = float(self.clf.decision_function(X)[0])  # not a calibrated probability: a squashed score
        return float(1.0 / (1.0 + np.exp(-d)))

    def predict(self, text: str, top_k: int = 10) -> dict:
        cleaned = clean_text(text)
        if len(cleaned.split()) < 3:
            raise ValueError("Not enough meaningful words to analyse after cleaning the text.")
        X = self.vectorizer.transform([cleaned])
        p_real = self._p_real(X)
        p_fake = 1.0 - p_real
        raw = "Real" if p_real >= 0.5 else "Fake"
        confidence = max(p_real, p_fake)
        if confidence < self.threshold:
            label = "Inconclusive"
        else:
            label = f"Likely {raw}"
        coo = X.tocoo()
        contrib = coo.data * self.weights[coo.col]
        order = np.argsort(-np.abs(contrib))[:top_k]
        keywords = [
            {"word": str(self.features[coo.col[i]]), "weight": round(float(contrib[i]), 4),
             "direction": "real" if contrib[i] > 0 else "fake"}
            for i in order
        ]
        return {
            "prediction": label,
            "raw_label": raw,
            "confidence": round(confidence * 100, 2),
            "probabilities": {"real": round(p_real * 100, 2), "fake": round(p_fake * 100, 2)},
            "keywords": keywords,
            "known_words": int(coo.nnz),
            "model_name": self.model_name,
            "model_version": self.model_version,
        }


if __name__ == "__main__":
    text = " ".join(sys.argv[1:]) or sys.stdin.read()
    print(Predictor().predict(text))

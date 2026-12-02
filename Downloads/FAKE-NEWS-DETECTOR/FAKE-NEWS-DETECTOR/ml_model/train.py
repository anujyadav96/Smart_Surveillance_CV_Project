"""Train, compare and save the fake-news classifier.

Usage (from the ml_model folder):
    python train.py --dataset kaggle --data-path dataset
    python train.py --dataset welfake --data-path dataset/WELFake_Dataset.csv
"""
from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression, PassiveAggressiveClassifier
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score, precision_score, recall_score)
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline

from preprocess import LABELS, SEED, build_dataset

MODEL_DIR = Path(__file__).resolve().parent / "models"


def make_pipeline(clf) -> Pipeline:
    # The vectoriser lives inside the pipeline, so it is fitted on training data only (no leakage).
    tfidf = TfidfVectorizer(max_features=50000, ngram_range=(1, 2), min_df=2, max_df=0.9, sublinear_tf=True)
    return Pipeline([("tfidf", tfidf), ("clf", clf)])


def candidates(seed: int = SEED) -> dict:
    return {
        "Logistic Regression": LogisticRegression(max_iter=1000, random_state=seed),
        "Multinomial Naive Bayes": MultinomialNB(),
        "Passive Aggressive": PassiveAggressiveClassifier(max_iter=1000, random_state=seed),
    }


def compute_metrics(y_true, y_pred) -> dict:
    return {
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "precision": float(precision_score(y_true, y_pred, average="macro", zero_division=0)),
        "recall": float(recall_score(y_true, y_pred, average="macro", zero_division=0)),
        "f1": float(f1_score(y_true, y_pred, average="macro", zero_division=0)),
        "confusion_matrix": confusion_matrix(y_true, y_pred, labels=[0, 1]).tolist(),
        "classification_report": classification_report(
            y_true, y_pred, labels=[0, 1], target_names=[LABELS[0], LABELS[1]], output_dict=True, zero_division=0
        ),
    }


def train_and_select(X_train, X_test, y_train, y_test, seed: int = SEED):
    """Fit every candidate, evaluate on the held-out set, pick the best by macro-F1 (tie: accuracy)."""
    results, fitted = {}, {}
    for name, clf in candidates(seed).items():
        pipe = make_pipeline(clf).fit(X_train, y_train)
        results[name] = compute_metrics(y_test, pipe.predict(X_test))
        fitted[name] = pipe
        print(f"{name:26s} acc={results[name]['accuracy']:.4f} f1={results[name]['f1']:.4f}")
    best = max(results, key=lambda n: (results[n]["f1"], results[n]["accuracy"]))
    return best, fitted[best], results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", choices=["kaggle", "welfake"], default="kaggle")
    ap.add_argument("--data-path", default="dataset")
    ap.add_argument("--welfake-fake-label", type=int, default=1,
                    help="Value of the label column that means FAKE in WELFake. Verify on a few rows!")
    ap.add_argument("--sample", type=int, default=None, help="Optional row limit for quick experiments")
    ap.add_argument("--seed", type=int, default=SEED)
    args = ap.parse_args()

    print("Loading and cleaning dataset ...")
    df, (X_train, X_test, y_train, y_test) = build_dataset(
        args.dataset, args.data_path, args.welfake_fake_label, args.sample, seed=args.seed)
    print(f"Rows after cleaning: {len(df)} | train={len(X_train)} test={len(X_test)} | "
          f"fake={(df.label == 0).sum()} real={(df.label == 1).sum()}")

    best_name, best_pipe, results = train_and_select(X_train, X_test, y_train, y_test, args.seed)
    version = datetime.now(timezone.utc).strftime("v%Y%m%d-%H%M%S")
    meta = {
        "model_name": best_name,
        "model_version": version,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset": args.dataset,
        "n_samples": int(len(df)),
        "n_train": int(len(X_train)),
        "n_test": int(len(X_test)),
        "seed": args.seed,
        "metrics": results[best_name],
        "all_models": {k: {m: v[m] for m in ("accuracy", "precision", "recall", "f1")} for k, v in results.items()},
        "label_map": {"0": "Fake", "1": "Real"},
    }
    MODEL_DIR.mkdir(exist_ok=True)
    joblib.dump({"pipeline": best_pipe, "meta": meta}, MODEL_DIR / "model.joblib")
    (MODEL_DIR / "metrics.json").write_text(json.dumps(meta, indent=2))
    print(f"\nBest model: {best_name} ({version}) saved to {MODEL_DIR / 'model.joblib'}")


if __name__ == "__main__":
    main()

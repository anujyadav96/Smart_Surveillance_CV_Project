"""Re-evaluate the saved model on the same held-out split used for training.

Usage: python evaluate.py --dataset kaggle --data-path dataset
"""
from __future__ import annotations

import argparse
import json

import joblib
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import classification_report

from preprocess import SEED, build_dataset
from train import MODEL_DIR, compute_metrics


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dataset", choices=["kaggle", "welfake"], default="kaggle")
    ap.add_argument("--data-path", default="dataset")
    ap.add_argument("--welfake-fake-label", type=int, default=1)
    ap.add_argument("--sample", type=int, default=None)
    args = ap.parse_args()

    bundle = joblib.load(MODEL_DIR / "model.joblib")
    seed = bundle["meta"].get("seed", SEED)
    _, (_, X_test, _, y_test) = build_dataset(args.dataset, args.data_path, args.welfake_fake_label, args.sample, seed=seed)
    y_pred = bundle["pipeline"].predict(X_test)
    m = compute_metrics(y_test, y_pred)

    print(classification_report(y_test, y_pred, target_names=["Fake", "Real"], digits=4))
    print("Confusion matrix [[TN FP] [FN TP]] with Fake=0, Real=1:", m["confusion_matrix"])

    fig, ax = plt.subplots(figsize=(4, 4))
    ax.imshow(m["confusion_matrix"], cmap="Blues")
    for i in range(2):
        for j in range(2):
            ax.text(j, i, m["confusion_matrix"][i][j], ha="center", va="center")
    ax.set_xticks([0, 1], ["Fake", "Real"]); ax.set_yticks([0, 1], ["Fake", "Real"])
    ax.set_xlabel("Predicted"); ax.set_ylabel("Actual"); ax.set_title(bundle["meta"]["model_name"])
    fig.tight_layout(); fig.savefig(MODEL_DIR / "confusion_matrix.png", dpi=150)
    (MODEL_DIR / "evaluation_report.json").write_text(json.dumps(m, indent=2))
    print(f"Saved confusion_matrix.png and evaluation_report.json to {MODEL_DIR}")


if __name__ == "__main__":
    main()

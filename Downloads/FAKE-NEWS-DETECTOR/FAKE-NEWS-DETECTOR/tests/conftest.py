"""Shared fixtures.

NOTE: the model trained here uses a tiny SYNTHETIC corpus purely so the test-suite can exercise
the full pipeline offline. It is never saved into ml_model/models and is not the production model.
"""
import random
import sys
from pathlib import Path

import joblib
import mongomock
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "backend"))
sys.path.insert(0, str(ROOT / "ml_model"))

from fastapi.testclient import TestClient  # noqa: E402

REAL_WORDS = "ministry officials announced report committee statement according budget council spokesperson policy agency data survey court hearing".split()
FAKE_WORDS = "shocking hoax exposed secret conspiracy miracle banned truth unbelievable cover viral outrage scandal destroyed leaked insane".split()


def synthetic_frame(n=120, seed=0) -> pd.DataFrame:
    rnd = random.Random(seed)
    rows = []
    for i in range(n):
        label = i % 2
        pool = REAL_WORDS if label else FAKE_WORDS
        words = [rnd.choice(pool) for _ in range(30)] + [rnd.choice(REAL_WORDS + FAKE_WORDS) for _ in range(6)]
        rows.append({"text": " ".join(words) + f" item{i}", "label": label})
    return pd.DataFrame(rows)


@pytest.fixture(scope="session")
def trained_model_path(tmp_path_factory):
    from train import train_and_select
    from preprocess import prepare, split
    df = prepare(synthetic_frame())
    X_train, X_test, y_train, y_test = split(df)
    name, pipe, results = train_and_select(X_train, X_test, y_train, y_test)
    meta = {"model_name": name, "model_version": "v-test", "trained_at": "2026-01-01T00:00:00+00:00", "dataset": "synthetic-test",
            "n_samples": len(df), "n_train": len(X_train), "n_test": len(X_test), "seed": 42, "metrics": results[name],
            "all_models": {k: {m: v[m] for m in ("accuracy", "precision", "recall", "f1")} for k, v in results.items()}}
    path = tmp_path_factory.mktemp("model") / "model.joblib"
    joblib.dump({"pipeline": pipe, "meta": meta}, path)
    return path


@pytest.fixture()
def client(trained_model_path):
    from app.config import settings
    from app.database import mongo
    from app.middleware import rate_limit
    from app.main import app
    from app.services import ml_service

    mongo.set_client(mongomock.MongoClient())
    mongo.init_indexes()
    settings.model_path = str(trained_model_path)
    settings.rate_limit_enabled = False
    settings.google_factcheck_api_key = ""
    settings.admin_email = "admin@example.com"
    ml_service.reset_predictor()
    rate_limit.reset()
    with TestClient(app) as c:
        yield c


def register(client, email="user@example.com", name="Test User", password="Passw0rdX"):
    r = client.post("/api/auth/register", json={"name": name, "email": email, "password": password})
    assert r.status_code == 201, r.text
    return r.json()


@pytest.fixture()
def auth(client):
    data = register(client)
    return {"Authorization": f"Bearer {data['access_token']}"}


@pytest.fixture()
def admin_auth(client):
    data = register(client, email="admin@example.com", name="Admin")
    return {"Authorization": f"Bearer {data['access_token']}"}


FAKE_TEXT = "shocking hoax exposed secret conspiracy miracle banned truth unbelievable cover viral outrage scandal leaked insane"
REAL_TEXT = "ministry officials announced report committee statement according budget council spokesperson policy agency data survey"

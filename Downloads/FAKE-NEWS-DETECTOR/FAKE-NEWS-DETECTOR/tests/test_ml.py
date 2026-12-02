import pytest

from conftest import FAKE_TEXT, REAL_TEXT, synthetic_frame
from preprocess import clean_text, prepare, split


def test_clean_text_removes_urls_html_and_leaks():
    out = clean_text("WASHINGTON (Reuters) - <b>The</b> Ministry said https://x.com/a Featured image via Getty")
    assert "reuters" not in out and "http" not in out and "<b>" not in out
    assert "ministry" in out


def test_clean_text_handles_none_and_empty():
    assert clean_text(None) == ""
    assert clean_text("") == ""


def test_prepare_drops_duplicates_and_missing():
    df = synthetic_frame(20)
    import pandas as pd
    df = pd.concat([df, df.iloc[[0]], pd.DataFrame([{"text": None, "label": 0}])], ignore_index=True)
    out = prepare(df)
    assert out["text"].is_unique and out["text"].notna().all()


def test_split_is_reproducible_and_stratified():
    df = prepare(synthetic_frame(100))
    a = split(df)
    b = split(df)
    assert list(a[0].index) == list(b[0].index)
    assert abs(a[2].mean() - 0.5) < 0.1


def test_training_compares_three_models(trained_model_path):
    import joblib
    meta = joblib.load(trained_model_path)["meta"]
    assert set(meta["all_models"]) == {"Logistic Regression", "Multinomial Naive Bayes", "Passive Aggressive"}
    assert meta["metrics"]["accuracy"] > 0.9
    assert len(meta["metrics"]["confusion_matrix"]) == 2


def test_predict_fake_and_real(trained_model_path):
    from ml_model.predict import Predictor
    p = Predictor(trained_model_path, threshold=0.5)
    assert p.predict(FAKE_TEXT)["raw_label"] == "Fake"
    assert p.predict(REAL_TEXT)["raw_label"] == "Real"


def test_keywords_come_from_model_weights(trained_model_path):
    from ml_model.predict import Predictor
    r = Predictor(trained_model_path).predict(FAKE_TEXT)
    assert r["keywords"] and all(k["direction"] in ("real", "fake") for k in r["keywords"])
    assert r["keywords"][0]["direction"] == "fake"


def test_low_confidence_is_inconclusive(trained_model_path):
    from ml_model.predict import Predictor
    r = Predictor(trained_model_path, threshold=1.01).predict(FAKE_TEXT)
    assert r["prediction"] == "Inconclusive"


def test_too_short_text_rejected(trained_model_path):
    from ml_model.predict import Predictor
    with pytest.raises(ValueError):
        Predictor(trained_model_path).predict("the and of")


def test_missing_model_raises():
    from ml_model.predict import ModelNotTrainedError, Predictor
    with pytest.raises(ModelNotTrainedError):
        Predictor("/nonexistent/model.joblib")

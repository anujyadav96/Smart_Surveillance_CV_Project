"""Text cleaning and dataset loading for the Fake News Detector.

Label convention used everywhere in this project:  0 = Fake,  1 = Real.
"""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
from nltk.tokenize import wordpunct_tokenize
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS
from sklearn.model_selection import train_test_split

SEED = 42
LABELS = {0: "Fake", 1: "Real"}

# A fixed stop-word list keeps training and serving identical (no NLTK downloads needed).
STOPWORDS = frozenset(ENGLISH_STOP_WORDS)

# The Kaggle "Fake and Real News" dataset contains publisher give-aways such as
# "WASHINGTON (Reuters) -" in the real articles. A model can reach ~99% by learning
# these instead of writing style, so we strip them before training AND before predicting.
_DATELINE = re.compile(r"^\s*[A-Z][A-Za-z .,'/-]{1,40}\(\s*(?:reuters|ap|afp)\s*\)\s*[-\u2013\u2014]*\s*", re.I)
_LEAKS = [
    re.compile(r"\(\s*(?:reuters|ap|afp)\s*\)", re.I),
    re.compile(r"featured image via[^.\n]*", re.I),
    re.compile(r"(?:image|photo|screengrab) (?:via|by|credit)[^.\n]*", re.I),
    re.compile(r"21st century wire|getty images|read more:", re.I),
]
_URL = re.compile(r"https?://\S+|www\.\S+")
_HTML = re.compile(r"<[^>]+>")
_EMAIL = re.compile(r"\S+@\S+")
_NON_ALPHA = re.compile(r"[^a-z\s]")


def clean_text(text) -> str:
    """Lower-case, strip URLs/HTML/leaks, tokenise (NLTK) and drop stop-words."""
    if text is None or (isinstance(text, float) and pd.isna(text)):
        return ""
    text = str(text)
    text = _DATELINE.sub(" ", text)
    for pattern in _LEAKS:
        text = pattern.sub(" ", text)
    text = _URL.sub(" ", text)
    text = _HTML.sub(" ", text)
    text = _EMAIL.sub(" ", text)
    text = _NON_ALPHA.sub(" ", text.lower())
    tokens = [t for t in wordpunct_tokenize(text) if len(t) > 1 and t not in STOPWORDS]
    return " ".join(tokens)


def load_dataset(dataset: str, path: str, welfake_fake_label: int = 1) -> pd.DataFrame:
    """Return a DataFrame with columns ``text`` and ``label`` (0 fake / 1 real)."""
    p = Path(path)
    if dataset == "kaggle":
        fake, real = p / "Fake.csv", p / "True.csv"
        if not fake.exists() or not real.exists():
            raise FileNotFoundError(f"Fake.csv and True.csv must be inside {p}")
        df_f, df_r = pd.read_csv(fake), pd.read_csv(real)
        df_f["label"], df_r["label"] = 0, 1
        df = pd.concat([df_f, df_r], ignore_index=True)
    elif dataset == "welfake":
        if not p.is_file():
            raise FileNotFoundError(f"WELFake CSV not found: {p}")
        df = pd.read_csv(p)
        df["label"] = (df["label"] != welfake_fake_label).astype(int)
    else:
        raise ValueError("dataset must be 'kaggle' or 'welfake'")
    title = df.get("title", pd.Series([""] * len(df))).fillna("").astype(str)
    body = df.get("text", pd.Series([""] * len(df))).fillna("").astype(str)
    out = pd.DataFrame({"text": (title + " " + body).str.strip(), "label": df["label"].astype(int)})
    return out


def prepare(df: pd.DataFrame) -> pd.DataFrame:
    """Handle missing values, remove duplicates, clean text."""
    df = df.copy()
    df["text"] = df["text"].fillna("").astype(str)
    df = df[df["text"].str.strip().str.len() > 0]
    df = df.drop_duplicates(subset="text")
    df["clean"] = df["text"].map(clean_text)
    df = df[df["clean"].str.split().str.len() >= 5]
    df = df.drop_duplicates(subset="clean")
    return df.reset_index(drop=True)


def split(df: pd.DataFrame, test_size: float = 0.2, seed: int = SEED):
    """Stratified, reproducible split. Vectorisation happens later, on train only."""
    return train_test_split(
        df["clean"], df["label"], test_size=test_size, random_state=seed, stratify=df["label"]
    )


def build_dataset(dataset: str, path: str, welfake_fake_label: int = 1, sample: int | None = None,
                  test_size: float = 0.2, seed: int = SEED):
    df = prepare(load_dataset(dataset, path, welfake_fake_label))
    if sample and sample < len(df):
        df = df.sample(sample, random_state=seed).reset_index(drop=True)
    return df, split(df, test_size, seed)

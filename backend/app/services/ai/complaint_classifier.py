"""
Complaint triage: category + urgency.

Deliberately simple — a TF-IDF + linear classifier trained on a small
labelled seed set, with a keyword-based fallback so the feature degrades
gracefully instead of throwing if the model file is missing. This is the
right tool for a five-category text classification problem at this data
scale; reaching for a transformer here would add latency and hosting cost
without meaningfully improving on ~5-class accuracy.
"""
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

MODEL_PATH = Path(__file__).parent / "complaint_model.joblib"

URGENT_KEYWORDS = {
    "fire", "gas leak", "flooding", "flood", "spark", "electrocut",
    "trapped", "collapse", "smoke", "burst pipe", "security breach",
}

CATEGORY_KEYWORDS = {
    "plumbing": {"leak", "pipe", "tap", "drain", "water", "toilet", "flush", "sewage"},
    "electrical": {"power", "wiring", "spark", "short circuit", "electric", "fuse", "socket"},
    "security": {"guard", "gate", "cctv", "intruder", "theft", "stolen", "trespass", "unauthorized"},
    "housekeeping": {"garbage", "cleaning", "trash", "waste", "pest", "cockroach", "smell"},
}


def train(texts: list[str], categories: list[str]) -> dict:
    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(min_df=1, ngram_range=(1, 2))),
        ("clf", LogisticRegression(max_iter=1000)),
    ])
    pipeline.fit(texts, categories)
    joblib.dump(pipeline, MODEL_PATH)
    return {"n_train": len(texts), "classes": sorted(set(categories))}


def _load_model():
    if not MODEL_PATH.exists():
        return None
    return joblib.load(MODEL_PATH)


def _keyword_fallback(text: str) -> str:
    lower = text.lower()
    best_category, best_hits = "other", 0
    for category, keywords in CATEGORY_KEYWORDS.items():
        hits = sum(1 for kw in keywords if kw in lower)
        if hits > best_hits:
            best_category, best_hits = category, hits
    return best_category


def classify(text: str) -> dict:
    model = _load_model()
    category = model.predict([text])[0] if model is not None else _keyword_fallback(text)

    lower = text.lower()
    urgency = "high" if any(kw in lower for kw in URGENT_KEYWORDS) else (
        "medium" if category in {"plumbing", "electrical", "security"} else "low"
    )
    return {"category": category, "urgency": urgency}

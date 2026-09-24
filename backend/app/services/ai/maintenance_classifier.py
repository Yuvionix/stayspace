"""
Maintenance triage — category + priority.

Same architecture as the earlier complaint classifier (TF-IDF + linear
classifier, keyword fallback), retrained on maintenance categories instead
of the old 5-category complaint set. Kept as a separate model file/service
because maintenance and complaints are now separate concerns (repairs vs.
grievances) per the architecture doc, and their category sets genuinely
differ.
"""
from pathlib import Path

import joblib
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

MODEL_PATH = Path(__file__).parent / "maintenance_model.joblib"

EMERGENCY_KEYWORDS = {
    "fire", "gas leak", "flooding", "flood", "spark", "electrocut",
    "trapped", "collapse", "smoke", "burst pipe", "security breach", "major leak",
}

CATEGORY_KEYWORDS = {
    "plumbing": {"leak", "pipe", "tap", "drain", "water", "toilet", "flush", "sewage"},
    "electrical": {"power", "wiring", "spark", "short circuit", "electric", "fuse", "socket"},
    "internet": {"wifi", "internet", "router", "broadband", "connection"},
    "water": {"no water", "water supply", "water pressure", "tank"},
    "ac": {"ac", "air conditioner", "cooling", "compressor"},
    "appliance": {"fridge", "refrigerator", "washing machine", "geyser", "heater", "microwave"},
    "furniture": {"bed", "chair", "table", "wardrobe", "cupboard"},
    "structural": {"crack", "ceiling", "wall", "ceiling", "collapse", "structural"},
    "security": {"guard", "gate", "cctv", "intruder", "lock", "door lock"},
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
    if any(kw in lower for kw in EMERGENCY_KEYWORDS):
        priority = "emergency"
    elif category in {"plumbing", "electrical", "security", "water"}:
        priority = "high"
    elif category in {"ac", "appliance", "internet"}:
        priority = "normal"
    else:
        priority = "normal"
    return {"category": category, "priority": priority}

"""
Payment default risk scoring.

Trains a small, explainable logistic regression on payment-history features
(a lightweight, interpretable model deliberately chosen over something
heavier — the point is a defensible early-warning signal, not leaderboard
accuracy). Ships with a synthetic training set generated from a few
realistic rules (see scripts/seed.py) since there's no real payment history
yet; retraining on real data later is a drop-in swap, not a redesign.
"""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score

MODEL_PATH = Path(__file__).parent / "risk_model.joblib"

FEATURE_COLUMNS = [
    "months_as_member",
    "bills_last_6",
    "on_time_payments_last_6",
    "late_payments_last_6",
    "missed_payments_last_6",
    "avg_days_late",
]


def train(df: pd.DataFrame) -> dict:
    """df must contain FEATURE_COLUMNS + a 'defaulted_next' 0/1 label."""
    X = df[FEATURE_COLUMNS]
    y = df["defaulted_next"]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

    model = LogisticRegression(max_iter=1000, class_weight="balanced")
    model.fit(X_train, y_train)

    auc = roc_auc_score(y_test, model.predict_proba(X_test)[:, 1])
    joblib.dump(model, MODEL_PATH)
    return {"auc": auc, "n_train": len(X_train), "n_test": len(X_test)}


def _load_model():
    if not MODEL_PATH.exists():
        return None
    return joblib.load(MODEL_PATH)


def score(features: dict) -> int:
    """Returns a 0-100 risk score. Falls back to a simple heuristic if the
    model hasn't been trained yet (e.g. fresh clone before running seed)."""
    model = _load_model()
    row = pd.DataFrame([{c: features.get(c, 0) for c in FEATURE_COLUMNS}])

    if model is None:
        missed = features.get("missed_payments_last_6", 0)
        late = features.get("late_payments_last_6", 0)
        heuristic = min(100, missed * 30 + late * 10)
        return int(heuristic)

    proba = model.predict_proba(row)[0][1]
    return int(round(proba * 100))

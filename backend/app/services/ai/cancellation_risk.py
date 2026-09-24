"""
Booking cancellation / no-show risk.

Protects revenue on short-notice daily bookings specifically: a booking
made 1 day out by a first-time guest behaves very differently from a
monthly booking made 3 weeks out by a returning tenant. Trained on
synthetic data with the same "state the limitation plainly" approach as
the payment-risk model in billing — see scripts/seed.py.
"""
from pathlib import Path

import joblib
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import roc_auc_score

MODEL_PATH = Path(__file__).parent / "cancellation_model.joblib"

FEATURE_COLUMNS = ["lead_time_days", "is_daily_stay", "is_first_time_guest", "past_cancellations"]


def train(df: pd.DataFrame) -> dict:
    X = df[FEATURE_COLUMNS]
    y = df["cancelled"]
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
    model = _load_model()
    if model is None:
        # Heuristic fallback: short lead time + first-time guest is the classic no-show pattern
        risk = 0
        if features.get("lead_time_days", 30) <= 2:
            risk += 30
        if features.get("is_first_time_guest"):
            risk += 20
        if features.get("is_daily_stay"):
            risk += 15
        return min(100, risk)

    import pandas as pd
    row = pd.DataFrame([{c: features.get(c, 0) for c in FEATURE_COLUMNS}])
    proba = model.predict_proba(row)[0][1]
    return int(round(proba * 100))

"""
Short-horizon collections forecast.

A deliberately simple moving-average-with-trend forecast rather than a full
ARIMA/Prophet pipeline: with a handful of monthly collection totals (a young
society's actual data volume), a heavier time-series model would overfit
noise. This gives the committee a directional number, not a false-precision
one.
"""


def forecast_next_period(history: list[float]) -> dict:
    if not history:
        return {"forecast": 0.0, "basis": "no history"}
    if len(history) == 1:
        return {"forecast": history[0], "basis": "single data point"}

    diffs = [history[i] - history[i - 1] for i in range(1, len(history))]
    avg_trend = sum(diffs) / len(diffs)
    forecast = max(0.0, history[-1] + avg_trend)
    return {
        "forecast": round(forecast, 2),
        "basis": f"trend over last {len(history)} periods",
        "avg_period_over_period_change": round(avg_trend, 2),
    }

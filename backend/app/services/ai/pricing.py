"""
Dynamic pricing suggestion for rooms.

Deliberately a transparent, explainable rule (occupancy-driven multiplier
on the room's base rate) rather than a black-box model — a landlord needs
to trust *why* a price moved, and with one property's worth of data there
isn't enough volume for a learned model to outperform a clear rule anyway.
The rule: recent occupancy above ~70% nudges price up (demand is real),
below ~30% nudges it down (better to fill the room than leave it empty).
"""


def suggest_daily_rate(base_rate: float, recent_occupancy_rate: float) -> dict:
    if recent_occupancy_rate >= 0.85:
        multiplier, reason = 1.15, "high recent demand — room has been consistently booked"
    elif recent_occupancy_rate >= 0.70:
        multiplier, reason = 1.05, "demand is trending up"
    elif recent_occupancy_rate <= 0.20:
        multiplier, reason = 0.85, "low recent occupancy — a lower rate may fill it faster"
    elif recent_occupancy_rate <= 0.40:
        multiplier, reason = 0.95, "occupancy is a bit soft"
    else:
        multiplier, reason = 1.0, "occupancy is steady — no change suggested"

    suggested = round(base_rate * multiplier, -1)  # round to nearest 10
    return {
        "base_rate": base_rate,
        "suggested_rate": suggested,
        "occupancy_rate": round(recent_occupancy_rate, 2),
        "reason": reason,
    }


def suggest_monthly_rate(base_rate: float, recent_occupancy_rate: float) -> dict:
    # Monthly pricing should move more conservatively than daily —
    # tenants plan around it, so we cap the swing at ±8%.
    if recent_occupancy_rate >= 0.85:
        multiplier, reason = 1.08, "consistently full — room is underpriced for demand"
    elif recent_occupancy_rate <= 0.25:
        multiplier, reason = 0.92, "vacancy risk — a lower rate may attract longer-term tenants"
    else:
        multiplier, reason = 1.0, "occupancy is in a healthy range"

    suggested = round(base_rate * multiplier, -2)  # round to nearest 100
    return {
        "base_rate": base_rate,
        "suggested_rate": suggested,
        "occupancy_rate": round(recent_occupancy_rate, 2),
        "reason": reason,
    }

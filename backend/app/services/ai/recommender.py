"""
Unit recommendation for prospective tenants.

A newcomer filtering 20+ listings one by one is exactly the problem this
solves: score every available unit against their stated monthly budget and
preferences, and return a ranked shortlist with a plain-English reason for
each recommendation — not just a similarity score they can't interpret.
Scores against monthly_rent since leases are inherently monthly; a unit's
optional daily_rate (for short-stay lodge rooms) isn't part of this ranking.
"""


def score_unit(unit, budget: float, wants_ac: bool, wants_attached_bath: bool, wants_food: bool) -> dict:
    rate = unit.monthly_rent

    if rate > budget:
        return {"unit_id": unit.id, "score": 0, "fits_budget": False, "reasons": ["Over budget"]}

    reasons = []
    score = 100

    # Reward being comfortably under budget, not just barely under it
    budget_headroom = (budget - rate) / budget
    score += min(20, budget_headroom * 40)
    if budget_headroom > 0.15:
        reasons.append(f"₹{round(budget - rate)} under your budget")

    if wants_ac and unit.has_ac:
        score += 15
        reasons.append("Has AC")
    elif wants_ac and not unit.has_ac:
        score -= 10

    if wants_attached_bath and unit.has_attached_bath:
        score += 15
        reasons.append("Attached bathroom")
    elif wants_attached_bath and not unit.has_attached_bath:
        score -= 10

    if wants_food and unit.food_included:
        score += 15
        reasons.append("Food included")
    elif wants_food and not unit.food_included:
        score -= 5

    if unit.wifi_included:
        reasons.append("WiFi included")

    if not reasons:
        reasons.append("Fits your budget")

    return {"unit_id": unit.id, "score": round(score, 1), "fits_budget": True, "reasons": reasons}


def rank_units(units, budget: float, wants_ac: bool, wants_attached_bath: bool, wants_food: bool) -> list[dict]:
    scored = [score_unit(u, budget, wants_ac, wants_attached_bath, wants_food) for u in units]
    scored = [s for s in scored if s["fits_budget"]]
    return sorted(scored, key=lambda s: s["score"], reverse=True)

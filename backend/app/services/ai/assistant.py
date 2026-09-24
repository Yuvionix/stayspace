"""
Resident assistant — grounded, not generic.

Answers are built from the resident's *own* data (their bills, their open
complaints) plus a small static FAQ/bylaw lookup, instead of a free-floating
LLM call that could confidently invent a due date or a rule that doesn't
exist. This keeps the assistant's answers checkable against the same
database the rest of the app uses.

Swapping the FAQ matching below for an LLM call (with the same grounding
context passed in as the prompt) is a natural upgrade path — noted as a
stretch goal in PLAN.md — but isn't required for the assistant to be useful.
"""
from datetime import date

FAQ = {
    "visitor parking": "Visitor vehicles may park in the designated visitor bays "
                        "for up to 4 hours; the security desk logs entry and exit.",
    "raise a complaint": "Use the Complaints page to submit a free-text complaint — "
                          "it's automatically categorized and routed to the right staff.",
    "maintenance due date": "Maintenance bills are generated monthly and due on the "
                             "date shown on your bill; check My Bills for your current status.",
    "pets": "Pets are allowed with society registration; please keep common areas clean.",
    "extend my stay": "To extend a booking, message the front desk or raise a request — "
                       "extensions are confirmed subject to the room's availability.",
    "switch from daily to monthly": "You can switch a daily stay to monthly if you've been "
                                     "there a few days already — ask the front desk to convert "
                                     "your booking; the monthly rate applies from the day you switch.",
    "security deposit": "A refundable security deposit equal to one month's rent is collected "
                         "for monthly stays; it's returned within 7 days of checkout, minus any "
                         "damages.",
    "check-in time": "Standard check-in is from 12:00 PM and check-out is by 11:00 AM, "
                      "for both daily and monthly stays.",
    "what's nearby": "Ask the front desk for the nearby-amenities sheet — it lists the closest "
                      "grocery store, pharmacy, ATM, and public transport for your specific room.",
}


def answer(question: str, member_bills: list[dict], member_complaints: list[dict],
           member_bookings: list[dict] | None = None, member_maintenance: list[dict] | None = None) -> str:
    q = question.lower()

    if member_maintenance and "maintenance" in q:
        open_requests = [m for m in member_maintenance if m["status"] not in {"resolved", "closed"}]
        if not open_requests:
            return "You have no open maintenance requests."
        lines = [f"- #{m['id']} ({m['category']}, {m['priority']} priority): {m['status']}" for m in open_requests]
        return "Your open maintenance requests:\n" + "\n".join(lines)

    if member_bookings and ("booking" in q or "room" in q or "stay" in q) and "bill" not in q:
        active = [b for b in member_bookings if b["status"] in {"pending", "confirmed", "checked_in"}]
        if not active:
            return "You don't have an active booking right now."
        b = active[0]
        end = f" through {b['end_date']}" if b.get("end_date") else " (open-ended monthly)"
        return f"Your {b['stay_type']} booking is {b['status']}, starting {b['start_date']}{end}."

    # Grounded, data-backed answers first
    if "bill" in q or "due" in q or "pay" in q:
        pending = [b for b in member_bills if b["status"] != "paid"]
        if not pending:
            return "You have no pending bills right now."
        b = pending[0]
        return f"Your bill for {b['period']} is {b['status']} — ₹{b['amount']} due on {b['due_date']}."

    if "complaint" in q and "status" in q:
        open_complaints = [c for c in member_complaints if c["status"] != "resolved"]
        if not open_complaints:
            return "You have no open complaints."
        lines = [f"- #{c['id']} ({c['category']}, {c['urgency']} urgency): {c['status']}" for c in open_complaints]
        return "Your open complaints:\n" + "\n".join(lines)

    # Static FAQ fallback
    for key, response in FAQ.items():
        if key in q:
            return response

    return ("I can help with bill status, complaint status, visitor parking, "
            "raising a complaint, and pet policy. Could you rephrase your question "
            "around one of those?")

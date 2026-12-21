"""
Resident assistant — grounded, not generic.

Answers are built from the resident's *own* data (their bills, their open
complaints) plus a small static FAQ lookup, instead of a free-floating
LLM call that could confidently invent a due date or a rule that doesn't
exist. This keeps the assistant's answers checkable against the same
database the rest of the app uses.

Swapping the FAQ matching below for an LLM call (with the same grounding
context passed in as the prompt) is a natural upgrade path — noted as a
stretch goal in PLAN.md — but isn't required for the assistant to be useful.
"""
from datetime import date

# Property policies are not configured here. Avoid inventing terms for tenants.
FAQ = {
    "visitor parking": "Please contact the property office to confirm visitor parking rules.",
    "raise a complaint": "Use Raise a Complaint in your account to submit a complaint.",
    "pets": "Please contact the property office to confirm the pet policy for your property.",
    "extend my stay": "Please contact the property office to discuss extending your stay.",
    "switch from daily to monthly": "Please contact the property office to discuss changing your stay.",
    "security deposit": "Please check your lease and contact the property office to confirm your deposit terms.",
    "check-in time": "Please contact the property office to confirm your check-in and check-out times.",
    "what's nearby": "Please contact the property office for information about nearby amenities.",
}



def answer(question: str, member_bills: list[dict], member_complaints: list[dict],
           member_bookings: list[dict] | None = None, member_maintenance: list[dict] | None = None) -> str:
    q = question.lower()

    # Check specific topics before broad words such as "due" or "stay".
    for key, response in FAQ.items():
        if key in q:
            return response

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

    return ("I can help with bill status, complaint status, and finding where to raise a complaint. "
            "For property rules or lease terms, please contact the property office.")

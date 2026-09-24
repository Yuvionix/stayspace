from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.complaint import Complaint
from app.models.lease import Lease
from app.models.rent import RentInvoice
from app.models.maintenance import MaintenanceRequest
from app.models.user import User
from app.services.ai import assistant

router = APIRouter(prefix="/assistant", tags=["assistant"])


class AskRequest(BaseModel):
    question: str


@router.post("/ask")
def ask(payload: AskRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    leases = db.query(Lease).filter(Lease.tenant_id == current_user.id).all()
    lease_ids = [l.id for l in leases]

    invoices = db.query(RentInvoice).filter(RentInvoice.lease_id.in_(lease_ids)).all() if lease_ids else []
    bills = [
        {"period": i.period, "amount": i.amount, "status": i.status.value, "due_date": str(i.due_date)}
        for i in invoices
    ]
    complaints = [
        {"id": c.id, "category": c.category.value, "urgency": c.urgency.value, "status": c.status.value}
        for c in db.query(Complaint).filter(Complaint.member_id == current_user.id).all()
    ]
    bookings = [
        {
            "stay_type": "monthly",
            "status": l.status.value,
            "start_date": str(l.start_date),
            "end_date": str(l.end_date) if l.end_date else None,
        }
        for l in leases
    ]
    maintenance = [
        {"id": m.id, "category": m.category.value, "priority": m.priority.value, "status": m.status.value}
        for m in db.query(MaintenanceRequest).filter(MaintenanceRequest.tenant_id == current_user.id).all()
    ]
    return {"answer": assistant.answer(payload.question, bills, complaints, bookings, maintenance)}

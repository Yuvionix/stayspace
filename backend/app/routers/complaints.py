from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db.database import get_db
from app.models.complaint import Complaint, ComplaintStatus
from app.models.user import User, Role
from app.schemas.complaint import ComplaintCreate, ComplaintOut
from app.services.ai import complaint_classifier

router = APIRouter(prefix="/complaints", tags=["complaints"])


@router.post("", response_model=ComplaintOut)
def create_complaint(payload: ComplaintCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    result = complaint_classifier.classify(payload.text)
    complaint = Complaint(
        member_id=current_user.id,
        text=payload.text,
        category=result["category"],
        urgency=result["urgency"],
    )
    db.add(complaint)
    db.commit()
    db.refresh(complaint)
    return complaint


@router.get("", response_model=list[ComplaintOut])
def list_complaints(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role in {Role.admin, Role.staff}:
        return db.query(Complaint).order_by(Complaint.urgency.desc(), Complaint.created_at.desc()).all()
    return db.query(Complaint).filter(Complaint.member_id == current_user.id).all()


class StatusUpdate(BaseModel):
    status: ComplaintStatus


@router.patch("/{complaint_id}/status", response_model=ComplaintOut)
def update_status(
    complaint_id: int,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    _staff: User = Depends(require_role(Role.admin, Role.staff)),
):
    complaint = db.query(Complaint).filter(Complaint.id == complaint_id).first()
    if not complaint:
        raise HTTPException(status_code=404, detail="Complaint not found")
    complaint.status = payload.status
    db.commit()
    db.refresh(complaint)
    return complaint

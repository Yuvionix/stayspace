from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db.database import get_db
from app.models.complaint import Complaint, ComplaintStatus
from app.models.lease import Lease, LeaseStatus
from app.models.tenant_profile import TenantProfile
from app.models.user import User, Role
from app.schemas.complaint import ComplaintCreate, ComplaintOut
from app.services.ai import complaint_classifier
from app.core.audit import notify, record_audit
from app.models.notification import NotificationType

router = APIRouter(prefix="/complaints", tags=["complaints"])


@router.post("", response_model=ComplaintOut)
def create_complaint(payload: ComplaintCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role in {Role.member, Role.tenant, Role.student} and not db.query(TenantProfile).filter(TenantProfile.user_id == current_user.id).first():
        raise HTTPException(status_code=400, detail="Complete your renter profile before raising a complaint")
    lease = None
    if payload.lease_id:
        lease = db.query(Lease).filter(Lease.id == payload.lease_id).first()
        if not lease or (current_user.role == Role.member and lease.tenant_id != current_user.id):
            raise HTTPException(status_code=403, detail="This lease is not assigned to you")
    elif current_user.role == Role.member:
        lease = db.query(Lease).filter(
            Lease.tenant_id == current_user.id,
            Lease.status.in_([LeaseStatus.active, LeaseStatus.notice_given]),
        ).first()
    result = complaint_classifier.classify(payload.text)
    complaint = Complaint(
        member_id=current_user.id,
        lease_id=lease.id if lease else None,
        text=payload.text,
        category=result["category"],
        urgency=result["urgency"],
    )
    db.add(complaint)
    db.flush()
    notify(db, current_user, NotificationType.complaint_created, "Complaint submitted", "Your complaint was received and categorized.", "/member/complaints")
    record_audit(db, current_user, "complaint.created", "Complaint", complaint.id, new_value={"category": result["category"], "urgency": result["urgency"]})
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

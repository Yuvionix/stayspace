from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import require_role, get_current_user
from app.core.organization_scope import organization_lease_ids
from app.db.database import get_db
from app.models.lease import Lease
from app.models.maintenance import MaintenanceRequest, MaintenanceStatus
from app.models.user import User, Role
from app.schemas.maintenance import MaintenanceCreate, MaintenanceOut, MaintenanceUpdate
from app.services.ai import maintenance_classifier
from app.core.audit import notify, record_audit
from app.models.notification import NotificationType

router = APIRouter(prefix="/maintenance", tags=["maintenance"])

NEXT_STATUS = {
    MaintenanceStatus.open: MaintenanceStatus.assigned,
    MaintenanceStatus.assigned: MaintenanceStatus.in_progress,
    MaintenanceStatus.in_progress: MaintenanceStatus.resolved,
    MaintenanceStatus.waiting_for_parts: MaintenanceStatus.in_progress,
    MaintenanceStatus.resolved: MaintenanceStatus.closed,
}


@router.post("", response_model=MaintenanceOut)
def create_request(payload: MaintenanceCreate, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lease = db.query(Lease).filter(Lease.id == payload.lease_id).first()
    if not lease:
        raise HTTPException(status_code=404, detail="Lease not found")
    if current_user.role in {Role.admin, Role.staff}:
        if not organization_lease_ids(db, current_user).filter(Lease.id == lease.id).first():
            raise HTTPException(status_code=403, detail="Lease is not in your organization")
    elif lease.tenant_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your lease")

    result = maintenance_classifier.classify(f"{payload.title}. {payload.description}")
    request = MaintenanceRequest(
        organization_id=lease.organization_id,
        lease_id=payload.lease_id,
        tenant_id=lease.tenant_id,
        title=payload.title,
        description=payload.description,
        category=result["category"],
        priority=result["priority"],
    )
    db.add(request)
    db.flush()
    notify(db, current_user, NotificationType.maintenance_created, "Maintenance request submitted", "Your maintenance request is now in the operations queue.", "/member/maintenance")
    record_audit(db, current_user, "maintenance.created", "MaintenanceRequest", request.id, new_value={"title": request.title, "priority": result["priority"]})
    db.commit()
    db.refresh(request)
    return request


@router.get("", response_model=list[MaintenanceOut])
def list_requests(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role in {Role.admin, Role.staff}:
        # Emergency/urgent first, then by recency — an owner should never have
        # to scroll to find the fire before the loose doorknob.
        priority_order = {"emergency": 0, "urgent": 1, "high": 2, "normal": 3}
        requests = db.query(MaintenanceRequest).filter(MaintenanceRequest.lease_id.in_(organization_lease_ids(db, current_user))).order_by(MaintenanceRequest.created_at.desc()).all()
        return sorted(requests, key=lambda r: priority_order.get(r.priority.value, 9))
    return db.query(MaintenanceRequest).filter(MaintenanceRequest.tenant_id == current_user.id).all()


@router.patch("/{request_id}", response_model=MaintenanceOut)
def update_request(
    request_id: int,
    payload: MaintenanceUpdate,
    db: Session = Depends(get_db),
    owner: User = Depends(require_role(Role.admin, Role.staff)),
):
    request = db.query(MaintenanceRequest).filter(MaintenanceRequest.id == request_id, MaintenanceRequest.lease_id.in_(organization_lease_ids(db, owner))).first()
    if not request:
        raise HTTPException(status_code=404, detail="Maintenance request not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(request, field, value)
    if payload.status == MaintenanceStatus.resolved and not request.resolved_at:
        request.resolved_at = datetime.utcnow()

    db.commit()
    db.refresh(request)
    return request


@router.post("/{request_id}/advance", response_model=MaintenanceOut)
def advance_status(
    request_id: int,
    db: Session = Depends(get_db),
    owner: User = Depends(require_role(Role.admin, Role.staff)),
):
    """Convenience endpoint matching the state machine in the architecture
    doc: OPEN -> ASSIGNED -> IN_PROGRESS -> RESOLVED -> CLOSED."""
    request = db.query(MaintenanceRequest).filter(MaintenanceRequest.id == request_id, MaintenanceRequest.lease_id.in_(organization_lease_ids(db, owner))).first()
    if not request:
        raise HTTPException(status_code=404, detail="Maintenance request not found")
    next_status = NEXT_STATUS.get(request.status)
    if not next_status:
        raise HTTPException(status_code=400, detail="No further status to advance to")

    request.status = next_status
    if next_status == MaintenanceStatus.resolved:
        request.resolved_at = datetime.utcnow()

    db.commit()
    db.refresh(request)
    return request

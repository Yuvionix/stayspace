from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import require_role, get_current_user
from app.db.database import get_db
from app.models.unit import Unit, UnitStatus, Bed, BedStatus
from app.models.lease import Lease, LeaseStatus
from app.models.user import User, Role
from app.schemas.lease import LeaseCreate, LeaseOut, LeaseStatusUpdate
from app.core.audit import record_audit

router = APIRouter(prefix="/leases", tags=["leases"])


def _date_ranges_overlap(a_start: date, a_end: date | None, b_start: date, b_end: date | None) -> bool:
    a_end_eff = a_end or date.max
    b_end_eff = b_end or date.max
    return a_start < b_end_eff and b_start < a_end_eff


def _conflicting_lease(db: Session, unit_id: int, bed_id: int | None, start: date, end: date | None, exclude_id: int | None = None) -> Lease | None:
    """A unit (or a specific bed within a shared unit) can only have one
    ACTIVE/NOTICE_GIVEN lease covering a given date range — draft
    (invited-but-not-moved-in) leases don't block each other, same
    principle as the earlier pending-booking design."""
    query = db.query(Lease).filter(
        Lease.unit_id == unit_id,
        Lease.status.in_([LeaseStatus.active, LeaseStatus.notice_given]),
    )
    query = query.filter(Lease.bed_id == bed_id) if bed_id is not None else query.filter(Lease.bed_id.is_(None))
    if exclude_id is not None:
        query = query.filter(Lease.id != exclude_id)
    for existing in query.all():
        if _date_ranges_overlap(start, end, existing.start_date, existing.end_date):
            return existing
    return None


@router.post("", response_model=LeaseOut)
def create_lease(
    payload: LeaseCreate,
    db: Session = Depends(get_db),
    _owner: User = Depends(require_role(Role.admin, Role.staff)),
):
    unit = db.query(Unit).filter(Unit.id == payload.unit_id).first()
    if not unit:
        raise HTTPException(status_code=404, detail="Unit not found")

    if payload.bed_id is not None:
        bed = db.query(Bed).filter(Bed.id == payload.bed_id, Bed.unit_id == unit.id).first()
        if not bed:
            raise HTTPException(status_code=404, detail="Bed not found on this unit")

    conflict = _conflicting_lease(db, payload.unit_id, payload.bed_id, payload.start_date, payload.end_date)
    if conflict:
        raise HTTPException(
            status_code=409,
            detail=f"This unit/bed is already leased for those dates (lease #{conflict.id}).",
        )

    lease = Lease(**payload.model_dump(), status=LeaseStatus.draft)
    db.add(lease)
    db.commit()
    db.refresh(lease)
    return lease


@router.get("", response_model=list[LeaseOut])
def list_leases(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role in {Role.admin, Role.staff}:
        return db.query(Lease).order_by(Lease.created_at.desc()).all()
    return db.query(Lease).filter(Lease.tenant_id == current_user.id).all()


@router.get("/{lease_id}", response_model=LeaseOut)
def get_lease(lease_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lease = db.query(Lease).filter(Lease.id == lease_id).first()
    if not lease:
        raise HTTPException(status_code=404, detail="Lease not found")
    if current_user.role not in {Role.admin, Role.staff} and lease.tenant_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your lease")
    return lease


@router.patch("/{lease_id}/status", response_model=LeaseOut)
def update_lease_status(
    lease_id: int,
    payload: LeaseStatusUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(Role.admin, Role.staff)),
):
    lease = db.query(Lease).filter(Lease.id == lease_id).first()
    if not lease:
        raise HTTPException(status_code=404, detail="Lease not found")

    if payload.status == LeaseStatus.active:
        conflict = _conflicting_lease(db, lease.unit_id, lease.bed_id, lease.start_date, lease.end_date, exclude_id=lease.id)
        if conflict:
            raise HTTPException(status_code=409, detail=f"Can't activate — lease #{conflict.id} already covers this unit/bed for overlapping dates.")

    previous_status = lease.status.value
    lease.status = payload.status

    unit = db.query(Unit).filter(Unit.id == lease.unit_id).first()
    if payload.status == LeaseStatus.active:
        if lease.bed_id:
            bed = db.query(Bed).filter(Bed.id == lease.bed_id).first()
            bed.status = BedStatus.occupied
        else:
            unit.status = UnitStatus.occupied
    elif payload.status == LeaseStatus.terminated:
        if lease.bed_id:
            bed = db.query(Bed).filter(Bed.id == lease.bed_id).first()
            bed.status = BedStatus.available
        else:
            unit.status = UnitStatus.available

    # A unit's own status needs to reflect bed-level occupancy too — a
    # shared room isn't "available" on the public listing while every bed
    # in it is taken, and it isn't stuck "occupied" once a bed frees up.
    if lease.bed_id and unit.status != UnitStatus.under_maintenance:
        beds = db.query(Bed).filter(Bed.unit_id == unit.id).all()
        any_free = any(b.status == BedStatus.available for b in beds)
        unit.status = UnitStatus.available if any_free else UnitStatus.occupied

    record_audit(db, current_user, "lease.status_changed", "Lease", lease.id, {"status": previous_status}, {"status": payload.status.value})
    db.commit()
    db.refresh(lease)
    return lease


@router.post("/{lease_id}/request-move-out", response_model=LeaseOut)
def request_move_out(lease_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    from datetime import datetime

    lease = db.query(Lease).filter(Lease.id == lease_id).first()
    if not lease:
        raise HTTPException(status_code=404, detail="Lease not found")
    if lease.tenant_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your lease")
    if lease.status != LeaseStatus.active:
        raise HTTPException(status_code=400, detail="Only an active lease can request move-out")

    lease.status = LeaseStatus.notice_given
    lease.move_out_requested_at = datetime.utcnow()
    db.commit()
    db.refresh(lease)
    return lease

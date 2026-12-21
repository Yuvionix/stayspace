from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.deps import require_role, get_current_user
from app.db.database import get_db
from app.models.property_hierarchy import Building, Floor, Property
from app.models.unit import Unit, UnitType, UnitStatus, Bed
from app.models.lease import Lease, LeaseStatus
from app.models.user import User, Role
from app.schemas.unit import UnitCreate, UnitUpdate, UnitOut, BedCreate, BedOut
from app.services.ai import pricing, recommender

router = APIRouter(prefix="/units", tags=["units"])


def _require_floor_access(db: Session, floor_id: int, user: User) -> None:
    prop = db.query(Property).join(Building).join(Floor).filter(Floor.id == floor_id).first()
    if prop is None:
        raise HTTPException(status_code=404, detail="Floor not found")
    if user.role != Role.super_admin and (user.organization_id is None or prop.organization_id != user.organization_id):
        raise HTTPException(status_code=403, detail="This unit is not in your organization")


def _managed_unit(db: Session, unit_id: int, user: User) -> Unit:
    unit = db.query(Unit).filter(Unit.id == unit_id).first()
    if unit is None:
        raise HTTPException(status_code=404, detail="Unit not found")
    _require_floor_access(db, unit.floor_id, user)
    return unit


@router.get("", response_model=list[UnitOut])
def browse_units(
    max_price: float | None = Query(None),
    unit_type: UnitType | None = Query(None),
    db: Session = Depends(get_db),
):
    """Public — no login required, only available units. A prospective
    tenant shouldn't have to sign up to see prices."""
    query = db.query(Unit).filter(Unit.status == UnitStatus.available)
    if unit_type:
        query = query.filter(Unit.unit_type == unit_type)
    if max_price:
        query = query.filter(Unit.monthly_rent <= max_price)
    return query.all()


@router.get("/all", response_model=list[UnitOut])
def list_all_units(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Owner/manager view — every unit regardless of status, but scoped to the current organization."""
    if current_user.role not in {Role.admin, Role.staff, Role.owner, Role.super_admin}:
        raise HTTPException(status_code=403, detail="Not allowed")
    query = db.query(Unit).join(Floor).join(Building).join(Property)
    if current_user.role != Role.super_admin:
        if current_user.organization_id is None:
            return []
        query = query.filter(Property.organization_id == current_user.organization_id)
    return query.all()


@router.post("/recommendations")
def recommend_units(
    budget: float,
    wants_ac: bool = False,
    wants_attached_bath: bool = False,
    wants_food: bool = False,
    db: Session = Depends(get_db),
):
    """Public — matches a prospective tenant's budget/preferences against
    available units."""
    units = db.query(Unit).filter(Unit.status == UnitStatus.available).all()
    ranked = recommender.rank_units(units, budget, wants_ac, wants_attached_bath, wants_food)
    units_by_id = {u.id: u for u in units}
    return [
        {"unit": UnitOut.model_validate(units_by_id[r["unit_id"]]).model_dump(), **r}
        for r in ranked
    ]


@router.get("/{unit_id}", response_model=UnitOut)
def get_unit(unit_id: int, db: Session = Depends(get_db)):
    unit = db.query(Unit).filter(Unit.id == unit_id).first()
    if not unit:
        raise HTTPException(status_code=404, detail="Unit not found")
    return unit


@router.post("", response_model=UnitOut)
def create_unit(
    payload: UnitCreate,
    db: Session = Depends(get_db),
    owner: User = Depends(require_role(Role.admin, Role.staff)),
):
    _require_floor_access(db, payload.floor_id, owner)
    unit = Unit(**payload.model_dump())
    db.add(unit)
    db.commit()
    db.refresh(unit)
    return unit


@router.patch("/{unit_id}", response_model=UnitOut)
def update_unit(
    unit_id: int,
    payload: UnitUpdate,
    db: Session = Depends(get_db),
    owner: User = Depends(require_role(Role.admin, Role.staff)),
):
    unit = _managed_unit(db, unit_id, owner)
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(unit, field, value)
    db.commit()
    db.refresh(unit)
    return unit


def _recent_occupancy_rate(db: Session, unit_id: int, window_days: int = 90) -> float:
    since = date.today() - timedelta(days=window_days)
    leases = (
        db.query(Lease)
        .filter(Lease.unit_id == unit_id, Lease.start_date >= since)
        .filter(Lease.status.in_([LeaseStatus.active, LeaseStatus.notice_given, LeaseStatus.terminated]))
        .all()
    )
    occupied_days = 0
    for lease in leases:
        end = lease.end_date or date.today()
        occupied_days += max(0, (min(end, date.today()) - lease.start_date).days)
    return min(1.0, occupied_days / window_days) if window_days else 0.0


@router.get("/{unit_id}/pricing-suggestion")
def pricing_suggestion(
    unit_id: int,
    db: Session = Depends(get_db),
    owner: User = Depends(require_role(Role.admin, Role.staff)),
):
    unit = _managed_unit(db, unit_id, owner)
    occupancy = _recent_occupancy_rate(db, unit_id)
    result = {"monthly": pricing.suggest_monthly_rate(unit.monthly_rent, occupancy)}
    if unit.daily_rate:
        result["daily"] = pricing.suggest_daily_rate(unit.daily_rate, occupancy)
    return result


@router.post("/beds", response_model=BedOut)
def add_bed(
    payload: BedCreate,
    db: Session = Depends(get_db),
    owner: User = Depends(require_role(Role.admin, Role.staff)),
):
    _managed_unit(db, payload.unit_id, owner)
    bed = Bed(**payload.model_dump())
    db.add(bed)
    db.commit()
    db.refresh(bed)
    return bed


@router.get("/{unit_id}/beds", response_model=list[BedOut])
def list_beds(unit_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    if user.role in {Role.admin, Role.staff, Role.owner, Role.super_admin}:
        _managed_unit(db, unit_id, user)
    elif not db.query(Lease).filter(Lease.unit_id == unit_id, Lease.tenant_id == user.id).first():
        raise HTTPException(status_code=403, detail="This unit is not assigned to you")
    return db.query(Bed).filter(Bed.unit_id == unit_id).all()

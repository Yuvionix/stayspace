from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import require_role, get_current_user
from app.db.database import get_db
from app.models.property_hierarchy import Property, Building, Floor, PropertyStatus
from app.models.organization import Organization
from app.models.user import User, Role
from app.schemas.property_hierarchy import (
    PropertyCreate, PropertyOut, BuildingCreate, BuildingOut, FloorCreate, FloorOut,
)

router = APIRouter(prefix="/properties", tags=["properties"])


@router.post("", response_model=PropertyOut, status_code=201)
def create_property(
    payload: PropertyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in {Role.admin, Role.owner, Role.super_admin}:
        raise HTTPException(status_code=403, detail="Only owners/admins can create properties")
    if current_user.organization_id is None and current_user.role in {Role.admin, Role.owner}:
        organization = db.query(Organization).filter(Organization.slug == "yadav-stays").first()
        if organization is None:
            organization = Organization(name="Yadav Stays", slug="yadav-stays")
            db.add(organization)
            db.flush()
        current_user.organization_id = organization.id
    elif current_user.organization_id is None and current_user.role != Role.super_admin:
        raise HTTPException(status_code=403, detail="Your account must belong to an organization before creating properties")
    prop = Property(**payload.model_dump(), organization_id=current_user.organization_id)
    db.add(prop)
    db.commit()
    db.refresh(prop)
    return prop


@router.get("", response_model=list[PropertyOut])
def list_properties(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(Property).filter(Property.status == PropertyStatus.active)
    if current_user.role == Role.super_admin:
        return query.all()
    if current_user.organization_id is None:
        return []
    return query.filter(Property.organization_id == current_user.organization_id).all()


@router.post("/{property_id}/archive", response_model=PropertyOut)
def archive_property(
    property_id: int,
    db: Session = Depends(get_db),
    owner: User = Depends(require_role(Role.admin)),
):
    """Properties with financial history are archived, never deleted."""
    prop = db.query(Property).filter(Property.id == property_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    if owner.organization_id is None or prop.organization_id != owner.organization_id:
        raise HTTPException(status_code=403, detail="This property is not in your organization")
    prop.status = PropertyStatus.archived
    db.commit()
    db.refresh(prop)
    return prop


@router.post("/buildings", response_model=BuildingOut)
def create_building(
    payload: BuildingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in {Role.admin, Role.owner, Role.super_admin}:
        raise HTTPException(status_code=403, detail="Only owners/admins can manage buildings")
    prop = db.query(Property).filter(Property.id == payload.property_id).first()
    if not prop:
        raise HTTPException(status_code=404, detail="Property not found")
    if current_user.role != Role.super_admin and prop.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="This property is not in your organization")
    building = Building(**payload.model_dump())
    db.add(building)
    db.commit()
    db.refresh(building)
    return building


@router.get("/buildings", response_model=list[BuildingOut])
def list_buildings(property_id: int | None = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(Building)
    if current_user.role != Role.super_admin:
        if current_user.organization_id is None:
            return []
        query = query.join(Property).filter(Property.organization_id == current_user.organization_id)
    if property_id:
        query = query.filter(Building.property_id == property_id)
    return query.all()


@router.post("/floors", response_model=FloorOut)
def create_floor(
    payload: FloorCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in {Role.admin, Role.owner, Role.super_admin}:
        raise HTTPException(status_code=403, detail="Only owners/admins can manage floors")
    building = db.query(Building).filter(Building.id == payload.building_id).first()
    if not building:
        raise HTTPException(status_code=404, detail="Building not found")
    prop = db.query(Property).filter(Property.id == building.property_id).first()
    if current_user.role != Role.super_admin and prop.organization_id != current_user.organization_id:
        raise HTTPException(status_code=403, detail="This building is not in your organization")
    floor = Floor(**payload.model_dump())
    db.add(floor)
    db.commit()
    db.refresh(floor)
    return floor


@router.get("/floors", response_model=list[FloorOut])
def list_floors(building_id: int | None = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    query = db.query(Floor)
    if current_user.role != Role.super_admin:
        if current_user.organization_id is None:
            return []
        query = query.join(Building).join(Property).filter(Property.organization_id == current_user.organization_id)
    if building_id:
        query = query.filter(Floor.building_id == building_id)
    return query.all()

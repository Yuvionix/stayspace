from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db.database import get_db
from app.models.organization import Organization
from app.models.user import User, Role
from app.schemas.organization import OrganizationCreate, OrganizationOut

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.post("", response_model=OrganizationOut, status_code=201)
def create_organization(
    payload: OrganizationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in {Role.admin, Role.owner, Role.super_admin}:
        raise HTTPException(status_code=403, detail="Only owners/admins can create organizations")
    if db.query(Organization).filter(Organization.slug == payload.slug).first():
        raise HTTPException(status_code=400, detail="Organization slug already exists")

    org = Organization(**payload.model_dump())
    db.add(org)
    db.commit()
    db.refresh(org)
    current_user.organization_id = org.id
    db.commit()
    return org


@router.get("", response_model=list[OrganizationOut])
def list_organizations(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role(Role.super_admin, Role.admin, Role.owner)),
):
    query = db.query(Organization)
    if current_user.role != Role.super_admin:
        query = query.filter(Organization.id == current_user.organization_id)
    return query.all()


@router.get("/{organization_id}", response_model=OrganizationOut)
def get_organization(
    organization_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    org = db.query(Organization).filter(Organization.id == organization_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")
    if current_user.organization_id != org.id and current_user.role != Role.super_admin:
        raise HTTPException(status_code=403, detail="You do not belong to this organization")
    return org

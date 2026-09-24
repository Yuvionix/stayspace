from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import require_role, get_current_user
from app.core.security import hash_password, create_token
from app.crud.user import get_user_by_email
from app.db.database import get_db
from app.models.invitation import TenantInvitation, InvitationStatus
from app.models.unit import Unit
from app.models.user import User, Role
from app.schemas.invitation import InvitationCreate, InvitationOut, InvitationAccept
from app.schemas.user import TokenResponse

router = APIRouter(prefix="/invitations", tags=["invitations"])


@router.post("", response_model=InvitationOut)
def create_invitation(
    payload: InvitationCreate,
    db: Session = Depends(get_db),
    inviter: User = Depends(require_role(Role.admin, Role.staff)),
):
    if not db.query(Unit).filter(Unit.id == payload.unit_id).first():
        raise HTTPException(status_code=404, detail="Unit not found")
    if get_user_by_email(db, payload.email):
        raise HTTPException(status_code=400, detail="This email already has an account")

    invitation = TenantInvitation(
        name=payload.name, email=payload.email, unit_id=payload.unit_id,
        invited_by=inviter.id, monthly_rent=payload.monthly_rent,
    )
    db.add(invitation)
    db.commit()
    db.refresh(invitation)
    return invitation


@router.get("", response_model=list[InvitationOut])
def list_invitations(
    db: Session = Depends(get_db),
    _owner: User = Depends(require_role(Role.admin, Role.staff)),
):
    return db.query(TenantInvitation).order_by(TenantInvitation.created_at.desc()).all()


@router.get("/{token}", response_model=InvitationOut)
def get_invitation(token: str, db: Session = Depends(get_db)):
    """Public — the tenant clicks a link with this token and needs to see
    what they're accepting before creating an account."""
    invitation = db.query(TenantInvitation).filter(TenantInvitation.token == token).first()
    if not invitation:
        raise HTTPException(status_code=404, detail="Invitation not found")
    if invitation.status == InvitationStatus.pending and invitation.expires_at < datetime.utcnow():
        invitation.status = InvitationStatus.expired
        db.commit()
    return invitation


@router.post("/{token}/accept", response_model=TokenResponse)
def accept_invitation(token: str, payload: InvitationAccept, db: Session = Depends(get_db)):
    invitation = db.query(TenantInvitation).filter(TenantInvitation.token == token).first()
    if not invitation:
        raise HTTPException(status_code=404, detail="Invitation not found")
    if invitation.status != InvitationStatus.pending:
        raise HTTPException(status_code=400, detail=f"This invitation is {invitation.status.value}, not pending")
    if invitation.expires_at < datetime.utcnow():
        invitation.status = InvitationStatus.expired
        db.commit()
        raise HTTPException(status_code=400, detail="This invitation has expired")
    if get_user_by_email(db, invitation.email):
        raise HTTPException(status_code=400, detail="An account already exists for this email")

    user = User(
        name=invitation.name, email=invitation.email,
        hashed_password=hash_password(payload.password), role=Role.member,
    )
    db.add(user)
    invitation.status = InvitationStatus.accepted
    db.commit()
    db.refresh(user)

    access = create_token(user.email, user.role.value, "access")
    refresh = create_token(user.email, user.role.value, "refresh")
    return TokenResponse(access_token=access, refresh_token=refresh, user=user)

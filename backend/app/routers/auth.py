from fastapi import APIRouter, Depends, HTTPException, status
from jwt import InvalidTokenError
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import require_role, get_current_user
from app.core.security import verify_password, create_token, decode_token, hash_password
from app.crud.user import create_user, get_user_by_email
from app.db.database import get_db
from app.models.user import User, Role
from app.core.audit import record_audit
from app.schemas.user import UserCreate, UserOut, LoginRequest, TokenResponse, PasswordChangeRequest

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    """Public self-registration. Always creates a `member` — the original
    HMS-2 code and an earlier pass of this endpoint both let the caller set
    their own role in the request body, which is a privilege-escalation bug
    (anyone could POST role=admin). Staff/admin accounts are provisioned
    separately below, by an existing admin."""
    if not payload.name.strip():
        raise HTTPException(status_code=422, detail="Name is required")
    if len(payload.password) < 8 or not any(c.isupper() for c in payload.password) or not any(c.isdigit() for c in payload.password):
        raise HTTPException(status_code=422, detail="Password must be at least 8 characters and include an uppercase letter and a number")
    if len(payload.password.encode("utf-8")) > 72:
        raise HTTPException(status_code=422, detail="Password must be at most 72 UTF-8 bytes")
    if get_user_by_email(db, payload.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    payload.role = Role.member
    payload.unit_number = None
    return create_user(db, payload)


@router.post("/admin/create-staff", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_staff_or_admin(
    payload: UserCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(Role.admin)),
):
    """Only an existing admin can create staff/admin accounts."""
    if get_user_by_email(db, payload.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if payload.role not in {Role.admin, Role.staff}:
        raise HTTPException(status_code=400, detail="Only admin or staff accounts can be created here")
    return create_user(db, payload, organization_id=admin.organization_id)


@router.post("/staff/create-guest", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_tenant_account(
    payload: UserCreate,
    db: Session = Depends(get_db),
    staff: User = Depends(require_role(Role.admin, Role.staff)),
):
    """Receptionist/front-desk workflow: staff or admin creates a tenant
    account directly on behalf of someone at the desk — a walk-in without
    a device handy, or as a shortcut instead of the invitation flow.
    Restricted to the member (tenant) role; staff/admin accounts still
    require /auth/admin/create-staff so this can't be used to escalate."""
    if get_user_by_email(db, payload.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if payload.role != Role.member:
        raise HTTPException(status_code=400, detail="This endpoint only creates tenant accounts")
    return create_user(db, payload, organization_id=staff.organization_id)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = get_user_by_email(db, payload.email)
    if not user or not user.is_active or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    access = create_token(user.email, user.role.value, "access")
    refresh = create_token(user.email, user.role.value, "refresh")
    return TokenResponse(access_token=access, refresh_token=refresh, user=user)


@router.post("/change-password")
def change_password(
    payload: PasswordChangeRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not verify_password(payload.current_password, current_user.hashed_password):
        raise HTTPException(status_code=400, detail="Current password is incorrect")
    current_user.hashed_password = hash_password(payload.new_password)
    record_audit(db, current_user, "account.password_changed", "User", current_user.id)
    db.commit()
    return {"message": "Password changed successfully"}


class RefreshRequest(BaseModel):
    refresh_token: str


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        data = decode_token(payload.refresh_token)
        if data.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Not a refresh token")
    except InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    user = get_user_by_email(db, data["sub"])
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User no longer exists")

    access = create_token(user.email, user.role.value, "access")
    new_refresh = create_token(user.email, user.role.value, "refresh")
    return TokenResponse(access_token=access, refresh_token=new_refresh, user=user)

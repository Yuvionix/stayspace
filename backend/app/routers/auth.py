from fastapi import APIRouter, Depends, HTTPException, status
from jose import JWTError
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.deps import require_role
from app.core.security import verify_password, create_token, decode_token
from app.crud.user import create_user, get_user_by_email
from app.db.database import get_db
from app.models.user import Role
from app.schemas.user import UserCreate, UserOut, LoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def register(payload: UserCreate, db: Session = Depends(get_db)):
    """Public self-registration. Always creates a `member` — the original
    HMS-2 code and an earlier pass of this endpoint both let the caller set
    their own role in the request body, which is a privilege-escalation bug
    (anyone could POST role=admin). Staff/admin accounts are provisioned
    separately below, by an existing admin."""
    if get_user_by_email(db, payload.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    payload.role = Role.member
    return create_user(db, payload)


@router.post("/admin/create-staff", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_staff_or_admin(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _admin=Depends(require_role(Role.admin)),
):
    """Only an existing admin can create staff/admin accounts."""
    if get_user_by_email(db, payload.email):
        raise HTTPException(status_code=400, detail="Email already registered")
    if payload.role == Role.member:
        raise HTTPException(status_code=400, detail="Use /auth/register for member accounts")
    return create_user(db, payload)


@router.post("/staff/create-guest", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_tenant_account(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _staff=Depends(require_role(Role.admin, Role.staff)),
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
    return create_user(db, payload)


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = get_user_by_email(db, payload.email)
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    access = create_token(user.email, user.role.value, "access")
    refresh = create_token(user.email, user.role.value, "refresh")
    return TokenResponse(access_token=access, refresh_token=refresh, user=user)


class RefreshRequest(BaseModel):
    refresh_token: str


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    try:
        data = decode_token(payload.refresh_token)
        if data.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Not a refresh token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid or expired refresh token")

    user = get_user_by_email(db, data["sub"])
    if not user:
        raise HTTPException(status_code=401, detail="User no longer exists")

    access = create_token(user.email, user.role.value, "access")
    new_refresh = create_token(user.email, user.role.value, "refresh")
    return TokenResponse(access_token=access, refresh_token=new_refresh, user=user)

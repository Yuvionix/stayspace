from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_role, get_current_user
from app.db.database import get_db
from app.models.user import User, Role
from app.schemas.user import UserOut

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserOut)
def read_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("", response_model=list[UserOut])
def list_users(
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(Role.admin, Role.staff)),
):
    return db.query(User).all()

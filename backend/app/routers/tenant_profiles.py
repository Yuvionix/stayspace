from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.tenant_profile import TenantProfile
from app.models.user import User
from app.schemas.tenant_profile import TenantProfileOut, TenantProfileUpdate

router = APIRouter(prefix="/tenant-profile", tags=["tenant profile"])


@router.get("/me", response_model=TenantProfileOut | None)
def get_my_profile(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(TenantProfile).filter(TenantProfile.user_id == current_user.id).first()


@router.put("/me", response_model=TenantProfileOut)
def save_my_profile(
    payload: TenantProfileUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    profile = db.query(TenantProfile).filter(TenantProfile.user_id == current_user.id).first()
    if profile is None:
        profile = TenantProfile(user_id=current_user.id, **payload.model_dump())
        db.add(profile)
    else:
        for field, value in payload.model_dump().items():
            setattr(profile, field, value)
    current_user.name = payload.full_name
    current_user.phone = payload.phone
    current_user.is_student = payload.is_student
    db.commit()
    db.refresh(profile)
    return profile
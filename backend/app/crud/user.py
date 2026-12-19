from sqlalchemy.orm import Session
from sqlalchemy import null

from app.core.security import hash_password
from app.models.user import User
from app.schemas.user import UserCreate


def get_user_by_email(db: Session, email: str):
    return db.query(User).filter(User.email == email).first()


def create_user(db: Session, payload: UserCreate, *, organization_id: int | None = None) -> User:
    user = User(
        name=payload.name,
        email=payload.email,
        hashed_password=hash_password(payload.password),
        role=payload.role,
        unit_number=payload.unit_number,
        phone=payload.phone,
        is_student=payload.is_student,
    )
    # Explicit SQL NULL bypasses the legacy model default of organization 1.
    user.organization_id = organization_id if organization_id is not None else null()
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

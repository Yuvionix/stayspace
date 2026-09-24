from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr

from app.models.user import Role


class UserCreate(BaseModel):
    name: str
    email: EmailStr
    password: str
    role: Role = Role.member
    unit_number: Optional[str] = None
    phone: Optional[str] = None
    is_student: bool = False


class UserOut(BaseModel):
    id: int
    name: str
    email: EmailStr
    role: Role
    unit_number: Optional[str] = None
    phone: Optional[str] = None
    is_student: bool = False
    can_view_financials: bool = False
    created_at: datetime

    class Config:
        from_attributes = True


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut

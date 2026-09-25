from datetime import datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, field_validator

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


class PasswordChangeRequest(BaseModel):
    current_password: str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, value: str) -> str:
        if len(value) < 8 or not any(char.isupper() for char in value) or not any(char.isdigit() for char in value):
            raise ValueError("New password must be at least 8 characters and include an uppercase letter and a number")
        return value


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    user: UserOut

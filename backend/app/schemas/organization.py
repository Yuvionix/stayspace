from typing import Optional

from pydantic import BaseModel


class OrganizationCreate(BaseModel):
    name: str
    slug: str
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    timezone: str = "Asia/Kolkata"
    currency: str = "INR"


class OrganizationOut(BaseModel):
    id: int
    name: str
    slug: str
    contact_email: Optional[str] = None
    contact_phone: Optional[str] = None
    address: Optional[str] = None
    timezone: str = "Asia/Kolkata"
    currency: str = "INR"
    is_active: bool = True

    class Config:
        from_attributes = True

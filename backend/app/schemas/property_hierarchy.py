from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.property_hierarchy import PropertyType, PropertyStatus


class PropertyCreate(BaseModel):
    name: str
    property_type: PropertyType = PropertyType.apartment
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    description: Optional[str] = None


class PropertyOut(BaseModel):
    id: int
    name: str
    property_type: PropertyType
    address: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    description: Optional[str] = None
    status: PropertyStatus
    created_at: datetime

    class Config:
        from_attributes = True


class BuildingCreate(BaseModel):
    property_id: int
    name: str


class BuildingOut(BaseModel):
    id: int
    property_id: int
    name: str

    class Config:
        from_attributes = True


class FloorCreate(BaseModel):
    building_id: int
    label: str


class FloorOut(BaseModel):
    id: int
    building_id: int
    label: str

    class Config:
        from_attributes = True

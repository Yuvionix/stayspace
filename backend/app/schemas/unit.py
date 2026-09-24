from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.unit import UnitType, UnitStatus, BedStatus


class UnitCreate(BaseModel):
    floor_id: int
    unit_number: str
    unit_type: UnitType = UnitType.room
    description: Optional[str] = None
    area_sqft: Optional[float] = None
    bedrooms: int = 1
    bathrooms: int = 1
    furnished: bool = True
    monthly_rent: float
    daily_rate: Optional[float] = None
    deposit_amount: float = 0
    has_ac: bool = False
    has_attached_bath: bool = False
    food_included: bool = False
    wifi_included: bool = True
    max_occupancy: int = 1


class UnitUpdate(BaseModel):
    monthly_rent: Optional[float] = None
    daily_rate: Optional[float] = None
    status: Optional[UnitStatus] = None


class UnitOut(BaseModel):
    id: int
    floor_id: int
    unit_number: str
    unit_type: UnitType
    description: Optional[str] = None
    area_sqft: Optional[float] = None
    bedrooms: int
    bathrooms: int
    furnished: bool
    monthly_rent: float
    daily_rate: Optional[float] = None
    deposit_amount: float
    has_ac: bool
    has_attached_bath: bool
    food_included: bool
    wifi_included: bool
    max_occupancy: int
    status: UnitStatus
    created_at: datetime

    class Config:
        from_attributes = True


class BedCreate(BaseModel):
    unit_id: int
    label: str


class BedOut(BaseModel):
    id: int
    unit_id: int
    label: str
    status: BedStatus

    class Config:
        from_attributes = True

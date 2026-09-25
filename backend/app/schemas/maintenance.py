from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.maintenance import MaintenanceCategory, MaintenancePriority, MaintenanceStatus


class MaintenanceCreate(BaseModel):
    lease_id: int
    title: str
    description: str


class MaintenanceOut(BaseModel):
    id: int
    lease_id: int
    tenant_id: int
    title: str
    description: str
    category: MaintenanceCategory
    priority: MaintenancePriority
    status: MaintenanceStatus
    assigned_vendor: Optional[str] = None
    cost: Optional[float] = None
    created_at: datetime
    resolved_at: Optional[datetime] = None
    unit_number: Optional[str] = None
    property_name: Optional[str] = None
    renter_name: Optional[str] = None
    renter_email: Optional[str] = None

    class Config:
        from_attributes = True


class MaintenanceUpdate(BaseModel):
    status: Optional[MaintenanceStatus] = None
    assigned_vendor: Optional[str] = None
    cost: Optional[float] = None

import enum
from datetime import datetime, date

from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Date, Enum, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from app.db.database import Base


class MaintenanceCategory(str, enum.Enum):
    plumbing = "plumbing"
    electrical = "electrical"
    internet = "internet"
    water = "water"
    ac = "ac"
    appliance = "appliance"
    furniture = "furniture"
    structural = "structural"
    security = "security"
    other = "other"


class MaintenancePriority(str, enum.Enum):
    low = "low"
    normal = "normal"
    high = "high"
    urgent = "urgent"
    emergency = "emergency"


class MaintenanceStatus(str, enum.Enum):
    open = "open"
    assigned = "assigned"
    in_progress = "in_progress"
    waiting_for_parts = "waiting_for_parts"
    waiting = "waiting"
    resolved = "resolved"
    closed = "closed"
    cancelled = "cancelled"


class MaintenanceRequest(Base):
    __tablename__ = "maintenance_requests"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, default=1)
    lease_id = Column(Integer, ForeignKey("leases.id"), nullable=False)
    tenant_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    category = Column(Enum(MaintenanceCategory), default=MaintenanceCategory.other)
    priority = Column(Enum(MaintenancePriority), default=MaintenancePriority.normal)
    status = Column(Enum(MaintenanceStatus), default=MaintenanceStatus.open)
    assigned_vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=True)
    assigned_vendor = Column(String(150), nullable=True)  # legacy vendor name field preserved
    cost = Column(Float, nullable=True)
    resolution = Column(Text, nullable=True)
    attachments = Column(Text, nullable=True)  # JSON-encoded array of file paths
    created_at = Column(DateTime, default=datetime.utcnow)
    resolved_at = Column(DateTime, nullable=True)

    lease = relationship("Lease")
    tenant = relationship("User")
    vendor = relationship("Vendor")
    comments = relationship("MaintenanceComment", back_populates="request", cascade="all, delete-orphan")

    @property
    def unit_number(self):
        return self.lease.unit.unit_number if self.lease and self.lease.unit else None

    @property
    def property_name(self):
        if self.lease and self.lease.unit and self.lease.unit.floor and self.lease.unit.floor.building:
            return self.lease.unit.floor.building.property.name
        return None

    @property
    def renter_name(self):
        return self.tenant.name if self.tenant else None

    @property
    def renter_email(self):
        return self.tenant.email if self.tenant else None


class MaintenanceComment(Base):
    __tablename__ = "maintenance_comments"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("maintenance_requests.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    message = Column(Text, nullable=False)
    attachment_path = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    request = relationship("MaintenanceRequest", back_populates="comments")
    author = relationship("User")


class MaintenanceSchedule(Base):
    """Recurring scheduled maintenance: pest control, AC servicing, water tank cleaning, etc."""
    __tablename__ = "maintenance_schedules"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, default=1)
    property_id = Column(Integer, ForeignKey("properties.id"), nullable=False)
    title = Column(String(150), nullable=False)  # "Water Tank Cleaning", "AC Servicing"
    frequency_months = Column(Integer, default=6)
    last_serviced_date = Column(Date, nullable=True)
    next_due_date = Column(Date, nullable=False)
    assigned_vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=True)
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    property = relationship("Property")
    vendor = relationship("Vendor")

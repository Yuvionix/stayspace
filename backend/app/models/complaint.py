import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Enum
from sqlalchemy.orm import relationship

from app.db.database import Base


class ComplaintCategory(str, enum.Enum):
    plumbing = "plumbing"
    electrical = "electrical"
    security = "security"
    housekeeping = "housekeeping"
    other = "other"


class ComplaintUrgency(str, enum.Enum):
    low = "low"
    medium = "medium"
    high = "high"


class ComplaintStatus(str, enum.Enum):
    open = "open"
    in_progress = "in_progress"
    resolved = "resolved"


class Complaint(Base):
    __tablename__ = "complaints"

    id = Column(Integer, primary_key=True, index=True)
    member_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    lease_id = Column(Integer, ForeignKey("leases.id"), nullable=True)
    text = Column(Text, nullable=False)
    category = Column(Enum(ComplaintCategory), default=ComplaintCategory.other)
    urgency = Column(Enum(ComplaintUrgency), default=ComplaintUrgency.low)
    status = Column(Enum(ComplaintStatus), default=ComplaintStatus.open)
    created_at = Column(DateTime, default=datetime.utcnow)

    member = relationship("User", back_populates="complaints")
    lease = relationship("Lease")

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
        return self.member.name if self.member else None

    @property
    def renter_email(self):
        return self.member.email if self.member else None

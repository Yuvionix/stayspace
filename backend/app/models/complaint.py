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
    text = Column(Text, nullable=False)
    category = Column(Enum(ComplaintCategory), default=ComplaintCategory.other)
    urgency = Column(Enum(ComplaintUrgency), default=ComplaintUrgency.low)
    status = Column(Enum(ComplaintStatus), default=ComplaintStatus.open)
    created_at = Column(DateTime, default=datetime.utcnow)

    member = relationship("User", back_populates="complaints")

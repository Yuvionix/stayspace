import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from app.db.database import Base


class NotificationChannel(str, enum.Enum):
    in_app = "in_app"
    email = "email"
    sms = "sms"
    whatsapp = "whatsapp"


class NotificationType(str, enum.Enum):
    rent_due = "rent_due"
    rent_overdue = "rent_overdue"
    payment_received = "payment_received"
    payment_failed = "payment_failed"
    document_uploaded = "document_uploaded"
    document_verified = "document_verified"
    document_rejected = "document_rejected"
    lease_expiring = "lease_expiring"
    maintenance_created = "maintenance_created"
    maintenance_updated = "maintenance_updated"
    emergency_alert = "emergency_alert"
    complaint_created = "complaint_created"
    move_out_requested = "move_out_requested"
    settlement_ready = "settlement_ready"
    refund_completed = "refund_completed"
    notice = "notice"
    general = "general"


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, default=1)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    notification_type = Column(Enum(NotificationType), default=NotificationType.general)
    channel = Column(Enum(NotificationChannel), default=NotificationChannel.in_app)
    title = Column(String(200), nullable=False)
    message = Column(Text, nullable=False)
    link = Column(String(255), nullable=True)  # deep link or route
    is_read = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, index=True)

    user = relationship("User")


class Notice(Base):
    """Property communication announcements with precise targeting."""
    __tablename__ = "notices"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, default=1)
    author_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(200), nullable=False)
    body = Column(Text, nullable=False)
    target_scope = Column(String(50), default="all")  # all, property, building, unit, tenant
    property_id = Column(Integer, ForeignKey("properties.id"), nullable=True)
    building_id = Column(Integer, ForeignKey("buildings.id"), nullable=True)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=True)
    tenant_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    priority = Column(String(20), default="normal")  # normal, urgent
    created_at = Column(DateTime, default=datetime.utcnow)

    author = relationship("User", foreign_keys=[author_id])
    property = relationship("Property")
    unit = relationship("Unit")
    tenant = relationship("User", foreign_keys=[tenant_id])

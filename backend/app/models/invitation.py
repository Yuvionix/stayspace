import enum
import secrets
from datetime import datetime, timedelta, date

from sqlalchemy import Column, Integer, String, Float, DateTime, Date, Enum, ForeignKey
from sqlalchemy.orm import relationship

from app.db.database import Base


class InvitationStatus(str, enum.Enum):
    pending = "pending"
    accepted = "accepted"
    expired = "expired"
    cancelled = "cancelled"


def _generate_token() -> str:
    return secrets.token_urlsafe(32)


class TenantInvitation(Base):
    __tablename__ = "tenant_invitations"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, default=1)
    token = Column(String(64), unique=True, index=True, default=_generate_token)
    name = Column(String(120), nullable=False)
    email = Column(String(180), nullable=False)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=False)
    bed_id = Column(Integer, ForeignKey("beds.id"), nullable=True)
    invited_by = Column(Integer, ForeignKey("users.id"), nullable=False)
    monthly_rent = Column(Float, nullable=True)  # proposed rent
    deposit_amount = Column(Float, nullable=True)  # proposed deposit
    lease_start = Column(Date, nullable=True)
    lease_end = Column(Date, nullable=True)
    notice_period_days = Column(Integer, default=30)
    status = Column(Enum(InvitationStatus), default=InvitationStatus.pending)
    created_at = Column(DateTime, default=datetime.utcnow)
    expires_at = Column(DateTime, default=lambda: datetime.utcnow() + timedelta(days=7))

    unit = relationship("Unit")
    bed = relationship("Bed")
    inviter = relationship("User")

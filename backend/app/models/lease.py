import enum
from datetime import datetime, date

from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Enum, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship

from app.db.database import Base


class LeaseStatus(str, enum.Enum):
    draft = "draft"
    pending_documents = "pending_documents"
    pending_approval = "pending_approval"
    pending_acceptance = "pending_acceptance"
    active = "active"
    notice_given = "notice_given"
    move_out_pending = "move_out_pending"
    settlement_pending = "settlement_pending"
    terminated = "terminated"
    expired = "expired"
    cancelled = "cancelled"


class AgreementStatus(str, enum.Enum):
    draft = "draft"
    sent = "sent"
    tenant_accepted = "tenant_accepted"
    owner_accepted = "owner_accepted"
    active = "active"
    expired = "expired"
    terminated = "terminated"


class Lease(Base):
    __tablename__ = "leases"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, default=1)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=False)
    bed_id = Column(Integer, ForeignKey("beds.id"), nullable=True)  # set only for shared-room leases
    tenant_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date, nullable=True)  # null = open-ended monthly tenancy
    monthly_rent = Column(Float, nullable=False)   # locked in at lease creation
    deposit_amount = Column(Float, nullable=False, default=0)
    notice_period_days = Column(Integer, default=30)
    status = Column(Enum(LeaseStatus), default=LeaseStatus.draft)
    created_at = Column(DateTime, default=datetime.utcnow)
    move_out_requested_at = Column(DateTime, nullable=True)
    move_out_date = Column(Date, nullable=True)

    # Move-in tracking
    move_in_confirmed = Column(Boolean, default=False)
    move_in_confirmed_at = Column(DateTime, nullable=True)

    unit = relationship("Unit", back_populates="leases")
    bed = relationship("Bed", back_populates="leases")
    tenant = relationship("User")
    invoices = relationship("RentInvoice", back_populates="lease", cascade="all, delete-orphan")
    deposit_record = relationship("DepositRecord", back_populates="lease", uselist=False, cascade="all, delete-orphan")
    agreements = relationship("RentalAgreement", back_populates="lease", cascade="all, delete-orphan")
    move_in_checklist = relationship("MoveInChecklist", back_populates="lease", uselist=False, cascade="all, delete-orphan")
    move_out_inspection = relationship("MoveOutInspection", back_populates="lease", uselist=False, cascade="all, delete-orphan")


class RentalAgreement(Base):
    __tablename__ = "rental_agreements"

    id = Column(Integer, primary_key=True, index=True)
    lease_id = Column(Integer, ForeignKey("leases.id"), nullable=False)
    version = Column(Integer, default=1, nullable=False)
    title = Column(String(200), default="Standard Residential Lease Agreement")
    content_text = Column(Text, nullable=False)
    document_path = Column(String(500), nullable=True)
    status = Column(Enum(AgreementStatus), default=AgreementStatus.draft)
    tenant_accepted = Column(Boolean, default=False)
    tenant_accepted_at = Column(DateTime, nullable=True)
    owner_accepted = Column(Boolean, default=False)
    owner_accepted_at = Column(DateTime, nullable=True)
    effective_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    lease = relationship("Lease", back_populates="agreements")

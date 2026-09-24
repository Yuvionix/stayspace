import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, Text, DateTime, Enum, ForeignKey, Boolean
from sqlalchemy.orm import relationship

from app.db.database import Base


class RefundStatus(str, enum.Enum):
    held = "held"
    settled = "settled"
    pending = "pending"
    processing = "processing"
    completed = "completed"
    failed = "failed"


class DepositRecord(Base):
    __tablename__ = "deposit_records"

    id = Column(Integer, primary_key=True, index=True)
    lease_id = Column(Integer, ForeignKey("leases.id"), unique=True, nullable=False)
    amount = Column(Float, nullable=False)
    received_at = Column(DateTime, default=datetime.utcnow)
    method = Column(String(30), default="cash")
    payment_reference = Column(String(120), nullable=True)
    refund_status = Column(Enum(RefundStatus), default=RefundStatus.held)

    lease = relationship("Lease", back_populates="deposit_record")
    settlement = relationship("Settlement", back_populates="deposit_record", uselist=False, cascade="all, delete-orphan")


class Settlement(Base):
    """Immutable once finalized — deductions must be explainable with itemized amounts
    and mandatory notes, per Sections 30-34."""
    __tablename__ = "settlements"

    id = Column(Integer, primary_key=True, index=True)
    deposit_record_id = Column(Integer, ForeignKey("deposit_records.id"), unique=True, nullable=False)
    deposit_amount = Column(Float, nullable=False)
    outstanding_rent = Column(Float, default=0)
    utility_charges = Column(Float, default=0)
    late_fees = Column(Float, default=0)
    damage_deductions = Column(Float, default=0)
    deduction_notes = Column(Text, nullable=True)  # required whenever damage_deductions > 0
    other_charges = Column(Float, default=0)
    credits = Column(Float, default=0)
    refund_amount = Column(Float, nullable=False)
    finalized = Column(Boolean, default=False)
    finalized_at = Column(DateTime, nullable=True)
    finalized_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    tenant_acknowledged = Column(Boolean, default=False)
    tenant_acknowledged_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    deposit_record = relationship("DepositRecord", back_populates="settlement")
    finalizer = relationship("User", foreign_keys=[finalized_by])
    refund = relationship("RefundRecord", back_populates="settlement", uselist=False, cascade="all, delete-orphan")


class RefundRecord(Base):
    __tablename__ = "refund_records"

    id = Column(Integer, primary_key=True, index=True)
    settlement_id = Column(Integer, ForeignKey("settlements.id"), unique=True, nullable=False)
    amount = Column(Float, nullable=False)
    method = Column(String(50), default="bank_transfer")  # upi, bank_transfer, gateway_refund
    refund_reference = Column(String(120), nullable=True)
    status = Column(Enum(RefundStatus), default=RefundStatus.pending)
    payout_account_details = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)
    processed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    settlement = relationship("Settlement", back_populates="refund")

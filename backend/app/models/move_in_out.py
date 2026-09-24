from datetime import datetime, date
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, Date, Boolean, ForeignKey
from sqlalchemy.orm import relationship

from app.db.database import Base


class MoveInChecklist(Base):
    __tablename__ = "move_in_checklists"

    id = Column(Integer, primary_key=True, index=True)
    lease_id = Column(Integer, ForeignKey("leases.id"), unique=True, nullable=False)
    keys_handed_over = Column(Boolean, default=False)
    meter_reading_electricity = Column(Float, nullable=True)
    meter_reading_water = Column(Float, nullable=True)
    meter_reading_gas = Column(Float, nullable=True)
    condition_notes = Column(Text, nullable=True)
    photos = Column(Text, nullable=True)  # JSON-encoded array of file paths
    tenant_confirmed = Column(Boolean, default=False)
    tenant_confirmed_at = Column(DateTime, nullable=True)
    owner_confirmed = Column(Boolean, default=False)
    owner_confirmed_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)

    lease = relationship("Lease", back_populates="move_in_checklist")


class MoveOutInspection(Base):
    __tablename__ = "move_out_inspections"

    id = Column(Integer, primary_key=True, index=True)
    lease_id = Column(Integer, ForeignKey("leases.id"), unique=True, nullable=False)
    inspection_date = Column(Date, default=date.today)
    keys_returned = Column(Boolean, default=False)
    keys_returned_count = Column(Integer, default=0)
    final_reading_electricity = Column(Float, nullable=True)
    final_reading_water = Column(Float, nullable=True)
    final_reading_gas = Column(Float, nullable=True)
    condition_summary = Column(Text, nullable=True)
    photos = Column(Text, nullable=True)  # JSON-encoded array
    inspector_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    completed = Column(Boolean, default=False)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    lease = relationship("Lease", back_populates="move_out_inspection")
    inspector = relationship("User")
    damage_assessments = relationship("DamageAssessment", back_populates="inspection", cascade="all, delete-orphan")


class DamageAssessment(Base):
    __tablename__ = "damage_assessments"

    id = Column(Integer, primary_key=True, index=True)
    inspection_id = Column(Integer, ForeignKey("move_out_inspections.id"), nullable=False)
    item_name = Column(String(150), nullable=False)
    description = Column(Text, nullable=False)
    before_photo = Column(String(500), nullable=True)
    after_photo = Column(String(500), nullable=True)
    estimated_cost = Column(Float, nullable=False, default=0)
    actual_cost = Column(Float, nullable=True)
    invoice_receipt_path = Column(String(500), nullable=True)
    tenant_response = Column(Text, nullable=True)
    tenant_agreed = Column(Boolean, nullable=True)
    owner_approved = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    inspection = relationship("MoveOutInspection", back_populates="damage_assessments")

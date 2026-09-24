import enum
from datetime import datetime, date

from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Enum, ForeignKey, Boolean, Text
from sqlalchemy.orm import relationship

from app.db.database import Base


class UtilityType(str, enum.Enum):
    electricity = "electricity"
    water = "water"
    gas = "gas"
    internet = "internet"
    other = "other"


class BillingType(str, enum.Enum):
    fixed = "fixed"
    metered = "metered"
    shared = "shared"


class UtilityStatus(str, enum.Enum):
    pending = "pending"
    applied_to_invoice = "applied_to_invoice"
    paid_separately = "paid_separately"


class Meter(Base):
    __tablename__ = "meters"

    id = Column(Integer, primary_key=True, index=True)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=False)
    utility_type = Column(Enum(UtilityType), default=UtilityType.electricity, nullable=False)
    meter_number = Column(String(100), unique=True, index=True, nullable=False)
    rate_per_unit = Column(Float, default=8.0, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    unit = relationship("Unit", back_populates="meters")
    readings = relationship("MeterReading", back_populates="meter", cascade="all, delete-orphan")


class MeterReading(Base):
    __tablename__ = "meter_readings"

    id = Column(Integer, primary_key=True, index=True)
    meter_id = Column(Integer, ForeignKey("meters.id"), nullable=False)
    reading_date = Column(Date, default=date.today, nullable=False)
    previous_reading = Column(Float, nullable=False)
    current_reading = Column(Float, nullable=False)
    units_consumed = Column(Float, nullable=False)
    rate_per_unit = Column(Float, nullable=False)
    amount = Column(Float, nullable=False)
    photo_path = Column(String(500), nullable=True)
    recorded_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    meter = relationship("Meter", back_populates="readings")
    recorder = relationship("User")


class UtilityBill(Base):
    __tablename__ = "utility_bills"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, default=1)
    property_id = Column(Integer, ForeignKey("properties.id"), nullable=False)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=True)
    lease_id = Column(Integer, ForeignKey("leases.id"), nullable=True)
    utility_type = Column(Enum(UtilityType), nullable=False)
    billing_type = Column(Enum(BillingType), default=BillingType.metered)
    period = Column(String(20), nullable=False)  # "2026-11"
    amount = Column(Float, nullable=False)
    status = Column(Enum(UtilityStatus), default=UtilityStatus.pending)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    property = relationship("Property")
    unit = relationship("Unit")
    lease = relationship("Lease")

import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Float, Text, Boolean, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship

from app.db.database import Base


class UnitType(str, enum.Enum):
    flat = "flat"
    apartment = "apartment"
    room = "room"
    studio = "studio"
    shop = "shop"
    other = "other"


class UnitStatus(str, enum.Enum):
    available = "available"
    reserved = "reserved"
    occupied = "occupied"
    partially_occupied = "partially_occupied"
    under_maintenance = "under_maintenance"
    notice_period = "notice_period"


class Unit(Base):
    __tablename__ = "units"

    id = Column(Integer, primary_key=True, index=True)
    floor_id = Column(Integer, ForeignKey("floors.id"), nullable=False)
    unit_number = Column(String(50), nullable=False)
    unit_type = Column(Enum(UnitType), nullable=False, default=UnitType.room)
    description = Column(Text, nullable=True)
    area_sqft = Column(Float, nullable=True)
    bedrooms = Column(Integer, default=1)
    bathrooms = Column(Integer, default=1)
    furnished = Column(Boolean, default=True)
    monthly_rent = Column(Float, nullable=False)
    daily_rate = Column(Float, nullable=True)  # for short-stay lodge units
    deposit_amount = Column(Float, nullable=False, default=0)
    has_ac = Column(Boolean, default=False)
    has_attached_bath = Column(Boolean, default=False)
    food_included = Column(Boolean, default=False)
    wifi_included = Column(Boolean, default=True)
    max_occupancy = Column(Integer, default=1)
    status = Column(Enum(UnitStatus), default=UnitStatus.available)
    created_at = Column(DateTime, default=datetime.utcnow)

    floor = relationship("Floor", back_populates="units")
    beds = relationship("Bed", back_populates="unit", cascade="all, delete-orphan")
    leases = relationship("Lease", back_populates="unit")
    inventory_items = relationship("InventoryItem", back_populates="unit", cascade="all, delete-orphan")
    meters = relationship("Meter", back_populates="unit", cascade="all, delete-orphan")


class BedStatus(str, enum.Enum):
    available = "available"
    reserved = "reserved"
    occupied = "occupied"
    maintenance = "maintenance"


class Bed(Base):
    """Created for shared student rooms / lodges where each bed is leased independently."""
    __tablename__ = "beds"

    id = Column(Integer, primary_key=True, index=True)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=False)
    label = Column(String(20), nullable=False)  # "Bed A", "Bed B", "Bed 1", etc.
    status = Column(Enum(BedStatus), default=BedStatus.available)

    unit = relationship("Unit", back_populates="beds")
    leases = relationship("Lease", back_populates="bed")

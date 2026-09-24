import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, Enum, ForeignKey, Float
from sqlalchemy.orm import relationship

from app.db.database import Base


class PropertyType(str, enum.Enum):
    apartment = "apartment"
    independent_house = "independent_house"
    pg = "pg"
    hostel = "hostel"
    student_lodge = "student_lodge"
    room_rental = "room_rental"
    commercial = "commercial"
    other = "other"


class PropertyStatus(str, enum.Enum):
    active = "active"
    archived = "archived"  # never hard-deleted once it has financial history


class Property(Base):
    __tablename__ = "properties"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, default=1)
    name = Column(String(150), nullable=False)
    property_type = Column(Enum(PropertyType), nullable=False, default=PropertyType.apartment)
    address = Column(String(255), nullable=True)
    city = Column(String(100), nullable=True)
    state = Column(String(100), nullable=True)
    country = Column(String(50), default="India")
    pincode = Column(String(20), nullable=True)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    description = Column(Text, nullable=True)
    photos = Column(Text, nullable=True)  # JSON-encoded array of URLs/paths
    amenities = Column(Text, nullable=True)  # JSON-encoded array of amenity tags
    status = Column(Enum(PropertyStatus), default=PropertyStatus.active)
    created_at = Column(DateTime, default=datetime.utcnow)

    organization = relationship("Organization", back_populates="properties")
    buildings = relationship("Building", back_populates="property", cascade="all, delete-orphan")


class Building(Base):
    __tablename__ = "buildings"

    id = Column(Integer, primary_key=True, index=True)
    property_id = Column(Integer, ForeignKey("properties.id"), nullable=False)
    name = Column(String(100), nullable=False)

    property = relationship("Property", back_populates="buildings")
    floors = relationship("Floor", back_populates="building", cascade="all, delete-orphan")


class Floor(Base):
    __tablename__ = "floors"

    id = Column(Integer, primary_key=True, index=True)
    building_id = Column(Integer, ForeignKey("buildings.id"), nullable=False)
    label = Column(String(50), nullable=False)  # "Ground", "3rd Floor", etc.

    building = relationship("Building", back_populates="floors")
    units = relationship("Unit", back_populates="floor", cascade="all, delete-orphan")

import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, Boolean, DateTime, Enum, ForeignKey
from sqlalchemy.orm import relationship

from app.db.database import Base


class Role(str, enum.Enum):
    super_admin = "super_admin"            # Platform-wide administrator
    admin = "admin"                        # Property Owner (legacy alias)
    owner = "owner"                        # Property Owner (Yadav)
    staff = "staff"                        # Property Manager (legacy alias)
    property_manager = "property_manager"  # Property Manager
    member = "member"                      # Tenant (legacy alias)
    tenant = "tenant"                      # Tenant (flats & general rentals)
    student = "student"                    # Student / lodge renter


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, default=1)
    name = Column(String(120), nullable=False)
    email = Column(String(180), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    role = Column(Enum(Role), nullable=False, default=Role.member)
    is_active = Column(Boolean, default=True, nullable=False)

    # Legacy fields preserved for backward compatibility
    unit_number = Column(String(20), nullable=True)
    phone = Column(String(20), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    can_view_financials = Column(Boolean, default=False)
    emergency_contact = Column(String(120), nullable=True)
    is_student = Column(Boolean, default=False)

    # Relationships
    organization = relationship("Organization", back_populates="users")
    complaints = relationship("Complaint", back_populates="member")
    tenant_profile = relationship("TenantProfile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    emergency_contacts = relationship("EmergencyContact", back_populates="tenant", cascade="all, delete-orphan")
    payment_details = relationship("PaymentDetails", back_populates="user", uselist=False, cascade="all, delete-orphan")

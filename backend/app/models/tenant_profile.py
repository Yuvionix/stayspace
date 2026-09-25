from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Date, DateTime, Boolean, ForeignKey
from sqlalchemy.orm import relationship

from app.db.database import Base


class TenantProfile(Base):
    __tablename__ = "tenant_profiles"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    full_name = Column(String(150), nullable=False)
    phone = Column(String(30), nullable=True)
    date_of_birth = Column(Date, nullable=True)
    photo_path = Column(String(500), nullable=True)
    permanent_address = Column(Text, nullable=True)
    current_address = Column(Text, nullable=True)
    origin_city = Column(String(120), nullable=True)
    purpose_of_stay = Column(String(80), nullable=True)
    occupation = Column(String(120), nullable=True)
    age = Column(Integer, nullable=True)
    guardian_name = Column(String(120), nullable=True)
    guardian_phone = Column(String(30), nullable=True)

    # Student specifics
    is_student = Column(Boolean, default=False)
    college_name = Column(String(180), nullable=True)
    student_id_number = Column(String(80), nullable=True)
    course = Column(String(100), nullable=True)
    year_of_study = Column(String(20), nullable=True)

    # Employment specifics
    is_employed = Column(Boolean, default=False)
    employer_name = Column(String(180), nullable=True)
    designation = Column(String(100), nullable=True)
    office_address = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="tenant_profile")


class EmergencyContact(Base):
    __tablename__ = "emergency_contacts"

    id = Column(Integer, primary_key=True, index=True)
    tenant_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    name = Column(String(120), nullable=False)
    relationship_to_tenant = Column(String(50), nullable=False)  # Parent, Sibling, Friend, Guardian
    phone = Column(String(30), nullable=False)
    alternate_phone = Column(String(30), nullable=True)
    is_primary = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    tenant = relationship("User", back_populates="emergency_contacts")


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    token = Column(String(100), unique=True, index=True, nullable=False)
    expires_at = Column(DateTime, nullable=False)
    used = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    user = relationship("User")

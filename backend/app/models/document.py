import enum
from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship

from app.db.database import Base


class DocumentType(str, enum.Enum):
    aadhar = "aadhar"
    pan_card = "pan_card"
    passport = "passport"
    student_id = "student_id"
    driving_license = "driving_license"
    address_proof = "address_proof"
    employment_proof = "employment_proof"
    rental_agreement = "rental_agreement"
    photo = "photo"
    other = "other"


class VerificationStatus(str, enum.Enum):
    required = "required"
    pending = "pending"
    under_review = "under_review"
    verified = "verified"
    rejected = "rejected"
    expired = "expired"


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, default=1)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    doc_type = Column(Enum(DocumentType), nullable=False)
    original_filename = Column(String(255), nullable=False)
    stored_path = Column(String(500), nullable=False)  # stored in private object storage / secure directory
    content_type = Column(String(100), nullable=True)
    file_size_bytes = Column(Integer, nullable=True)
    status = Column(Enum(VerificationStatus), default=VerificationStatus.pending)
    rejection_reason = Column(Text, nullable=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)
    reviewed_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    reviewed_at = Column(DateTime, nullable=True)

    user = relationship("User", foreign_keys=[user_id])
    reviewer = relationship("User", foreign_keys=[reviewed_by])
    access_logs = relationship("DocumentAccessLog", back_populates="document", cascade="all, delete-orphan")


class DocumentAccessLog(Base):
    __tablename__ = "document_access_logs"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String(50), nullable=False)  # uploaded, viewed, downloaded, verified, rejected
    ip_address = Column(String(50), nullable=True)
    accessed_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="access_logs")
    user = relationship("User")

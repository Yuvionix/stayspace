from datetime import datetime

from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.db.database import Base


class PaymentDetails(Base):
    """
    Payout/refund banking details for a flat owner — kept as its own table
    (not columns on User) since it's sensitive, optional, and only ever
    read by the owner themselves or an admin processing a refund/payout.
    A real deployment would encrypt account_number at rest; this scaffold
    stores it directly and flags that as a known gap (see README).
    """
    __tablename__ = "payment_details"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    account_holder_name = Column(String(120), nullable=False)
    bank_name = Column(String(120), nullable=False)
    account_number = Column(String(30), nullable=False)
    ifsc_code = Column(String(20), nullable=False)
    upi_id = Column(String(100), nullable=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    user = relationship("User", back_populates="payment_details")

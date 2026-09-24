import enum
from datetime import datetime, date

from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Enum, ForeignKey, Text
from sqlalchemy.orm import relationship

from app.db.database import Base


class ExpenseCategory(str, enum.Enum):
    maintenance = "maintenance"
    electricity = "electricity"
    water = "water"
    internet = "internet"
    cleaning = "cleaning"
    security = "security"
    staff = "staff"
    repairs = "repairs"
    property_tax = "property_tax"
    other = "other"


class Vendor(Base):
    __tablename__ = "vendors"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, default=1)
    name = Column(String(150), nullable=False)
    category = Column(String(80), nullable=False)  # plumbing, electrical, carpentry, housekeeping
    phone = Column(String(30), nullable=False)
    email = Column(String(180), nullable=True)
    address = Column(Text, nullable=True)
    status = Column(String(20), default="active")  # active, inactive
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    expenses = relationship("Expense", back_populates="vendor")


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    organization_id = Column(Integer, ForeignKey("organizations.id"), nullable=True, default=1)
    property_id = Column(Integer, ForeignKey("properties.id"), nullable=False)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=True)
    vendor_id = Column(Integer, ForeignKey("vendors.id"), nullable=True)
    category = Column(Enum(ExpenseCategory), default=ExpenseCategory.other, nullable=False)
    title = Column(String(200), nullable=False)
    amount = Column(Float, nullable=False)
    expense_date = Column(Date, default=date.today, nullable=False)
    payment_method = Column(String(50), default="bank_transfer")  # cash, bank_transfer, upi, cheque
    receipt_path = Column(String(500), nullable=True)
    notes = Column(Text, nullable=True)
    recorded_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    property = relationship("Property")
    unit = relationship("Unit")
    vendor = relationship("Vendor", back_populates="expenses")
    recorder = relationship("User")

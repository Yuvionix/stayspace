import enum
from datetime import date
from sqlalchemy import Column, Integer, String, Float, ForeignKey, Enum, Date, Text
from sqlalchemy.orm import relationship

from app.db.database import Base


class ItemCondition(str, enum.Enum):
    new = "new"
    good = "good"
    fair = "fair"
    worn = "worn"
    damaged = "damaged"
    missing = "missing"


class InventoryItem(Base):
    """Furnished-unit inventory items with condition tracking for move-in/out."""
    __tablename__ = "inventory_items"

    id = Column(Integer, primary_key=True, index=True)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=False)
    name = Column(String(100), nullable=False)
    category = Column(String(50), default="furniture")  # furniture, appliance, fixture, electronics
    quantity = Column(Integer, default=1)
    condition = Column(Enum(ItemCondition), default=ItemCondition.good)
    serial_number = Column(String(100), nullable=True)
    purchase_date = Column(Date, nullable=True)
    purchase_cost = Column(Float, nullable=True)
    move_in_condition = Column(Enum(ItemCondition), default=ItemCondition.good)
    move_out_condition = Column(Enum(ItemCondition), nullable=True)
    notes = Column(Text, nullable=True)

    unit = relationship("Unit", back_populates="inventory_items")

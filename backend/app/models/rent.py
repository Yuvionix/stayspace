import enum
from datetime import datetime, date

from sqlalchemy import Column, Integer, String, Float, Date, DateTime, Enum, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship

from app.db.database import Base


class InvoiceStatus(str, enum.Enum):
    draft = "draft"
    issued = "issued"
    upcoming = "upcoming"  # legacy alias
    due = "due"
    partially_paid = "partially_paid"
    paid = "paid"
    overdue = "overdue"
    waived = "waived"
    void = "void"
    cancelled = "cancelled"


class PaymentMethod(str, enum.Enum):
    upi = "upi"
    card = "card"
    net_banking = "net_banking"
    bank_transfer = "bank_transfer"
    cash = "cash"
    razorpay = "razorpay"
    online_gateway = "online_gateway"
    other = "other"


class PaymentStatus(str, enum.Enum):
    pending = "pending"
    success = "success"
    failed = "failed"
    refunded = "refunded"


class RentInvoice(Base):
    __tablename__ = "rent_invoices"

    id = Column(Integer, primary_key=True, index=True)
    lease_id = Column(Integer, ForeignKey("leases.id"), nullable=True)
    invoice_number = Column(String(50), unique=True, index=True, nullable=True)
    period = Column(String(20), nullable=False)  # "DD-MM-YYYY"; legacy "YYYY-MM" accepted
    tenant_name = Column(String(150), nullable=True)  # snapshot for manually generated invoices
    unit_number = Column(String(50), nullable=True)
    amount = Column(Float, nullable=False)  # base rent
    base_rent = Column(Float, nullable=False, default=0)
    utility_charges = Column(Float, default=0)
    late_fee = Column(Float, default=0)
    discount = Column(Float, default=0)
    adjustment = Column(Float, default=0)
    due_date = Column(Date, nullable=False)
    status = Column(Enum(InvoiceStatus), default=InvoiceStatus.upcoming)
    generated_at = Column(DateTime, default=datetime.utcnow)

    lease = relationship("Lease", back_populates="invoices")
    payments = relationship("Payment", back_populates="invoice", cascade="all, delete-orphan")
    payment_orders = relationship("PaymentOrder", back_populates="invoice", cascade="all, delete-orphan")
    receipts = relationship("Receipt", back_populates="invoice", cascade="all, delete-orphan")

    @property
    def total_amount(self) -> float:
        # Base rent (or amount) + utility_charges + late_fee + adjustment - discount
        base = self.base_rent if self.base_rent > 0 else self.amount
        return max(0.0, round(base + (self.utility_charges or 0) + (self.late_fee or 0) + (self.adjustment or 0) - (self.discount or 0), 2))

    @property
    def amount_paid(self) -> float:
        return round(sum(p.amount for p in self.payments if p.status == PaymentStatus.success), 2)

    @property
    def amount_due(self) -> float:
        return max(0.0, round(self.total_amount - self.amount_paid, 2))


class Payment(Base):
    __tablename__ = "rent_payments"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("rent_invoices.id"), nullable=False)
    amount = Column(Float, nullable=False)
    method = Column(Enum(PaymentMethod), default=PaymentMethod.cash)
    status = Column(Enum(PaymentStatus), default=PaymentStatus.success)
    reference = Column(String(120), nullable=True)  # transaction/UTR number
    gateway_order_id = Column(String(120), nullable=True)
    gateway_payment_id = Column(String(120), nullable=True)
    idempotency_key = Column(String(120), unique=True, nullable=True)
    notes = Column(Text, nullable=True)
    proof_path = Column(String(500), nullable=True)
    proof_filename = Column(String(255), nullable=True)
    proof_content_type = Column(String(100), nullable=True)
    recorded_by = Column(Integer, ForeignKey("users.id"), nullable=True)  # staff who recorded manual payment
    paid_at = Column(DateTime, default=datetime.utcnow)

    invoice = relationship("RentInvoice", back_populates="payments")
    recorder = relationship("User", foreign_keys=[recorded_by])
    receipt = relationship("Receipt", back_populates="payment", uselist=False, cascade="all, delete-orphan")


class PaymentOrder(Base):
    """Tracks gateway checkout orders before payment is captured."""
    __tablename__ = "payment_orders"

    id = Column(Integer, primary_key=True, index=True)
    invoice_id = Column(Integer, ForeignKey("rent_invoices.id"), nullable=False)
    order_id = Column(String(100), unique=True, index=True, nullable=False)  # gateway order id
    amount = Column(Float, nullable=False)
    currency = Column(String(10), default="INR")
    status = Column(String(30), default="created")  # created, attempted, paid, failed
    idempotency_key = Column(String(100), unique=True, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    invoice = relationship("RentInvoice", back_populates="payment_orders")


class PaymentWebhookEvent(Base):
    """Idempotency log for gateway webhooks to prevent duplicate processing."""
    __tablename__ = "payment_webhook_events"

    id = Column(Integer, primary_key=True, index=True)
    event_id = Column(String(120), unique=True, index=True, nullable=False)
    event_type = Column(String(80), nullable=False)
    payload = Column(Text, nullable=False)  # JSON raw payload
    processed = Column(Boolean, default=False)
    processed_at = Column(DateTime, default=datetime.utcnow)


class Receipt(Base):
    """Formal payment receipt with verifiable receipt number."""
    __tablename__ = "receipts"

    id = Column(Integer, primary_key=True, index=True)
    receipt_number = Column(String(50), unique=True, index=True, nullable=False)
    invoice_id = Column(Integer, ForeignKey("rent_invoices.id"), nullable=False)
    payment_id = Column(Integer, ForeignKey("rent_payments.id"), nullable=False)
    amount = Column(Float, nullable=False)
    payment_method = Column(String(50), nullable=False)
    transaction_reference = Column(String(120), nullable=True)
    issued_to_name = Column(String(150), nullable=False)
    property_name = Column(String(150), nullable=False)
    unit_number = Column(String(50), nullable=False)
    period = Column(String(30), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    invoice = relationship("RentInvoice", back_populates="receipts")
    payment = relationship("Payment", back_populates="receipt")

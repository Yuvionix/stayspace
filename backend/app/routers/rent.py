from datetime import date, datetime

import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.deps import require_role, get_current_user
from app.db.database import get_db
from app.models.lease import Lease, LeaseStatus
from app.models.rent import RentInvoice, InvoiceStatus, Payment, PaymentStatus
from app.models.property_hierarchy import Floor, Building, Property
from app.models.user import User, Role
from app.models.unit import Unit
from app.schemas.rent import GenerateInvoicesRequest, RentInvoiceOut, PaymentCreate, PaymentOut, PaymentRejection
from app.services.ai import risk_model
from app.core.audit import notify, record_audit
from app.models.notification import NotificationType

router = APIRouter(prefix="/rent", tags=["rent"])
PAYMENT_PROOF_DIR = Path(__file__).resolve().parent.parent.parent / "uploads" / "payment-proofs"
PAYMENT_PROOF_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_PROOF_TYPES = {"image/jpeg", "image/png", "application/pdf"}
MAX_PROOF_SIZE = 8 * 1024 * 1024


def _staff_invoice_access(db: Session, invoice: RentInvoice | None, user: User) -> None:
    if invoice is None:
        raise HTTPException(status_code=404, detail="Invoice not found")
    if user.organization_id is None or invoice.lease_id is None:
        raise HTTPException(status_code=403, detail="Invoice is not in your organization")
    allowed = (db.query(Lease.id).join(Unit, Lease.unit_id == Unit.id)
               .join(Floor, Unit.floor_id == Floor.id).join(Building, Floor.building_id == Building.id)
               .join(Property, Building.property_id == Property.id)
               .filter(Lease.id == invoice.lease_id, Property.organization_id == user.organization_id).first())
    if not allowed:
        raise HTTPException(status_code=403, detail="Invoice is not in your organization")


def _organization_leases(db: Session, user: User):
    query = (db.query(Lease).join(Unit, Lease.unit_id == Unit.id)
             .join(Floor, Unit.floor_id == Floor.id).join(Building, Floor.building_id == Building.id)
             .join(Property, Building.property_id == Property.id))
    if user.organization_id is None:
        return query.filter(False)
    return query.filter(Property.organization_id == user.organization_id)


def _organization_invoices(db: Session, user: User):
    lease_ids = _organization_leases(db, user).with_entities(Lease.id)
    return db.query(RentInvoice).filter(RentInvoice.lease_id.in_(lease_ids))


def _update_invoice_status(invoice: RentInvoice) -> None:
    if invoice.amount_paid >= invoice.total_amount:
        invoice.status = InvoiceStatus.paid
    elif invoice.amount_paid > 0:
        invoice.status = InvoiceStatus.partially_paid


@router.post("/invoices/generate", response_model=list[RentInvoiceOut])
def generate_invoices(
    payload: GenerateInvoicesRequest,
    db: Session = Depends(get_db),
    owner: User = Depends(require_role(Role.admin, Role.staff)),
):
    """One invoice per ACTIVE lease for the given period. Idempotent —
    re-running for the same period skips leases that already have one."""
    try:
        if len(payload.period) == 10:
            due = datetime.strptime(payload.period, "%d-%m-%Y").date()
        else:
            year, month = (int(x) for x in payload.period.split("-"))
            due = date(year, month, min(payload.due_day, 28))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail="period must use DD-MM-YYYY") from exc

    active_leases = _organization_leases(db, owner).filter(Lease.status.in_([LeaseStatus.active, LeaseStatus.notice_given])).all()
    if payload.unit_id:
        active_leases = [lease for lease in active_leases if lease.unit_id == payload.unit_id]
    if payload.tenant_name:
        active_leases = [lease for lease in active_leases if lease.tenant and lease.tenant.name.lower() == payload.tenant_name.lower()]
    existing_periods = {
        (inv.lease_id, inv.period)
        for inv in _organization_invoices(db, owner).filter(RentInvoice.period == payload.period).all()
    }

    created = []
    for lease in active_leases:
        if (lease.id, payload.period) in existing_periods:
            continue
        invoice = RentInvoice(
            lease_id=lease.id,
            period=payload.period,
            amount=lease.monthly_rent,
            tenant_name=lease.tenant.name if lease.tenant else payload.tenant_name,
            unit_number=lease.unit.unit_number if lease.unit else None,
            due_date=due,
        )
        db.add(invoice)
        created.append(invoice)

    if payload.tenant_name and payload.amount is not None:
        if not active_leases:
            raise HTTPException(status_code=400, detail="Select a flat/room with an active lease for a manual invoice")
        for invoice in created:
            invoice.amount = payload.amount
            invoice.tenant_name = payload.tenant_name

    db.commit()
    for inv in created:
        db.refresh(inv)
    return created


@router.post("/invoices/mark-overdue", response_model=list[RentInvoiceOut])
def mark_overdue_invoices(
    db: Session = Depends(get_db),
    owner: User = Depends(require_role(Role.admin, Role.staff)),
):
    """Stands in for a scheduled job (APScheduler, per the roadmap) until
    that's wired up — flips any DUE invoice past its due date to OVERDUE."""
    today = date.today()
    stale = _organization_invoices(db, owner).filter(
        RentInvoice.status.in_([InvoiceStatus.upcoming, InvoiceStatus.due]),
        RentInvoice.due_date < today,
    ).all()
    for inv in stale:
        inv.status = InvoiceStatus.overdue
    db.commit()
    for inv in stale:
        db.refresh(inv)
    return stale


@router.get("/invoices", response_model=list[RentInvoiceOut])
def list_invoices(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if current_user.role in {Role.admin, Role.staff}:
        return _organization_invoices(db, current_user).order_by(RentInvoice.due_date.desc()).all()
    lease_ids = [l.id for l in db.query(Lease).filter(Lease.tenant_id == current_user.id).all()]
    return db.query(RentInvoice).filter(RentInvoice.lease_id.in_(lease_ids)).all() if lease_ids else []


@router.post("/payments", response_model=PaymentOut)
def record_payment(
    payload: PaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    invoice = db.query(RentInvoice).filter(RentInvoice.id == payload.invoice_id).with_for_update().first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")

    lease = db.query(Lease).filter(Lease.id == invoice.lease_id).first() if invoice.lease_id else None
    if current_user.role not in {Role.admin, Role.staff} and (not lease or lease.tenant_id != current_user.id):
        raise HTTPException(status_code=403, detail="Not your invoice")
    if current_user.role in {Role.admin, Role.staff}:
        _staff_invoice_access(db, invoice, current_user)
    if invoice.status in {InvoiceStatus.paid, InvoiceStatus.waived, InvoiceStatus.void, InvoiceStatus.cancelled}:
        raise HTTPException(status_code=400, detail="This invoice cannot accept payments")
    if payload.amount > invoice.amount_due:
        raise HTTPException(status_code=400, detail="Payment exceeds the amount due")
    if db.query(Payment.id).filter(Payment.invoice_id == invoice.id, Payment.status == PaymentStatus.pending).first():
        raise HTTPException(status_code=409, detail="A payment for this invoice is already awaiting verification")

    payment = Payment(
        invoice_id=invoice.id,
        amount=payload.amount,
        method=payload.method,
        reference=payload.reference,
        notes=payload.notes,
        status=PaymentStatus.success if current_user.role in {Role.admin, Role.staff} else PaymentStatus.pending,
        recorded_by=current_user.id if current_user.role in {Role.admin, Role.staff} else None,
    )
    db.add(payment)
    db.flush()

    _update_invoice_status(invoice)

    if lease and lease.tenant:
        message = "Payment recorded" if payment.status == PaymentStatus.success else "Payment reported; awaiting verification"
        notify(db, lease.tenant, NotificationType.payment_received, message, f"Payment of ₹{payload.amount:,.2f} for invoice #{invoice.id}: {message.lower()}.", "/member/rent")
    record_audit(db, current_user, "payment.recorded", "Payment", payment.id, new_value={"invoice_id": invoice.id, "amount": payload.amount, "method": payload.method.value})
    db.commit()
    db.refresh(payment)
    return payment


@router.get("/payments", response_model=list[PaymentOut])
def list_pending_payments(db: Session = Depends(get_db), staff: User = Depends(require_role(Role.admin, Role.staff))):
    if staff.organization_id is None:
        return []
    return (db.query(Payment).join(RentInvoice, Payment.invoice_id == RentInvoice.id)
            .join(Lease, RentInvoice.lease_id == Lease.id).join(Unit, Lease.unit_id == Unit.id)
            .join(Floor, Unit.floor_id == Floor.id).join(Building, Floor.building_id == Building.id)
            .join(Property, Building.property_id == Property.id)
            .filter(Property.organization_id == staff.organization_id, Payment.status == PaymentStatus.pending)
            .order_by(Payment.paid_at.desc()).all())


@router.get("/payments/mine", response_model=list[PaymentOut])
def list_my_pending_payments(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return (db.query(Payment).join(RentInvoice, Payment.invoice_id == RentInvoice.id)
            .join(Lease, RentInvoice.lease_id == Lease.id)
            .filter(Lease.tenant_id == user.id, Payment.status == PaymentStatus.pending)
            .order_by(Payment.paid_at.desc()).all())


@router.post("/payments/{payment_id}/verify", response_model=PaymentOut)
def verify_payment(payment_id: int, db: Session = Depends(get_db), staff: User = Depends(require_role(Role.admin, Role.staff))):
    payment = db.query(Payment).filter(Payment.id == payment_id).with_for_update().first()
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    invoice = db.query(RentInvoice).filter(RentInvoice.id == payment.invoice_id).with_for_update().first()
    _staff_invoice_access(db, invoice, staff)
    if payment.status != PaymentStatus.pending:
        raise HTTPException(status_code=409, detail="Payment is not pending")
    if invoice.status in {InvoiceStatus.paid, InvoiceStatus.waived, InvoiceStatus.void, InvoiceStatus.cancelled}:
        raise HTTPException(status_code=409, detail="Invoice cannot accept payment")
    if payment.amount > invoice.amount_due:
        raise HTTPException(status_code=409, detail="Payment exceeds the current amount due")
    payment.status = PaymentStatus.success
    payment.recorded_by = staff.id
    db.flush()
    _update_invoice_status(invoice)
    record_audit(db, staff, "payment.verified", "Payment", payment.id, new_value={"invoice_id": invoice.id, "amount": payment.amount})
    db.commit()
    db.refresh(payment)
    return payment


@router.post("/payments/{payment_id}/reject", response_model=PaymentOut)
def reject_payment(payment_id: int, payload: PaymentRejection, db: Session = Depends(get_db), staff: User = Depends(require_role(Role.admin, Role.staff))):
    payment = db.query(Payment).filter(Payment.id == payment_id).with_for_update().first()
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    invoice = db.query(RentInvoice).filter(RentInvoice.id == payment.invoice_id).with_for_update().first()
    _staff_invoice_access(db, invoice, staff)
    if payment.status != PaymentStatus.pending:
        raise HTTPException(status_code=409, detail="Payment is not pending")
    reason = payload.reason.strip()
    if not reason:
        raise HTTPException(status_code=422, detail="A reason is required")
    payment.status = PaymentStatus.failed
    payment.recorded_by = staff.id
    if invoice.lease and invoice.lease.tenant:
        notify(db, invoice.lease.tenant, NotificationType.payment_received, "Payment report needs attention", reason, "/member/rent")
    record_audit(db, staff, "payment.rejected", "Payment", payment.id, new_value={"invoice_id": invoice.id, "reason": reason})
    db.commit()
    db.refresh(payment)
    return payment


@router.get("/payments/{payment_id}/proof")
def read_payment_proof(payment_id: int, db: Session = Depends(get_db), staff: User = Depends(require_role(Role.admin, Role.staff))):
    payment = db.query(Payment).filter(Payment.id == payment_id).first()
    if payment is None:
        raise HTTPException(status_code=404, detail="Payment not found")
    _staff_invoice_access(db, payment.invoice, staff)
    if not payment.proof_path or not os.path.isfile(payment.proof_path):
        raise HTTPException(status_code=404, detail="Proof not found")
    return FileResponse(payment.proof_path, media_type=payment.proof_content_type, filename=payment.proof_filename)


@router.post("/payments/{payment_id}/proof", response_model=PaymentOut)
async def upload_payment_proof(
    payment_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    payment = db.query(Payment).filter(Payment.id == payment_id).with_for_update().first()
    if not payment:
        raise HTTPException(status_code=404, detail="Payment not found")
    invoice = db.query(RentInvoice).filter(RentInvoice.id == payment.invoice_id).first()
    lease = db.query(Lease).filter(Lease.id == invoice.lease_id).first() if invoice.lease_id else None
    if current_user.role not in {Role.admin, Role.staff} and (not lease or lease.tenant_id != current_user.id):
        raise HTTPException(status_code=403, detail="Not your payment")
    if current_user.role in {Role.admin, Role.staff}:
        _staff_invoice_access(db, invoice, current_user)
    if payment.status != PaymentStatus.pending:
        raise HTTPException(status_code=409, detail="Proof can only be added while payment is pending")
    if payment.proof_path:
        raise HTTPException(status_code=409, detail="Proof has already been uploaded")
    if file.content_type not in ALLOWED_PROOF_TYPES:
        raise HTTPException(status_code=400, detail="Proof must be a PDF, JPEG, or PNG")
    contents = await file.read(MAX_PROOF_SIZE + 1)
    if len(contents) > MAX_PROOF_SIZE:
        raise HTTPException(status_code=400, detail="Proof file is too large (maximum 8MB)")
    extension = {"image/jpeg": ".jpg", "image/png": ".png", "application/pdf": ".pdf"}[file.content_type]
    stored_path = PAYMENT_PROOF_DIR / f"{payment.id}_{uuid.uuid4().hex}{extension}"
    stored_path.write_bytes(contents)
    payment.proof_path = str(stored_path)
    payment.proof_filename = file.filename or "payment-proof"
    payment.proof_content_type = file.content_type
    db.commit()
    db.refresh(payment)
    return payment


@router.get("/invoices/{invoice_id}/receipt")
def get_receipt(invoice_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    invoice = db.query(RentInvoice).filter(RentInvoice.id == invoice_id).first()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    lease = db.query(Lease).filter(Lease.id == invoice.lease_id).first() if invoice.lease_id else None
    if current_user.role not in {Role.admin, Role.staff} and (not lease or lease.tenant_id != current_user.id):
        raise HTTPException(status_code=403, detail="Not your invoice")
    if current_user.role in {Role.admin, Role.staff}:
        _staff_invoice_access(db, invoice, current_user)

    return {
        "invoice_id": invoice.id,
        "lease_id": invoice.lease_id,
        "period": invoice.period,
        "amount": invoice.amount,
        "late_fee": invoice.late_fee,
        "amount_paid": invoice.amount_paid,
        "status": invoice.status.value,
        "payments": [
            {"amount": p.amount, "method": p.method.value, "reference": p.reference, "paid_at": p.paid_at.isoformat()}
            for p in invoice.payments if p.status == PaymentStatus.success
        ],
    }


@router.get("/default-risk/{lease_id}")
def get_default_risk(
    lease_id: int,
    db: Session = Depends(get_db),
    owner: User = Depends(require_role(Role.admin, Role.staff)),
):
    """Reuses the payment-default risk model from the earlier billing
    system — same shape of problem (predict who's likely to miss a
    payment), now scoped to a lease's rent-invoice history."""
    if not _organization_leases(db, owner).filter(Lease.id == lease_id).first():
        raise HTTPException(status_code=403, detail="Lease is not in your organization")
    invoices = _organization_invoices(db, owner).filter(RentInvoice.lease_id == lease_id).order_by(RentInvoice.due_date.desc()).limit(6).all()

    on_time = sum(1 for i in invoices if i.status == InvoiceStatus.paid)
    missed = sum(1 for i in invoices if i.status == InvoiceStatus.overdue)
    late = sum(1 for i in invoices if i.status == InvoiceStatus.due and i.due_date < date.today())

    features = {
        "months_as_member": 12,
        "bills_last_6": len(invoices),
        "on_time_payments_last_6": on_time,
        "late_payments_last_6": late,
        "missed_payments_last_6": missed,
        "avg_days_late": 0,
    }
    return {"lease_id": lease_id, "risk_score": risk_model.score(features), "features": features}

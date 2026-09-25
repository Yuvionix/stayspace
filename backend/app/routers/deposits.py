from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import require_role, get_current_user
from app.db.database import get_db
from app.models.lease import Lease
from app.models.deposit import DepositRecord, Settlement, RefundStatus
from app.models.user import User, Role
from app.schemas.deposit import DepositRecordOut, SettlementCompute, SettlementOut

router = APIRouter(prefix="/deposits", tags=["deposits"])


@router.get("", response_model=list[DepositRecordOut])
def list_deposits(
    db: Session = Depends(get_db),
    _staff: User = Depends(require_role(Role.admin, Role.staff)),
):
    return db.query(DepositRecord).order_by(DepositRecord.id.desc()).all()


@router.post("/leases/{lease_id}/record", response_model=DepositRecordOut)
def record_deposit(
    lease_id: int,
    db: Session = Depends(get_db),
    _owner: User = Depends(require_role(Role.admin, Role.staff)),
):
    lease = db.query(Lease).filter(Lease.id == lease_id).first()
    if not lease:
        raise HTTPException(status_code=404, detail="Lease not found")
    if db.query(DepositRecord).filter(DepositRecord.lease_id == lease_id).first():
        raise HTTPException(status_code=400, detail="Deposit already recorded for this lease")

    record = DepositRecord(lease_id=lease_id, amount=lease.deposit_amount)
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("/leases/{lease_id}", response_model=DepositRecordOut)
def get_deposit(lease_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    lease = db.query(Lease).filter(Lease.id == lease_id).first()
    if not lease:
        raise HTTPException(status_code=404, detail="Lease not found")
    if current_user.role not in {Role.admin, Role.staff} and lease.tenant_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your lease")

    record = db.query(DepositRecord).filter(DepositRecord.lease_id == lease_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="No deposit recorded for this lease yet")
    return record


@router.post("/leases/{lease_id}/settle", response_model=SettlementOut)
def compute_settlement(
    lease_id: int,
    payload: SettlementCompute,
    db: Session = Depends(get_db),
    _owner: User = Depends(require_role(Role.admin, Role.staff)),
):
    """Computes (but does not finalize) a settlement — lets the owner see
    the numbers before locking them in. Deductions require a reason,
    per the business rule in the architecture doc."""
    record = db.query(DepositRecord).filter(DepositRecord.lease_id == lease_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="No deposit recorded for this lease")
    if payload.damage_deductions > 0 and not payload.deduction_notes:
        raise HTTPException(status_code=400, detail="A reason is required for any damage deduction")

    existing = db.query(Settlement).filter(Settlement.deposit_record_id == record.id).first()
    if existing and existing.finalized:
        raise HTTPException(status_code=400, detail="This deposit has already been finalized and can't be recomputed")

    refund = max(0.0, record.amount - payload.outstanding_rent - payload.damage_deductions)

    if existing:
        existing.outstanding_rent = payload.outstanding_rent
        existing.damage_deductions = payload.damage_deductions
        existing.deduction_notes = payload.deduction_notes
        existing.refund_amount = refund
        settlement = existing
    else:
        settlement = Settlement(
            deposit_record_id=record.id,
            deposit_amount=record.amount,
            outstanding_rent=payload.outstanding_rent,
            damage_deductions=payload.damage_deductions,
            deduction_notes=payload.deduction_notes,
            refund_amount=refund,
        )
        db.add(settlement)

    db.commit()
    db.refresh(settlement)
    return settlement


@router.post("/settlements/{settlement_id}/finalize", response_model=SettlementOut)
def finalize_settlement(
    settlement_id: int,
    db: Session = Depends(get_db),
    _owner: User = Depends(require_role(Role.admin)),
):
    """Owner-only, and immutable afterward — matches the 'settlement should
    be immutable after finalization' business rule."""
    settlement = db.query(Settlement).filter(Settlement.id == settlement_id).first()
    if not settlement:
        raise HTTPException(status_code=404, detail="Settlement not found")
    if settlement.finalized:
        raise HTTPException(status_code=400, detail="Already finalized")

    settlement.finalized = True
    settlement.finalized_at = datetime.utcnow()

    record = db.query(DepositRecord).filter(DepositRecord.id == settlement.deposit_record_id).first()
    record.refund_status = RefundStatus.settled

    db.commit()
    db.refresh(settlement)
    return settlement

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db.database import get_db
from app.models.payment_details import PaymentDetails
from app.models.user import User, Role
from app.schemas.payment_details import PaymentDetailsUpsert, PaymentDetailsOut

router = APIRouter(prefix="/payment-details", tags=["payment-details"])


def _mask(account_number: str) -> str:
    if len(account_number) <= 4:
        return "*" * len(account_number)
    return "*" * (len(account_number) - 4) + account_number[-4:]


@router.get("/me", response_model=PaymentDetailsOut)
def get_my_payment_details(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    record = db.query(PaymentDetails).filter(PaymentDetails.user_id == current_user.id).first()
    if not record:
        raise HTTPException(status_code=404, detail="No payment details on file yet")
    return record


@router.put("/me", response_model=PaymentDetailsOut)
def upsert_my_payment_details(
    payload: PaymentDetailsUpsert,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    record = db.query(PaymentDetails).filter(PaymentDetails.user_id == current_user.id).first()
    if record:
        for field, value in payload.model_dump().items():
            setattr(record, field, value)
    else:
        record = PaymentDetails(user_id=current_user.id, **payload.model_dump())
        db.add(record)
    db.commit()
    db.refresh(record)
    return record


@router.get("/{user_id}", response_model=PaymentDetailsOut)
def get_payment_details_for_payout(
    user_id: int,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(Role.admin, Role.staff)),
):
    """Admin/staff view when processing a refund or payout — account number
    is masked here; only the owner sees their own full number via /me."""
    record = db.query(PaymentDetails).filter(PaymentDetails.user_id == user_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="No payment details on file for this user")
    out = PaymentDetailsOut.model_validate(record)
    out.account_number = _mask(record.account_number)
    return out

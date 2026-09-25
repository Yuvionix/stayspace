from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.audit import AuditLog
from app.models.notification import Notification
from app.models.user import User, Role

router = APIRouter(tags=["notifications"])


@router.get("/notifications")
def list_notifications(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Notification).filter(Notification.user_id == current_user.id).order_by(Notification.created_at.desc()).limit(100).all()


@router.patch("/notifications/{notification_id}/read")
def mark_notification_read(notification_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id,
    ).first()
    if not notification:
        raise HTTPException(status_code=404, detail="Notification not found")
    notification.is_read = True
    db.commit()
    return {"message": "Notification marked as read"}


@router.get("/audit-logs")
def list_audit_logs(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role not in {Role.admin, Role.owner, Role.super_admin}:
        raise HTTPException(status_code=403, detail="Only owners can view audit logs")
    query = db.query(AuditLog).order_by(AuditLog.created_at.desc()).limit(200)
    if current_user.role != Role.super_admin:
        query = query.filter(AuditLog.organization_id == current_user.organization_id)
    return query.all()
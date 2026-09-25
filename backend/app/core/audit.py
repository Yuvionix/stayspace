import json
from typing import Any

from sqlalchemy.orm import Session

from app.models.audit import AuditLog
from app.models.notification import Notification, NotificationType
from app.models.user import User


def record_audit(
    db: Session,
    user: User | None,
    action: str,
    entity_type: str,
    entity_id: int | str | None = None,
    old_value: Any = None,
    new_value: Any = None,
) -> None:
    db.add(AuditLog(
        organization_id=user.organization_id if user else None,
        user_id=user.id if user else None,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id) if entity_id is not None else None,
        old_value=json.dumps(old_value, default=str) if old_value is not None else None,
        new_value=json.dumps(new_value, default=str) if new_value is not None else None,
    ))


def notify(
    db: Session,
    user: User,
    notification_type: NotificationType,
    title: str,
    message: str,
    link: str | None = None,
) -> None:
    db.add(Notification(
        organization_id=user.organization_id,
        user_id=user.id,
        notification_type=notification_type,
        title=title,
        message=message,
        link=link,
    ))
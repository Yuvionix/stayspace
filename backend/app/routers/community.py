from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import require_role, get_current_user
from app.db.database import get_db
from app.models.community import Announcement, Event
from app.models.user import User, Role
from app.schemas.community import AnnouncementCreate, AnnouncementOut, EventCreate, EventOut

router = APIRouter(tags=["community"])


@router.post("/announcements", response_model=AnnouncementOut)
def create_announcement(
    payload: AnnouncementCreate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role(Role.admin, Role.staff)),
):
    ann = Announcement(author_id=admin.id, **payload.model_dump())
    db.add(ann)
    db.commit()
    db.refresh(ann)
    return ann


@router.get("/announcements", response_model=list[AnnouncementOut])
def list_announcements(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return db.query(Announcement).order_by(Announcement.created_at.desc()).all()


@router.post("/events", response_model=EventOut)
def create_event(
    payload: EventCreate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_role(Role.admin, Role.staff)),
):
    event = Event(**payload.model_dump())
    db.add(event)
    db.commit()
    db.refresh(event)
    return event


@router.get("/events", response_model=list[EventOut])
def list_events(db: Session = Depends(get_db), _user: User = Depends(get_current_user)):
    return db.query(Event).order_by(Event.date).all()

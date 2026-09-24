from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel


class AnnouncementCreate(BaseModel):
    title: str
    body: str


class AnnouncementOut(BaseModel):
    id: int
    author_id: int
    title: str
    body: str
    created_at: datetime

    class Config:
        from_attributes = True


class EventCreate(BaseModel):
    title: str
    description: Optional[str] = None
    date: date
    location: Optional[str] = None


class EventOut(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    date: date
    location: Optional[str] = None

    class Config:
        from_attributes = True

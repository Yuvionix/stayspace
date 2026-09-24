from datetime import datetime
from typing import Optional

from pydantic import BaseModel

from app.models.document import DocumentType, VerificationStatus


class DocumentOut(BaseModel):
    id: int
    user_id: int
    doc_type: DocumentType
    original_filename: str
    status: VerificationStatus
    rejection_reason: Optional[str] = None
    uploaded_at: datetime
    reviewed_at: Optional[datetime] = None

    class Config:
        from_attributes = True


class DocumentStatusUpdate(BaseModel):
    status: VerificationStatus
    rejection_reason: Optional[str] = None

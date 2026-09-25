import os
import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.deps import get_current_user, require_role
from app.db.database import get_db
from app.models.document import Document, DocumentType, VerificationStatus
from app.models.user import User, Role
from app.models.tenant_profile import TenantProfile
from app.core.audit import notify, record_audit
from app.models.notification import NotificationType
from app.schemas.document import DocumentOut, DocumentStatusUpdate

router = APIRouter(prefix="/documents", tags=["documents"])

UPLOAD_DIR = Path(__file__).resolve().parent.parent.parent / "uploads" / "documents"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "application/pdf"}
MAX_FILE_SIZE = 8 * 1024 * 1024  # 8 MB


@router.post("/upload", response_model=DocumentOut)
async def upload_document(
    doc_type: DocumentType = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role in {Role.member, Role.tenant, Role.student} and not db.query(TenantProfile).filter(TenantProfile.user_id == current_user.id).first():
        raise HTTPException(status_code=400, detail="Complete your renter profile before uploading documents")
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, or PDF files are accepted")

    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File too large (max 8MB)")

    ext = os.path.splitext(file.filename or "")[1]
    stored_name = f"{current_user.id}_{uuid.uuid4().hex}{ext}"
    stored_path = UPLOAD_DIR / stored_name
    stored_path.write_bytes(contents)

    document = Document(
        user_id=current_user.id,
        doc_type=doc_type,
        original_filename=file.filename or "upload",
        stored_path=str(stored_path),
        content_type=file.content_type,
    )
    db.add(document)
    db.flush()
    notify(db, current_user, NotificationType.document_uploaded, "Document uploaded", "Your document is waiting for verification.", "/member/documents")
    record_audit(db, current_user, "document.uploaded", "Document", document.id, new_value={"doc_type": doc_type.value, "filename": document.original_filename})
    db.commit()
    db.refresh(document)
    return document


@router.get("/me", response_model=list[DocumentOut])
def list_my_documents(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    return db.query(Document).filter(Document.user_id == current_user.id).all()


@router.get("", response_model=list[DocumentOut])
def list_all_documents(
    status: VerificationStatus | None = None,
    db: Session = Depends(get_db),
    _staff: User = Depends(require_role(Role.admin, Role.staff)),
):
    query = db.query(Document)
    if status:
        query = query.filter(Document.status == status)
    return query.order_by(Document.uploaded_at.desc()).all()


@router.get("/{document_id}/file")
def get_document_file(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if current_user.role not in {Role.admin, Role.staff} and document.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your document")
    if not os.path.exists(document.stored_path):
        raise HTTPException(status_code=404, detail="File missing on server")
    return FileResponse(document.stored_path, media_type=document.content_type, filename=document.original_filename)


@router.patch("/{document_id}/status", response_model=DocumentOut)
def update_document_status(
    document_id: int,
    payload: DocumentStatusUpdate,
    db: Session = Depends(get_db),
    reviewer: User = Depends(require_role(Role.admin, Role.staff)),
):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if payload.status == VerificationStatus.rejected and not payload.rejection_reason:
        raise HTTPException(status_code=400, detail="A rejection reason is required")

    from datetime import datetime
    document.status = payload.status
    document.rejection_reason = payload.rejection_reason
    document.reviewed_by = reviewer.id
    document.reviewed_at = datetime.utcnow()
    db.commit()
    db.refresh(document)
    return document

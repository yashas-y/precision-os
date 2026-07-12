"""Document upload, listing, and processing status."""
from __future__ import annotations

import re
import uuid

from fastapi import APIRouter, BackgroundTasks, HTTPException, UploadFile
from sqlalchemy import select

from app.api.deps import DB, OwnedPatient
from app.core.audit import audit
from app.core.config import get_settings
from app.core.ratelimit import rate_limit
from app.db.models import Document
from app.schemas import DocumentOut
from app.services.document_processor import process_document

router = APIRouter(prefix="/patients/{patient_id}/documents", tags=["documents"])

_ALLOWED_EXTENSIONS = {".pdf", ".txt", ".csv", ".vcf", ".json", ".xml", ".md"}
_MAX_BYTES = 25 * 1024 * 1024
_MAX_DOCS_PER_PATIENT = 200


@router.get("", response_model=list[DocumentOut])
async def list_documents(patient: OwnedPatient, db: DB) -> list[DocumentOut]:
    docs = (await db.execute(
        select(Document).where(Document.patient_id == patient.id).order_by(Document.uploaded_at.desc())
    )).scalars().all()
    return [DocumentOut.model_validate(d) for d in docs]


@router.post("", response_model=DocumentOut, status_code=201,
             dependencies=[rate_limit("upload", 60, 3600)])
async def upload_document(
    patient: OwnedPatient, file: UploadFile, background: BackgroundTasks, db: DB
) -> DocumentOut:
    filename = file.filename or "upload"
    suffix = "." + filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    if suffix not in _ALLOWED_EXTENSIONS:
        raise HTTPException(415, f"Unsupported file type '{suffix}'. Allowed: {sorted(_ALLOWED_EXTENSIONS)}")

    content = await file.read()
    if len(content) > _MAX_BYTES:
        raise HTTPException(413, "File exceeds the 25 MB limit")

    doc_count = len((await db.execute(
        select(Document.id).where(Document.patient_id == patient.id)
    )).all())
    if doc_count >= _MAX_DOCS_PER_PATIENT:
        raise HTTPException(429, f"Storage quota reached ({_MAX_DOCS_PER_PATIENT} documents per patient)")

    safe_name = re.sub(r"[^\w.\-]", "_", filename)
    storage_dir = get_settings().storage_path / patient.id
    storage_dir.mkdir(parents=True, exist_ok=True)
    path = storage_dir / f"{uuid.uuid4().hex[:8]}_{safe_name}"
    path.write_bytes(content)

    doc = Document(patient_id=patient.id, filename=filename, storage_path=str(path))
    db.add(doc)
    await db.flush()
    audit(db, patient.user_id, "upload", "document", doc.id, filename=filename, bytes=len(content))
    await db.commit()

    background.add_task(process_document, doc.id)
    return DocumentOut.model_validate(doc)


@router.get("/{document_id}", response_model=DocumentOut)
async def get_document(document_id: str, patient: OwnedPatient, db: DB) -> DocumentOut:
    doc = (await db.execute(select(Document).where(
        Document.id == document_id, Document.patient_id == patient.id
    ))).scalar_one_or_none()
    if doc is None:
        raise HTTPException(404, "Document not found")
    return DocumentOut.model_validate(doc)

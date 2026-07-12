"""Document ingestion pipeline.

upload → store file → extract text (pypdf / plain text) → classify type →
structured extraction (labs, medications) → timeline event → RAG indexing →
AI summary → auto-insight for newly abnormal labs.

Runs as a FastAPI background task per document; each stage is fail-soft so a
bad file degrades to "stored + indexed" instead of erroring the upload.
"""
from __future__ import annotations

import logging
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import select

from app.db.models import Document, Insight, LabResult, Medication, TimelineEvent
from app.db.session import SessionLocal
from app.rag.embeddings import chunk_text
from app.rag.store import get_store
from app.services.parsers import (detect_doc_type, extract_collection_date,
                                  parse_labs, parse_medications)
from app.services.reference_ranges import ANALYTES

logger = logging.getLogger(__name__)


def extract_text(path: Path) -> str:
    if path.suffix.lower() == ".pdf":
        try:
            from pypdf import PdfReader

            reader = PdfReader(str(path))
            return "\n".join(page.extract_text() or "" for page in reader.pages)
        except Exception:
            logger.exception("PDF extraction failed for %s", path)
            return ""
    try:
        return path.read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


async def _summarize(text: str, doc_type: str) -> str:
    """Cheap extractive summary; LLM refinement when a key is configured."""
    stripped = " ".join(text.split())
    if not stripped:
        return "No machine-readable text found (may need OCR)."
    head = stripped[:400]
    from app.services.llm import get_llm

    llm = get_llm()
    if llm.name == "mock":
        return head + ("…" if len(stripped) > 400 else "")
    try:
        return await llm.complete(
            "Summarize this clinical document in 2 sentences for a patient. Neutral, factual, no diagnosis.",
            stripped[:6000], max_tokens=200)
    except Exception:
        return head


async def process_document(document_id: str) -> None:
    """Background task entry point."""
    async with SessionLocal() as db:
        doc = (await db.execute(select(Document).where(Document.id == document_id))).scalar_one_or_none()
        if doc is None:
            return
        doc.status = "processing"
        await db.commit()

        try:
            text = extract_text(Path(doc.storage_path))
            doc.extracted_text = text[:200_000]
            doc.doc_type = detect_doc_type(doc.filename, text)
            collected_at = extract_collection_date(text) or doc.uploaded_at

            # Structured labs — regex first, LLM fallback for layouts the rules miss
            parsed = parse_labs(text) if doc.doc_type in ("lab_report", "clinical_document") else []
            if not parsed and doc.doc_type == "lab_report":
                from app.services.llm_extraction import llm_extract_labs

                parsed = await llm_extract_labs(text)
            newly_abnormal = []
            for p in parsed:
                spec = ANALYTES[p.analyte]
                db.add(LabResult(
                    patient_id=doc.patient_id, document_id=doc.id, panel=spec.panel,
                    analyte=p.analyte, display_name=spec.display, value=p.value, unit=p.unit,
                    ref_low=p.ref_low, ref_high=p.ref_high, flag=p.flag, collected_at=collected_at,
                ))
                if p.flag != "normal":
                    newly_abnormal.append((spec.display, p.value, p.unit, p.flag))

            # Structured medications
            if doc.doc_type == "medication_list":
                existing = {
                    m.name.lower() for m in (await db.execute(
                        select(Medication).where(Medication.patient_id == doc.patient_id)
                    )).scalars()
                }
                for med in parse_medications(text):
                    if med["name"].lower() not in existing:
                        db.add(Medication(patient_id=doc.patient_id, started_at=collected_at, **med))

            # Timeline event for the upload itself
            event_type = {"lab_report": "lab_draw", "imaging_report": "imaging"}.get(doc.doc_type, "document")
            db.add(TimelineEvent(
                patient_id=doc.patient_id, event_type=event_type,
                title=f"{doc.doc_type.replace('_', ' ').title()}: {doc.filename}",
                description=f"{len(parsed)} lab value(s) extracted." if parsed else "Document stored and indexed.",
                occurred_at=collected_at, source_document_id=doc.id,
            ))

            # Auto-insight when the upload contains abnormal values
            if newly_abnormal:
                bullets = "\n".join(f"- {name}: {value:g} {unit} ({flag})"
                                    for name, value, unit, flag in newly_abnormal)
                db.add(Insight(
                    patient_id=doc.patient_id, agent="lab_analysis", category="new_abnormal",
                    title=f"{len(newly_abnormal)} out-of-range value(s) in {doc.filename}",
                    body=f"The following values were outside their reference ranges:\n{bullets}\n\n"
                         "Reference ranges vary by lab and individual — worth reviewing with your clinician.",
                    level="attention",
                ))

            # RAG indexing
            chunks = chunk_text(text)
            if chunks:
                await get_store(f"patient_{doc.patient_id}").add(
                    chunks, [{"filename": doc.filename, "document_id": doc.id} for _ in chunks])

            doc.summary = await _summarize(text, doc.doc_type)
            doc.meta = {"chars": len(text), "labs_extracted": len(parsed), "chunks_indexed": len(chunks)}
            doc.status = "processed"
            doc.processed_at = datetime.now(timezone.utc)
        except Exception:
            logger.exception("Processing failed for document %s", document_id)
            doc.status = "failed"
        await db.commit()

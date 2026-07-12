"""Complete data removal — the right-to-deletion path.

Deleting a patient (or an account) must remove every trace: DB rows across
all patient-scoped tables, uploaded files on disk, and the patient's vector
corpus. SQLite doesn't enforce FK cascades by default, so deletion is
explicit rather than relying on the database.
"""
from __future__ import annotations

import logging
import shutil

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.models import (ChatMessage, ChatSession, Document, FollowUp,
                           Insight, LabResult, Medication, Patient,
                           TimelineEvent, TrialMatch, User)
from app.rag.store import drop_corpus

logger = logging.getLogger(__name__)

_PATIENT_SCOPED = (LabResult, Medication, TimelineEvent, Insight, FollowUp, TrialMatch, Document)


async def purge_patient(db: AsyncSession, patient: Patient) -> None:
    """Delete a patient and all associated data. Caller commits."""
    # Chat messages hang off sessions, not the patient directly.
    session_ids = select(ChatSession.id).where(ChatSession.patient_id == patient.id)
    await db.execute(delete(ChatMessage).where(ChatMessage.session_id.in_(session_ids)))
    await db.execute(delete(ChatSession).where(ChatSession.patient_id == patient.id))

    for model in _PATIENT_SCOPED:
        await db.execute(delete(model).where(model.patient_id == patient.id))

    # Uploaded files and the RAG corpus.
    patient_dir = get_settings().storage_path / patient.id
    shutil.rmtree(patient_dir, ignore_errors=True)
    try:
        drop_corpus(f"patient_{patient.id}")
    except Exception:
        logger.exception("Failed to drop vector corpus for patient %s", patient.id)

    await db.execute(delete(Patient).where(Patient.id == patient.id))


async def purge_user(db: AsyncSession, user: User) -> None:
    """Delete an account, all of its patients, and its audit trail. Caller commits."""
    from app.db.models import AuditLog

    patients = (await db.execute(select(Patient).where(Patient.user_id == user.id))).scalars().all()
    for patient in patients:
        await purge_patient(db, patient)
    await db.execute(delete(AuditLog).where(AuditLog.user_id == user.id))
    await db.execute(delete(User).where(User.id == user.id))

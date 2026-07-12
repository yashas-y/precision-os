"""Account-level data rights: export everything, delete everything."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import DB, CurrentUser
from app.core.audit import audit
from app.core.ratelimit import rate_limit
from app.db.models import (ChatMessage, ChatSession, Document, FollowUp,
                           Insight, LabResult, Medication, Patient,
                           TimelineEvent, TrialMatch)
from app.services.purge import purge_user

router = APIRouter(prefix="/account", tags=["account"])

_EXPORT_TABLES = {
    "lab_results": LabResult,
    "medications": Medication,
    "timeline_events": TimelineEvent,
    "insights": Insight,
    "followups": FollowUp,
    "trial_matches": TrialMatch,
}


def _row(obj) -> dict:
    return {c.name: getattr(obj, c.name) for c in obj.__table__.columns
            if c.name not in ("hashed_password", "storage_path", "extracted_text")}


@router.get("/export", dependencies=[rate_limit("export", 5, 3600)])
async def export_account(user: CurrentUser, db: DB) -> dict:
    """Full JSON export of the account's data (GDPR-style portability)."""
    patients = (await db.execute(select(Patient).where(Patient.user_id == user.id))).scalars().all()
    export: dict = {
        "account": {"email": user.email, "full_name": user.full_name,
                    "exported_at": datetime.now(timezone.utc).isoformat()},
        "patients": [],
    }
    for patient in patients:
        entry: dict = {"profile": _row(patient)}
        for key, model in _EXPORT_TABLES.items():
            rows = (await db.execute(select(model).where(model.patient_id == patient.id))).scalars().all()
            entry[key] = [_row(r) for r in rows]
        docs = (await db.execute(select(Document).where(Document.patient_id == patient.id))).scalars().all()
        entry["documents"] = [_row(d) for d in docs]
        sessions = (await db.execute(select(ChatSession).where(ChatSession.patient_id == patient.id))).scalars().all()
        entry["chat"] = []
        for session in sessions:
            messages = (await db.execute(
                select(ChatMessage).where(ChatMessage.session_id == session.id).order_by(ChatMessage.created_at)
            )).scalars().all()
            entry["chat"].append({"session": _row(session), "messages": [_row(m) for m in messages]})
        export["patients"].append(entry)

    audit(db, user.id, "export")
    await db.commit()
    return export


@router.delete("", status_code=204, dependencies=[rate_limit("account_delete", 3, 3600)])
async def delete_account(user: CurrentUser, db: DB) -> None:
    """Irreversibly delete the account, all patients, files, vectors, and audit rows."""
    await purge_user(db, user)
    await db.commit()
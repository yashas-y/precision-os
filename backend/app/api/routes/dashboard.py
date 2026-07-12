"""Aggregated per-patient dashboard payload (one request, whole overview)."""
from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import DB, OwnedPatient
from app.db.models import (Document, FollowUp, Insight, LabResult, Medication,
                           TimelineEvent, TrialMatch)
from app.schemas import (DashboardSummary, FollowUpOut, InsightOut, PatientOut,
                         TimelineEventOut, TrialMatchOut)
from app.services.trends import compute_trends

router = APIRouter(prefix="/patients/{patient_id}", tags=["dashboard"])


@router.get("/dashboard", response_model=DashboardSummary)
async def dashboard(patient: OwnedPatient, db: DB) -> DashboardSummary:
    labs = list((await db.execute(
        select(LabResult).where(LabResult.patient_id == patient.id).order_by(LabResult.collected_at)
    )).scalars().all())
    trends = compute_trends(labs)

    meds = (await db.execute(select(Medication).where(
        Medication.patient_id == patient.id, Medication.active == True  # noqa: E712
    ))).scalars().all()
    doc_count = len((await db.execute(
        select(Document.id).where(Document.patient_id == patient.id)
    )).all())
    followups = (await db.execute(
        select(FollowUp).where(FollowUp.patient_id == patient.id, FollowUp.status == "pending")
        .order_by(FollowUp.due_date).limit(5)
    )).scalars().all()
    insights = (await db.execute(
        select(Insight).where(Insight.patient_id == patient.id)
        .order_by(Insight.created_at.desc()).limit(5)
    )).scalars().all()
    events = (await db.execute(
        select(TimelineEvent).where(TimelineEvent.patient_id == patient.id)
        .order_by(TimelineEvent.occurred_at.desc()).limit(6)
    )).scalars().all()
    trials = (await db.execute(
        select(TrialMatch).where(TrialMatch.patient_id == patient.id)
        .order_by(TrialMatch.score.desc()).limit(3)
    )).scalars().all()

    return DashboardSummary(
        patient=PatientOut.model_validate(patient),
        abnormal_lab_count=sum(1 for t in trends if t.latest_flag != "normal"),
        active_medication_count=len(meds),
        document_count=doc_count,
        pending_followups=[FollowUpOut.model_validate(f) for f in followups],
        recent_insights=[InsightOut.model_validate(i) for i in insights],
        recent_events=[TimelineEventOut.model_validate(e) for e in events],
        trial_matches=[TrialMatchOut.model_validate(t) for t in trials],
        key_trends=trends[:6],
    )

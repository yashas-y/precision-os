"""AI insights, timeline, follow-ups, trials, and care-plan generation."""
from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import select

from app.agents.base import AgentContext, build_snapshot
from app.agents.care_planning import CarePlanningAgent
from app.agents.trials_agent import ClinicalTrialAgent
from app.api.deps import DB, OwnedPatient
from app.db.models import FollowUp, Insight, TimelineEvent, TrialMatch
from app.rag.retriever import Retriever
from app.schemas import FollowUpOut, InsightOut, TimelineEventOut, TrialMatchOut

router = APIRouter(prefix="/patients/{patient_id}", tags=["insights"])


@router.get("/insights", response_model=list[InsightOut])
async def list_insights(patient: OwnedPatient, db: DB, agent: str | None = None) -> list[InsightOut]:
    query = select(Insight).where(Insight.patient_id == patient.id).order_by(Insight.created_at.desc())
    if agent:
        query = query.where(Insight.agent == agent)
    return [InsightOut.model_validate(i) for i in (await db.execute(query)).scalars().all()]


@router.get("/timeline", response_model=list[TimelineEventOut])
async def timeline(patient: OwnedPatient, db: DB) -> list[TimelineEventOut]:
    events = (await db.execute(
        select(TimelineEvent).where(TimelineEvent.patient_id == patient.id)
        .order_by(TimelineEvent.occurred_at.desc())
    )).scalars().all()
    return [TimelineEventOut.model_validate(e) for e in events]


@router.get("/followups", response_model=list[FollowUpOut])
async def followups(patient: OwnedPatient, db: DB) -> list[FollowUpOut]:
    items = (await db.execute(
        select(FollowUp).where(FollowUp.patient_id == patient.id, FollowUp.status == "pending")
        .order_by(FollowUp.due_date)
    )).scalars().all()
    return [FollowUpOut.model_validate(f) for f in items]


@router.post("/followups/{followup_id}/complete", status_code=204)
async def complete_followup(followup_id: str, patient: OwnedPatient, db: DB) -> None:
    item = (await db.execute(select(FollowUp).where(
        FollowUp.id == followup_id, FollowUp.patient_id == patient.id
    ))).scalar_one_or_none()
    if item:
        item.status = "done"
        await db.commit()


@router.get("/trials", response_model=list[TrialMatchOut])
async def list_trials(patient: OwnedPatient, db: DB) -> list[TrialMatchOut]:
    matches = (await db.execute(
        select(TrialMatch).where(TrialMatch.patient_id == patient.id).order_by(TrialMatch.score.desc())
    )).scalars().all()
    return [TrialMatchOut.model_validate(m) for m in matches]


@router.post("/trials/refresh", response_model=list[TrialMatchOut])
async def refresh_trials(patient: OwnedPatient, db: DB) -> list[TrialMatchOut]:
    """Re-run the Clinical Trial Agent and persist fresh matches."""
    snapshot = await build_snapshot(db, patient)
    ctx = AgentContext(query="find matching clinical trials", snapshot=snapshot,
                       retriever=Retriever(patient.id))
    result = await ClinicalTrialAgent().run(ctx)
    fresh = result.data.get("matches", [])
    if fresh:
        for old in (await db.execute(select(TrialMatch).where(
                TrialMatch.patient_id == patient.id))).scalars():
            await db.delete(old)
        for i, m in enumerate(fresh):
            db.add(TrialMatch(patient_id=patient.id, nct_id=m["nct_id"], title=m["title"],
                              phase=m["phase"], status=m["status"], condition=m["condition"],
                              match_reason=m["match_reason"], url=m["url"],
                              score=round(1.0 - i * 0.07, 2)))
        await db.commit()
    return await list_trials(patient, db)  # type: ignore[arg-type]


@router.post("/care-plan", response_model=InsightOut)
async def generate_care_plan(patient: OwnedPatient, db: DB) -> InsightOut:
    """Run the Care Planning Agent on demand and store the result as an insight."""
    snapshot = await build_snapshot(db, patient)
    ctx = AgentContext(query="prepare for my next doctor visit", snapshot=snapshot,
                       retriever=Retriever(patient.id))
    result = await CarePlanningAgent().run(ctx)
    insight = Insight(
        patient_id=patient.id, agent=result.agent, category="care_plan",
        title="Visit preparation & screening guidance", body=result.content,
        level="info", citations=[c.model_dump() for c in result.citations], data=result.data,
    )
    db.add(insight)
    await db.commit()
    return InsightOut.model_validate(insight)

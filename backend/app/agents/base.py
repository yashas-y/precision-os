"""Agent framework primitives.

Every specialized agent follows the same contract:

    result = await agent.run(ctx)

where `ctx` carries the patient snapshot (all structured data already in the
DB), the user query, and a Retriever for evidence. Agents are **deterministic
fact producers** — they compute findings from data and attach citations; the
orchestrator's synthesis step is the only place an LLM writes prose. This is
the core anti-hallucination design: language may vary, facts may not.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import Document, LabResult, Medication, Patient, TimelineEvent
from app.rag.retriever import Retriever
from app.schemas import Citation


@dataclass
class PatientSnapshot:
    patient: Patient
    labs: list[LabResult]
    medications: list[Medication]
    events: list[TimelineEvent]
    documents: list[Document]

    @property
    def age(self) -> int | None:
        dob = self.patient.date_of_birth
        if not dob:
            return None
        today = datetime.now(timezone.utc)
        dob = dob if dob.tzinfo else dob.replace(tzinfo=timezone.utc)
        return int((today - dob).days // 365.25)

    @property
    def active_medications(self) -> list[Medication]:
        return [m for m in self.medications if m.active]


@dataclass
class AgentContext:
    query: str
    snapshot: PatientSnapshot
    retriever: Retriever


@dataclass
class AgentResult:
    agent: str            # machine name, e.g. "lab_analysis"
    title: str            # human label for the agent trace UI
    content: str          # markdown facts (deterministic)
    citations: list[Citation] = field(default_factory=list)
    data: dict = field(default_factory=dict)


class BaseAgent:
    name: str = "base"
    title: str = "Agent"

    async def run(self, ctx: AgentContext) -> AgentResult:
        raise NotImplementedError


async def build_snapshot(db: AsyncSession, patient: Patient) -> PatientSnapshot:
    """Load everything the agents need about a patient in four queries."""
    labs = (await db.execute(
        select(LabResult).where(LabResult.patient_id == patient.id).order_by(LabResult.collected_at)
    )).scalars().all()
    meds = (await db.execute(
        select(Medication).where(Medication.patient_id == patient.id)
    )).scalars().all()
    events = (await db.execute(
        select(TimelineEvent).where(TimelineEvent.patient_id == patient.id).order_by(TimelineEvent.occurred_at)
    )).scalars().all()
    docs = (await db.execute(
        select(Document).where(Document.patient_id == patient.id).order_by(Document.uploaded_at)
    )).scalars().all()
    return PatientSnapshot(patient=patient, labs=list(labs), medications=list(meds),
                           events=list(events), documents=list(docs))

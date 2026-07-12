"""SQLAlchemy ORM models — the PrecisionOS clinical data model.

Design notes
------------
- UUID string primary keys (portable across SQLite/Postgres).
- JSON columns hold flexible AI artifacts (citations, agent traces, extracted
  metadata) so agent output schemas can evolve without migrations.
- Every patient-scoped table carries patient_id; ownership is enforced at the
  API layer (a user can only touch patients they created).
"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, Float, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base


def _uuid() -> str:
    return uuid.uuid4().hex


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String(255))
    full_name: Mapped[str] = mapped_column(String(255), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    patients: Mapped[list["Patient"]] = relationship(back_populates="owner", cascade="all, delete-orphan")


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.id"), index=True)
    name: Mapped[str] = mapped_column(String(255))
    date_of_birth: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    sex: Mapped[str] = mapped_column(String(20), default="unspecified")
    conditions: Mapped[list] = mapped_column(JSON, default=list)   # patient-reported, e.g. ["hypertension"]
    allergies: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    owner: Mapped[User] = relationship(back_populates="patients")
    documents: Mapped[list["Document"]] = relationship(back_populates="patient", cascade="all, delete-orphan")


class Document(Base):
    """An uploaded clinical file (lab PDF, imaging report, med list, ...)."""

    __tablename__ = "documents"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id"), index=True)
    filename: Mapped[str] = mapped_column(String(512))
    doc_type: Mapped[str] = mapped_column(String(50), default="other")
    # lab_report | imaging_report | doctor_note | medication_list | genetic_report | wearable_export | clinical_document | other
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | processing | processed | failed
    storage_path: Mapped[str] = mapped_column(String(1024))
    extracted_text: Mapped[str] = mapped_column(Text, default="")
    summary: Mapped[str] = mapped_column(Text, default="")
    meta: Mapped[dict] = mapped_column(JSON, default=dict)  # extraction stats, page count, parser used, ...
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)
    processed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    patient: Mapped[Patient] = relationship(back_populates="documents")


class LabResult(Base):
    """One analyte measurement from one blood draw."""

    __tablename__ = "lab_results"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id"), index=True)
    document_id: Mapped[str | None] = mapped_column(ForeignKey("documents.id"), nullable=True)
    panel: Mapped[str] = mapped_column(String(50), default="")  # CBC | CMP | Lipid | Thyroid | Iron | Other
    analyte: Mapped[str] = mapped_column(String(100), index=True)  # canonical name, e.g. "ferritin"
    display_name: Mapped[str] = mapped_column(String(150), default="")
    value: Mapped[float] = mapped_column(Float)
    unit: Mapped[str] = mapped_column(String(30), default="")
    ref_low: Mapped[float | None] = mapped_column(Float, nullable=True)
    ref_high: Mapped[float | None] = mapped_column(Float, nullable=True)
    flag: Mapped[str] = mapped_column(String(10), default="normal")  # low | normal | high
    collected_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)


class Medication(Base):
    __tablename__ = "medications"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id"), index=True)
    name: Mapped[str] = mapped_column(String(200))
    dosage: Mapped[str] = mapped_column(String(100), default="")
    frequency: Mapped[str] = mapped_column(String(100), default="")
    route: Mapped[str] = mapped_column(String(50), default="oral")
    purpose: Mapped[str] = mapped_column(String(255), default="")
    prescriber: Mapped[str] = mapped_column(String(200), default="")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    stopped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)
    notes: Mapped[str] = mapped_column(Text, default="")


class TimelineEvent(Base):
    """A dated node on the patient's chronological health history."""

    __tablename__ = "timeline_events"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id"), index=True)
    event_type: Mapped[str] = mapped_column(String(50))
    # lab_draw | imaging | visit | medication_started | medication_stopped | procedure | vaccination | symptom | document | other
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str] = mapped_column(Text, default="")
    severity: Mapped[str] = mapped_column(String(20), default="info")  # info | attention | important
    occurred_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), index=True)
    source_document_id: Mapped[str | None] = mapped_column(ForeignKey("documents.id"), nullable=True)


class Insight(Base):
    """An AI-generated finding surfaced proactively (with citations)."""

    __tablename__ = "insights"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id"), index=True)
    agent: Mapped[str] = mapped_column(String(50))  # lab_analysis | medication | risk | care_planning | ...
    category: Mapped[str] = mapped_column(String(50), default="general")  # trend | interaction | risk | screening | ...
    title: Mapped[str] = mapped_column(String(255))
    body: Mapped[str] = mapped_column(Text)
    level: Mapped[str] = mapped_column(String(20), default="info")  # info | attention | important
    citations: Mapped[list] = mapped_column(JSON, default=list)  # [{title, source, url}]
    data: Mapped[dict] = mapped_column(JSON, default=dict)  # structured payload backing the insight
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class FollowUp(Base):
    """A pending action item (recheck a lab, discuss a finding, screening due)."""

    __tablename__ = "followups"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id"), index=True)
    title: Mapped[str] = mapped_column(String(255))
    detail: Mapped[str] = mapped_column(Text, default="")
    due_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending | done | dismissed
    source: Mapped[str] = mapped_column(String(50), default="ai")  # ai | user
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class TrialMatch(Base):
    """A clinical trial the Trial Agent matched to this patient."""

    __tablename__ = "trial_matches"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id"), index=True)
    nct_id: Mapped[str] = mapped_column(String(20))
    title: Mapped[str] = mapped_column(String(512))
    phase: Mapped[str] = mapped_column(String(50), default="")
    status: Mapped[str] = mapped_column(String(50), default="")
    condition: Mapped[str] = mapped_column(String(255), default="")
    match_reason: Mapped[str] = mapped_column(Text, default="")
    score: Mapped[float] = mapped_column(Float, default=0.0)  # 0..1 relevance
    url: Mapped[str] = mapped_column(String(512), default="")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)


class AuditLog(Base):
    """Access/audit trail: one row per security-relevant action."""

    __tablename__ = "audit_logs"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    user_id: Mapped[str] = mapped_column(String(32), index=True)
    action: Mapped[str] = mapped_column(String(50))  # login | register | upload | chat_message | patient_create | patient_delete | export | account_delete
    target_type: Mapped[str] = mapped_column(String(50), default="")
    target_id: Mapped[str] = mapped_column(String(32), default="")
    meta: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now, index=True)


class ChatSession(Base):
    __tablename__ = "chat_sessions"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    patient_id: Mapped[str] = mapped_column(ForeignKey("patients.id"), index=True)
    title: Mapped[str] = mapped_column(String(255), default="New conversation")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    messages: Mapped[list["ChatMessage"]] = relationship(
        back_populates="session", cascade="all, delete-orphan", order_by="ChatMessage.created_at"
    )


class ChatMessage(Base):
    __tablename__ = "chat_messages"

    id: Mapped[str] = mapped_column(String(32), primary_key=True, default=_uuid)
    session_id: Mapped[str] = mapped_column(ForeignKey("chat_sessions.id"), index=True)
    role: Mapped[str] = mapped_column(String(20))  # user | assistant
    content: Mapped[str] = mapped_column(Text)
    citations: Mapped[list] = mapped_column(JSON, default=list)
    agent_trace: Mapped[list] = mapped_column(JSON, default=list)  # which agents ran, and what each contributed
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=_now)

    session: Mapped[ChatSession] = relationship(back_populates="messages")

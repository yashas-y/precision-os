"""Pydantic request/response schemas for the public API."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class ORMModel(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ── Auth ─────────────────────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)
    full_name: str = ""


class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(ORMModel):
    id: str
    email: str
    full_name: str


# ── Patients ─────────────────────────────────────────────────────────────
class PatientCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    date_of_birth: datetime | None = None
    sex: str = "unspecified"
    conditions: list[str] = []
    allergies: list[str] = []


class PatientOut(ORMModel):
    id: str
    name: str
    date_of_birth: datetime | None
    sex: str
    conditions: list[str]
    allergies: list[str]
    created_at: datetime


# ── Documents ────────────────────────────────────────────────────────────
class DocumentOut(ORMModel):
    id: str
    filename: str
    doc_type: str
    status: str
    summary: str
    meta: dict
    uploaded_at: datetime
    processed_at: datetime | None


# ── Labs ─────────────────────────────────────────────────────────────────
class LabResultOut(ORMModel):
    id: str
    panel: str
    analyte: str
    display_name: str
    value: float
    unit: str
    ref_low: float | None
    ref_high: float | None
    flag: str
    collected_at: datetime


class LabTrendPoint(BaseModel):
    collected_at: datetime
    value: float
    flag: str


class LabTrend(BaseModel):
    analyte: str
    display_name: str
    unit: str
    ref_low: float | None
    ref_high: float | None
    latest_value: float
    latest_flag: str
    direction: str  # rising | falling | stable
    points: list[LabTrendPoint]


# ── Medications ──────────────────────────────────────────────────────────
class MedicationCreate(BaseModel):
    name: str
    dosage: str = ""
    frequency: str = ""
    route: str = "oral"
    purpose: str = ""
    prescriber: str = ""
    started_at: datetime | None = None
    notes: str = ""


class MedicationOut(ORMModel):
    id: str
    name: str
    dosage: str
    frequency: str
    route: str
    purpose: str
    prescriber: str
    started_at: datetime | None
    stopped_at: datetime | None
    active: bool
    notes: str


class Citation(BaseModel):
    title: str
    source: str  # PubMed | FDA | NIH | USPSTF | ClinicalTrials.gov | ...
    url: str
    snippet: str = ""


class InteractionOut(BaseModel):
    drug_a: str
    drug_b: str
    severity: str  # major | moderate | minor
    description: str
    citations: list[Citation] = []


# ── Timeline / Insights / Follow-ups / Trials ────────────────────────────
class TimelineEventOut(ORMModel):
    id: str
    event_type: str
    title: str
    description: str
    severity: str
    occurred_at: datetime


class InsightOut(ORMModel):
    id: str
    agent: str
    category: str
    title: str
    body: str
    level: str
    citations: list
    data: dict
    created_at: datetime


class FollowUpOut(ORMModel):
    id: str
    title: str
    detail: str
    due_date: datetime | None
    status: str
    source: str


class TrialMatchOut(ORMModel):
    id: str
    nct_id: str
    title: str
    phase: str
    status: str
    condition: str
    match_reason: str
    score: float
    url: str


# ── Chat ─────────────────────────────────────────────────────────────────
class ChatSessionOut(ORMModel):
    id: str
    title: str
    created_at: datetime


class ChatMessageOut(ORMModel):
    id: str
    role: str
    content: str
    citations: list
    agent_trace: list
    created_at: datetime


class SendMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=4000)


# ── Dashboard ────────────────────────────────────────────────────────────
class DashboardSummary(BaseModel):
    patient: PatientOut
    abnormal_lab_count: int
    active_medication_count: int
    document_count: int
    pending_followups: list[FollowUpOut]
    recent_insights: list[InsightOut]
    recent_events: list[TimelineEventOut]
    trial_matches: list[TrialMatchOut]
    key_trends: list[LabTrend]

"""Medication list management and interaction checking."""
from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.api.deps import DB, OwnedPatient
from app.db.models import Medication, TimelineEvent
from app.schemas import InteractionOut, MedicationCreate, MedicationOut
from app.services.interactions import check_interactions

router = APIRouter(prefix="/patients/{patient_id}/medications", tags=["medications"])


@router.get("", response_model=list[MedicationOut])
async def list_medications(patient: OwnedPatient, db: DB) -> list[MedicationOut]:
    meds = (await db.execute(
        select(Medication).where(Medication.patient_id == patient.id)
        .order_by(Medication.active.desc(), Medication.started_at.desc())
    )).scalars().all()
    return [MedicationOut.model_validate(m) for m in meds]


@router.post("", response_model=MedicationOut, status_code=201)
async def add_medication(body: MedicationCreate, patient: OwnedPatient, db: DB) -> MedicationOut:
    med = Medication(patient_id=patient.id, **body.model_dump())
    db.add(med)
    db.add(TimelineEvent(
        patient_id=patient.id, event_type="medication_started",
        title=f"Started {body.name} {body.dosage}".strip(),
        occurred_at=body.started_at or datetime.now(timezone.utc),
    ))
    await db.commit()
    return MedicationOut.model_validate(med)


@router.post("/{medication_id}/stop", response_model=MedicationOut)
async def stop_medication(medication_id: str, patient: OwnedPatient, db: DB) -> MedicationOut:
    med = (await db.execute(select(Medication).where(
        Medication.id == medication_id, Medication.patient_id == patient.id
    ))).scalar_one_or_none()
    if med is None:
        raise HTTPException(404, "Medication not found")
    med.active = False
    med.stopped_at = datetime.now(timezone.utc)
    db.add(TimelineEvent(
        patient_id=patient.id, event_type="medication_stopped",
        title=f"Stopped {med.name}", occurred_at=med.stopped_at,
    ))
    await db.commit()
    return MedicationOut.model_validate(med)


@router.get("/interactions", response_model=list[InteractionOut])
async def interactions(patient: OwnedPatient, db: DB) -> list[InteractionOut]:
    meds = (await db.execute(select(Medication).where(
        Medication.patient_id == patient.id, Medication.active == True  # noqa: E712
    ))).scalars().all()
    return check_interactions([f"{m.name} {m.dosage}" for m in meds])

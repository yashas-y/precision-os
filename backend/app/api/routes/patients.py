"""Patient profile CRUD."""
from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import DB, CurrentUser, OwnedPatient
from app.core.audit import audit
from app.db.models import Patient
from app.schemas import PatientCreate, PatientOut
from app.services.purge import purge_patient

router = APIRouter(prefix="/patients", tags=["patients"])


@router.get("", response_model=list[PatientOut])
async def list_patients(user: CurrentUser, db: DB) -> list[PatientOut]:
    patients = (await db.execute(
        select(Patient).where(Patient.user_id == user.id).order_by(Patient.created_at)
    )).scalars().all()
    return [PatientOut.model_validate(p) for p in patients]


@router.post("", response_model=PatientOut, status_code=201)
async def create_patient(body: PatientCreate, user: CurrentUser, db: DB) -> PatientOut:
    patient = Patient(user_id=user.id, **body.model_dump())
    db.add(patient)
    await db.flush()
    audit(db, user.id, "patient_create", "patient", patient.id)
    await db.commit()
    return PatientOut.model_validate(patient)


@router.get("/{patient_id}", response_model=PatientOut)
async def get_patient(patient: OwnedPatient) -> PatientOut:
    return PatientOut.model_validate(patient)


@router.delete("/{patient_id}", status_code=204)
async def delete_patient(patient: OwnedPatient, db: DB) -> None:
    """Remove the patient and every associated row, file, and vector."""
    audit(db, patient.user_id, "patient_delete", "patient", patient.id)
    await purge_patient(db, patient)
    await db.commit()

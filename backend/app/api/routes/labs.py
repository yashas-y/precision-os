"""Lab results, trends, and abnormal filtering."""
from __future__ import annotations

from fastapi import APIRouter
from sqlalchemy import select

from app.api.deps import DB, OwnedPatient
from app.db.models import LabResult
from app.schemas import LabResultOut, LabTrend
from app.services.trends import compute_trends

router = APIRouter(prefix="/patients/{patient_id}/labs", tags=["labs"])


async def _all_labs(patient_id: str, db) -> list[LabResult]:
    return list((await db.execute(
        select(LabResult).where(LabResult.patient_id == patient_id).order_by(LabResult.collected_at)
    )).scalars().all())


@router.get("", response_model=list[LabResultOut])
async def list_labs(patient: OwnedPatient, db: DB,
                    analyte: str | None = None, abnormal_only: bool = False) -> list[LabResultOut]:
    labs = await _all_labs(patient.id, db)
    if analyte:
        labs = [l for l in labs if l.analyte == analyte]
    if abnormal_only:
        labs = [l for l in labs if l.flag != "normal"]
    return [LabResultOut.model_validate(l) for l in labs]


@router.get("/trends", response_model=list[LabTrend])
async def lab_trends(patient: OwnedPatient, db: DB) -> list[LabTrend]:
    return compute_trends(await _all_labs(patient.id, db))

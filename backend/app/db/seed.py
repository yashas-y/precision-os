"""Seed the database with a demo account and a realistic patient story.

    python -m app.db.seed

Demo login: demo@precision-os.dev / demo1234

The story (Sarah Chen, 38F): 18 months of labs showing declining ferritin
(iron depletion), HbA1c creeping through the prediabetes threshold, a
transient ALT bump, and LDL improving after starting a statin — enough
signal for every agent to have something real to say.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone

from sqlalchemy import select

from app.core.security import hash_password
from app.db.models import (FollowUp, Insight, LabResult, Medication, Patient,
                           TimelineEvent, TrialMatch, User)
from app.db.session import SessionLocal, init_db
from app.services.reference_ranges import ANALYTES, flag_value

DEMO_EMAIL = "demo@precision-os.dev"
DEMO_PASSWORD = "demo1234"


def _dt(iso: str) -> datetime:
    return datetime.fromisoformat(iso).replace(tzinfo=timezone.utc)


DRAW_DATES = ["2025-01-10", "2025-03-22", "2025-06-15", "2025-09-30", "2026-01-18", "2026-06-20"]

# analyte -> series aligned with DRAW_DATES (None = not measured that draw)
LAB_SERIES: dict[str, list[float | None]] = {
    "ferritin":          [48, 35, 22, 15, 11, 9],
    "hemoglobin":        [13.5, 13.2, 12.9, 12.5, 12.1, 11.8],
    "mcv":               [92, 90, 88, 86, 84, 82],
    "hba1c":             [5.6, 5.7, 5.8, 5.9, 6.0, 6.1],
    "glucose":           [92, 96, 98, 101, 104, 106],
    "alt":               [22, 24, 45, 38, 30, 26],
    "ast":               [20, 22, 34, 30, 26, 24],
    "ldl":               [142, 138, 136, 139, 121, 108],
    "hdl":               [52, 54, 51, 53, 55, 56],
    "cholesterol_total": [228, 224, 220, 226, 202, 188],
    "triglycerides":     [140, 148, 155, 150, 132, 120],
    "tsh":               [1.8, None, 2.1, None, 2.4, 2.2],
    "creatinine":        [0.78, 0.80, 0.79, 0.82, 0.81, 0.83],
    "potassium":         [4.1, 4.2, 4.0, 4.3, 4.2, 4.4],
    "sodium":            [139, 140, 138, 139, 140, 139],
    "vitamin_d":         [22, None, 26, None, 31, 34],
    "wbc":               [6.2, 5.9, 6.4, 6.1, 6.6, 6.3],
    "platelets":         [265, 258, 270, 262, 275, 268],
}

MEDICATIONS = [
    dict(name="Lisinopril", dosage="10 mg", frequency="once daily", purpose="Blood pressure",
         prescriber="Dr. Patel", started_at=_dt("2024-08-12"), active=True),
    dict(name="Atorvastatin", dosage="10 mg", frequency="once daily at bedtime", purpose="Cholesterol",
         prescriber="Dr. Patel", started_at=_dt("2025-10-05"), active=True),
    dict(name="Vitamin D3", dosage="2000 IU", frequency="once daily", purpose="Vitamin D insufficiency",
         started_at=_dt("2025-07-01"), active=True),
    dict(name="Ferrous Sulfate", dosage="325 mg", frequency="every other day", purpose="Iron supplementation",
         prescriber="Dr. Patel", started_at=_dt("2026-02-01"), active=True),
    dict(name="Ibuprofen", dosage="400 mg", frequency="as needed", purpose="Occasional headaches",
         started_at=_dt("2023-01-01"), active=True),
]

EVENTS = [
    ("2024-08-12", "visit", "Annual physical with Dr. Patel",
     "Blood pressure 142/90 on two readings; started lisinopril 10 mg.", "attention"),
    ("2025-05-08", "imaging", "MRI — right knee",
     "Ordered for persistent running-related pain. Impression: small medial meniscus signal, no tear; mild patellofemoral cartilage thinning.", "info"),
    ("2025-07-01", "medication_started", "Started Vitamin D3 2000 IU",
     "After 25-OH vitamin D of 22 ng/mL.", "info"),
    ("2025-10-05", "medication_started", "Started Atorvastatin 10 mg",
     "LDL persistently >135 mg/dL; shared decision after ASCVD risk discussion.", "info"),
    ("2025-11-02", "vaccination", "Influenza vaccine", "", "info"),
    ("2026-02-01", "medication_started", "Started Ferrous Sulfate 325 mg",
     "Ferritin 11 ng/mL with falling hemoglobin.", "attention"),
    ("2026-06-24", "visit", "Follow-up visit with Dr. Patel",
     "Reviewed June labs; continue iron, recheck in 3 months.", "info"),
]

INSIGHTS = [
    ("lab_analysis", "trend", "important", "Ferritin has fallen 81% over 18 months",
     "Ferritin declined from 48 to 9 ng/mL across six draws and is now below the reference range (15–200 ng/mL). "
     "Hemoglobin and MCV are drifting down in parallel — a pattern consistent with progressive iron depletion. "
     "Iron supplementation started Feb 2026; the next draw will show whether stores are rebuilding.",
     [{"title": "Iron-Deficiency Anemia — Causes and Diagnosis", "source": "NIH / NHLBI",
       "url": "https://www.nhlbi.nih.gov/health/anemia/iron-deficiency-anemia"}]),
    ("risk", "risk", "attention", "HbA1c has crossed into the prediabetes range",
     "HbA1c rose steadily from 5.6% to 6.1% (prediabetes range: 5.7–6.4%). This is an associated risk pattern, not a diagnosis — "
     "lifestyle changes reduce progression to type 2 diabetes by ~58% in trials.",
     [{"title": "Standards of Care in Diabetes", "source": "American Diabetes Association",
       "url": "https://diabetesjournals.org/care/issue/47/Supplement_1"}]),
    ("medication", "interaction", "attention", "Ibuprofen + lisinopril: worth discussing",
     "Regular NSAID use can blunt lisinopril's blood-pressure effect and stress the kidneys. Occasional use is usually fine; "
     "worth mentioning at the next visit given both are on the active list.",
     [{"title": "Lisinopril label — Drug Interactions (NSAIDs)", "source": "FDA prescribing information",
       "url": "https://dailymed.nlm.nih.gov/dailymed/"}]),
    ("lab_analysis", "trend", "info", "LDL responding well to atorvastatin",
     "LDL fell from 139 to 108 mg/dL after starting atorvastatin in Oct 2025 — a 22% reduction, in line with expected response to a moderate-intensity statin.",
     [{"title": "Guideline on the Management of Blood Cholesterol", "source": "ACC/AHA",
       "url": "https://www.ahajournals.org/doi/10.1161/CIR.0000000000000625"}]),
]

FOLLOWUPS = [
    ("Recheck CBC + ferritin", "Confirm iron stores are rebuilding on supplementation.", "2026-09-20"),
    ("Repeat HbA1c", "Track the prediabetes-range trend after lifestyle changes.", "2026-09-20"),
    ("Blood pressure check", "Verify lisinopril control given occasional NSAID use.", "2026-08-01"),
    ("Discuss heavy periods with PCP", "Most common cause of iron loss in premenopausal women — worth a targeted conversation.", "2026-08-15"),
]

TRIALS = [
    ("NCT05555001", "Every-Other-Day vs Daily Oral Iron for Iron Deficiency in Premenopausal Women",
     "Phase 3", "Recruiting", "iron deficiency", "low ferritin (9 ng/mL) with declining hemoglobin", 0.93),
    ("NCT05555002", "Digital Lifestyle Coaching to Prevent Progression from Prediabetes to Type 2 Diabetes",
     "N/A", "Recruiting", "prediabetes", "HbA1c 6.1% in the 5.7–6.4% range", 0.88),
    ("NCT05555003", "Moderate-Intensity Statin Plus Nutraceuticals for LDL Optimization",
     "Phase 2", "Recruiting", "hypercholesterolemia", "on atorvastatin with LDL above 100 mg/dL", 0.74),
]


async def seed() -> None:
    await init_db()
    async with SessionLocal() as db:
        existing = (await db.execute(select(User).where(User.email == DEMO_EMAIL))).scalar_one_or_none()
        if existing:
            print(f"Demo account already exists ({DEMO_EMAIL}) — skipping seed.")
            return

        user = User(email=DEMO_EMAIL, hashed_password=hash_password(DEMO_PASSWORD), full_name="Demo User")
        db.add(user)
        await db.flush()

        patient = Patient(user_id=user.id, name="Sarah Chen", date_of_birth=_dt("1988-03-14"),
                          sex="female", conditions=["hypertension"], allergies=["penicillin"])
        db.add(patient)
        await db.flush()

        for analyte, series in LAB_SERIES.items():
            spec = ANALYTES[analyte]
            for date, value in zip(DRAW_DATES, series):
                if value is None:
                    continue
                db.add(LabResult(
                    patient_id=patient.id, panel=spec.panel, analyte=analyte,
                    display_name=spec.display, value=value, unit=spec.unit,
                    ref_low=spec.ref_low, ref_high=spec.ref_high,
                    flag=flag_value(spec, value), collected_at=_dt(date),
                ))

        for date in DRAW_DATES:
            db.add(TimelineEvent(patient_id=patient.id, event_type="lab_draw",
                                 title="Blood draw — CBC, CMP, lipids", occurred_at=_dt(date)))
        for date, etype, title, desc, severity in EVENTS:
            db.add(TimelineEvent(patient_id=patient.id, event_type=etype, title=title,
                                 description=desc, severity=severity, occurred_at=_dt(date)))

        for med in MEDICATIONS:
            db.add(Medication(patient_id=patient.id, **med))

        for agent, category, level, title, body, citations in INSIGHTS:
            db.add(Insight(patient_id=patient.id, agent=agent, category=category,
                           level=level, title=title, body=body, citations=citations))

        for title, detail, due in FOLLOWUPS:
            db.add(FollowUp(patient_id=patient.id, title=title, detail=detail, due_date=_dt(due)))

        for nct, title, phase, status, condition, reason, score in TRIALS:
            db.add(TrialMatch(patient_id=patient.id, nct_id=nct, title=title, phase=phase,
                              status=status, condition=condition, match_reason=reason,
                              score=score, url=f"https://clinicaltrials.gov/study/{nct}"))

        await db.commit()
        print(f"Seeded demo account: {DEMO_EMAIL} / {DEMO_PASSWORD} (patient: Sarah Chen)")


if __name__ == "__main__":
    asyncio.run(seed())

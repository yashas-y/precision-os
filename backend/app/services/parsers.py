"""Structured extraction from clinical document text.

Regex-first extraction against the canonical analyte dictionary — cheap,
auditable, and surprisingly effective for tabular lab PDFs. Documents whose
text defeats the rules still get indexed for RAG so chat can quote them.

Production path: layout-aware OCR (Textract/Azure Document Intelligence) and
LLM structured extraction with JSON-schema outputs, validated against the
same analyte dictionary before anything is written to the DB.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timezone

from app.services.reference_ranges import ALIAS_INDEX, ANALYTES, flag_value

# "Ferritin: 11 ng/mL (15 - 200)" / "ALT  45 U/L" / "HbA1c 6.1 %"
_VALUE = r"(?P<value>\d{1,4}(?:\.\d{1,2})?)"
_UNIT = r"(?P<unit>[a-zA-Zµ%/³²\.]+(?:/[a-zA-Zµ%³²\.]+)*)?"
_REF = r"(?:\(?\s*(?:ref(?:erence)?\s*(?:range)?:?\s*)?(?P<ref_low>\d+(?:\.\d+)?)\s*[-–]\s*(?P<ref_high>\d+(?:\.\d+)?)\s*\)?)?"

_DATE_PATTERNS = [
    (re.compile(r"(?:collect(?:ed|ion)|drawn|date of (?:collection|service)|report date)\D{0,10}(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})", re.I), "%m/%d/%Y"),
    (re.compile(r"(?:collect(?:ed|ion)|drawn|date of (?:collection|service)|report date)\D{0,10}(\d{4}-\d{2}-\d{2})", re.I), "%Y-%m-%d"),
]


@dataclass
class ParsedLab:
    analyte: str
    value: float
    unit: str
    ref_low: float | None
    ref_high: float | None
    flag: str


def extract_collection_date(text: str) -> datetime | None:
    for pattern, fmt in _DATE_PATTERNS:
        match = pattern.search(text)
        if not match:
            continue
        raw = match.group(1).replace("-", "/") if "/" in fmt else match.group(1)
        for candidate_fmt in (fmt, "%m/%d/%y"):
            try:
                return datetime.strptime(raw, candidate_fmt).replace(tzinfo=timezone.utc)
            except ValueError:
                continue
    return None


def parse_labs(text: str) -> list[ParsedLab]:
    """Find analyte measurements in free text using the alias dictionary."""
    results: list[ParsedLab] = []
    seen: set[str] = set()
    lowered = text.lower()

    # Longest aliases first so "hemoglobin a1c" wins over "hemoglobin".
    for alias in sorted(ALIAS_INDEX, key=len, reverse=True):
        key = ALIAS_INDEX[alias]
        if key in seen:
            continue
        pattern = re.compile(
            re.escape(alias) + r"\s*[:\-]?\s*" + _VALUE + r"\s*" + _UNIT + r"\s*" + _REF,
            re.IGNORECASE,
        )
        match = pattern.search(lowered)
        if not match:
            continue
        spec = ANALYTES[key]
        value = float(match.group("value"))
        ref_low = float(match.group("ref_low")) if match.group("ref_low") else None
        ref_high = float(match.group("ref_high")) if match.group("ref_high") else None
        results.append(ParsedLab(
            analyte=key, value=value,
            unit=match.group("unit") or spec.unit,
            ref_low=ref_low if ref_low is not None else spec.ref_low,
            ref_high=ref_high if ref_high is not None else spec.ref_high,
            flag=flag_value(spec, value, ref_low, ref_high),
        ))
        seen.add(key)
    return results


_MED_LINE = re.compile(
    r"^(?P<name>[A-Za-z][A-Za-z\- ]{2,40}?)\s+(?P<dosage>\d+(?:\.\d+)?\s*(?:mg|mcg|g|iu|units?|ml))\b"
    r"(?:\s+(?P<frequency>(?:once|twice|three times|\d+x?)?\s*(?:daily|weekly|nightly|a day|per day|at bedtime|as needed|prn)))?",
    re.IGNORECASE | re.MULTILINE,
)


def parse_medications(text: str) -> list[dict]:
    """Extract 'Name 10 mg daily'-style medication lines."""
    meds = []
    seen = set()
    for match in _MED_LINE.finditer(text):
        name = match.group("name").strip().title()
        if name.lower() in seen:
            continue
        seen.add(name.lower())
        meds.append({
            "name": name,
            "dosage": re.sub(r"\s+", " ", match.group("dosage")).strip(),
            "frequency": (match.group("frequency") or "").strip(),
        })
    return meds


def detect_doc_type(filename: str, text: str) -> str:
    name, body = filename.lower(), text.lower()
    if any(w in name or w in body for w in ("cbc", "cmp", "lab", "quest", "labcorp", "panel", "blood test")):
        return "lab_report"
    if any(w in name or w in body for w in ("mri", "ct ", "x-ray", "xray", "radiolog", "impression:", "ultrasound")):
        return "imaging_report"
    if any(w in name or w in body for w in ("medication list", "med list", "prescription", "pharmacy", "sig:")):
        return "medication_list"
    if any(w in name or w in body for w in ("vcf", "genom", "genetic", "23andme", "ancestry")):
        return "genetic_report"
    if any(w in name for w in ("apple_health", "fitbit", "export.csv", "health export")) or "step count" in body:
        return "wearable_export"
    if any(w in body for w in ("assessment and plan", "chief complaint", "progress note", "hpi:")):
        return "doctor_note"
    return "clinical_document"

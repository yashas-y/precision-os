"""Drug–drug interaction checking.

MVP: a curated, high-confidence interaction table keyed by generic-name
pairs, each entry citing FDA labeling or NIH sources. Production path:
license a comprehensive database (First Databank, Micromedex) or the free
NLM RxNorm/ONCHigh interaction sets — the API contract stays identical.
"""
from __future__ import annotations

import re
from itertools import combinations

from app.schemas import Citation, InteractionOut

_FDA = "FDA prescribing information"
_LABEL = "https://dailymed.nlm.nih.gov/dailymed/"

# Each rule: (ingredient_a, ingredient_b, severity, description, source_title, url)
_RULES: list[tuple[str, str, str, str, str, str]] = [
    ("warfarin", "ibuprofen", "major",
     "NSAIDs like ibuprofen increase bleeding risk when combined with warfarin by impairing platelet function and irritating the stomach lining.",
     "Coumadin (warfarin) label — Drug Interactions", _LABEL),
    ("warfarin", "naproxen", "major",
     "NSAIDs like naproxen increase bleeding risk when combined with warfarin.",
     "Coumadin (warfarin) label — Drug Interactions", _LABEL),
    ("warfarin", "aspirin", "major",
     "Aspirin adds antiplatelet effect to warfarin's anticoagulation, raising bleeding risk.",
     "Coumadin (warfarin) label — Drug Interactions", _LABEL),
    ("lisinopril", "ibuprofen", "moderate",
     "NSAIDs can blunt the blood-pressure-lowering effect of ACE inhibitors and, with regular use, stress the kidneys — especially when dehydrated.",
     "Lisinopril label — Drug Interactions (NSAIDs)", _LABEL),
    ("lisinopril", "spironolactone", "moderate",
     "Combining an ACE inhibitor with a potassium-sparing diuretic can raise potassium to dangerous levels (hyperkalemia).",
     "Lisinopril label — Drug Interactions (agents increasing serum potassium)", _LABEL),
    ("lisinopril", "potassium", "moderate",
     "ACE inhibitors reduce potassium excretion; potassium supplements can push levels too high.",
     "Lisinopril label — Drug Interactions", _LABEL),
    ("atorvastatin", "clarithromycin", "major",
     "Clarithromycin blocks the enzyme (CYP3A4) that clears atorvastatin, raising statin levels and the risk of muscle injury (myopathy/rhabdomyolysis).",
     "Lipitor (atorvastatin) label — Drug Interactions", _LABEL),
    ("simvastatin", "clarithromycin", "major",
     "Clarithromycin is contraindicated with simvastatin due to greatly increased myopathy risk.",
     "Zocor (simvastatin) label — Contraindications", _LABEL),
    ("atorvastatin", "grapefruit", "minor",
     "Large amounts of grapefruit juice can raise atorvastatin levels modestly.",
     "Lipitor (atorvastatin) label — Drug Interactions", _LABEL),
    ("levothyroxine", "calcium", "minor",
     "Calcium supplements can bind levothyroxine in the gut and reduce absorption — separate doses by at least 4 hours.",
     "Synthroid (levothyroxine) label — Drug Interactions", _LABEL),
    ("levothyroxine", "ferrous", "minor",
     "Iron supplements reduce levothyroxine absorption — separate doses by at least 4 hours.",
     "Synthroid (levothyroxine) label — Drug Interactions", _LABEL),
    ("sertraline", "tramadol", "major",
     "Both drugs increase serotonin; combined use raises the risk of serotonin syndrome (agitation, rapid heart rate, high temperature).",
     "Sertraline label — Warnings (Serotonin Syndrome)", _LABEL),
    ("omeprazole", "clopidogrel", "moderate",
     "Omeprazole reduces activation of clopidogrel, potentially lowering its protective antiplatelet effect.",
     "Plavix (clopidogrel) label — Drug Interactions", _LABEL),
    ("metformin", "prednisone", "moderate",
     "Corticosteroids raise blood sugar and can work against metformin's glucose control.",
     "Metformin label — Drug Interactions", _LABEL),
]

# Which drugs are known to burden which organ systems (for "which of my meds
# affect my kidneys/liver?" style questions).
ORGAN_EFFECTS: dict[str, list[tuple[str, str]]] = {
    "kidney": [
        ("ibuprofen", "NSAIDs reduce kidney blood flow with regular use, particularly alongside ACE inhibitors or dehydration."),
        ("naproxen", "NSAIDs reduce kidney blood flow with regular use."),
        ("lisinopril", "ACE inhibitors change kidney filtration pressure — usually protective, but creatinine and potassium need monitoring."),
        ("metformin", "Cleared by the kidneys; dose must be reduced if kidney function declines."),
    ],
    "liver": [
        ("atorvastatin", "Statins occasionally elevate liver enzymes; labels recommend enzyme checks if symptoms appear."),
        ("acetaminophen", "High doses are the leading cause of drug-induced liver injury; keep under 3–4 g/day."),
        ("methotrexate", "Requires periodic liver-function monitoring."),
    ],
}


def _normalize(name: str) -> str:
    """Reduce 'Atorvastatin 10 mg tablet' -> 'atorvastatin'."""
    name = name.lower()
    name = re.sub(r"\d+(\.\d+)?\s*(mg|mcg|g|iu|units?|ml)\b", " ", name)
    name = re.sub(r"\b(tablet|capsule|oral|daily|prn|extended release|er|xr)\b", " ", name)
    return name.strip()


def check_interactions(med_names: list[str]) -> list[InteractionOut]:
    """Return all known interactions among the given medication names."""
    normalized = [(_normalize(n), n) for n in med_names]
    results: list[InteractionOut] = []
    for (norm_a, raw_a), (norm_b, raw_b) in combinations(normalized, 2):
        for a, b, severity, desc, src_title, url in _RULES:
            if (a in norm_a and b in norm_b) or (a in norm_b and b in norm_a):
                results.append(InteractionOut(
                    drug_a=raw_a, drug_b=raw_b, severity=severity, description=desc,
                    citations=[Citation(title=src_title, source=_FDA, url=url)],
                ))
    order = {"major": 0, "moderate": 1, "minor": 2}
    results.sort(key=lambda r: order.get(r.severity, 3))
    return results


def organ_burden(med_names: list[str], organ: str) -> list[tuple[str, str]]:
    """Return (medication, explanation) pairs for meds affecting an organ."""
    entries = ORGAN_EFFECTS.get(organ.lower(), [])
    hits = []
    for raw in med_names:
        norm = _normalize(raw)
        for drug, explanation in entries:
            if drug in norm:
                hits.append((raw, explanation))
    return hits

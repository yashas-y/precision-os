"""Canonical lab analyte dictionary.

Maps free-text lab names found in PDFs to canonical analytes with typical
adult reference ranges. Ranges printed on an uploaded report always take
precedence; these are fallbacks for parsing and flagging.

Reference ranges are typical adult values compiled from NIH MedlinePlus
laboratory test references (https://medlineplus.gov/lab-tests/). Real ranges
vary by lab, age, and sex — which is exactly what the UI tells users.
"""
from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class AnalyteSpec:
    key: str                 # canonical id, e.g. "ferritin"
    display: str             # human name, e.g. "Ferritin"
    unit: str
    ref_low: float | None
    ref_high: float | None
    panel: str
    description: str         # one-line plain-English explanation
    aliases: tuple[str, ...] = field(default_factory=tuple)


ANALYTES: dict[str, AnalyteSpec] = {
    a.key: a
    for a in [
        # ── CBC ──────────────────────────────────────────────────────────
        AnalyteSpec("hemoglobin", "Hemoglobin", "g/dL", 12.0, 16.0, "CBC",
                    "The oxygen-carrying protein in red blood cells.",
                    ("hgb", "hb", "haemoglobin")),
        AnalyteSpec("hematocrit", "Hematocrit", "%", 36.0, 46.0, "CBC",
                    "The fraction of blood volume made of red blood cells.",
                    ("hct",)),
        AnalyteSpec("wbc", "White Blood Cells", "10³/µL", 4.0, 11.0, "CBC",
                    "Immune cells that fight infection.",
                    ("white blood cell", "white blood cells", "leukocytes", "wbc count")),
        AnalyteSpec("platelets", "Platelets", "10³/µL", 150.0, 400.0, "CBC",
                    "Cell fragments that help blood clot.",
                    ("plt", "platelet count")),
        AnalyteSpec("mcv", "MCV", "fL", 80.0, 100.0, "CBC",
                    "Average red blood cell size; low values can accompany iron deficiency.",
                    ("mean corpuscular volume",)),
        # ── CMP ──────────────────────────────────────────────────────────
        AnalyteSpec("glucose", "Glucose (fasting)", "mg/dL", 70.0, 99.0, "CMP",
                    "Blood sugar; the fuel your cells burn.",
                    ("fasting glucose", "blood glucose", "glu")),
        AnalyteSpec("creatinine", "Creatinine", "mg/dL", 0.6, 1.2, "CMP",
                    "A muscle waste product filtered by the kidneys — a kidney-function marker.",
                    ("creat", "cr")),
        AnalyteSpec("egfr", "eGFR", "mL/min/1.73m²", 90.0, None, "CMP",
                    "Estimated kidney filtration rate.",
                    ("estimated gfr", "gfr")),
        AnalyteSpec("bun", "BUN", "mg/dL", 7.0, 20.0, "CMP",
                    "Blood urea nitrogen, another kidney-function marker.",
                    ("urea nitrogen", "blood urea nitrogen")),
        AnalyteSpec("sodium", "Sodium", "mmol/L", 135.0, 145.0, "CMP",
                    "The main electrolyte controlling fluid balance.",
                    ("na",)),
        AnalyteSpec("potassium", "Potassium", "mmol/L", 3.5, 5.1, "CMP",
                    "An electrolyte critical for heart rhythm and muscles.",
                    ("k",)),
        AnalyteSpec("alt", "ALT", "U/L", 7.0, 40.0, "CMP",
                    "A liver enzyme; elevations can indicate liver stress.",
                    ("alanine aminotransferase", "sgpt")),
        AnalyteSpec("ast", "AST", "U/L", 10.0, 40.0, "CMP",
                    "A liver/muscle enzyme often read alongside ALT.",
                    ("aspartate aminotransferase", "sgot")),
        AnalyteSpec("alp", "Alkaline Phosphatase", "U/L", 40.0, 130.0, "CMP",
                    "An enzyme from liver and bone.",
                    ("alkaline phosphatase", "alk phos")),
        AnalyteSpec("bilirubin_total", "Total Bilirubin", "mg/dL", 0.1, 1.2, "CMP",
                    "A pigment from red-cell turnover, cleared by the liver.",
                    ("total bilirubin", "bilirubin")),
        AnalyteSpec("albumin", "Albumin", "g/dL", 3.5, 5.0, "CMP",
                    "The main blood protein, made by the liver.",
                    ()),
        AnalyteSpec("calcium", "Calcium", "mg/dL", 8.5, 10.5, "CMP",
                    "A mineral vital for bones, nerves, and muscles.",
                    ("ca",)),
        # ── Lipids ───────────────────────────────────────────────────────
        AnalyteSpec("cholesterol_total", "Total Cholesterol", "mg/dL", None, 200.0, "Lipid",
                    "All cholesterol carried in your blood.",
                    ("total cholesterol", "cholesterol")),
        AnalyteSpec("ldl", "LDL Cholesterol", "mg/dL", None, 100.0, "Lipid",
                    "\"Bad\" cholesterol; higher values raise cardiovascular risk.",
                    ("ldl cholesterol", "ldl-c")),
        AnalyteSpec("hdl", "HDL Cholesterol", "mg/dL", 40.0, None, "Lipid",
                    "\"Good\" cholesterol that helps clear LDL.",
                    ("hdl cholesterol", "hdl-c")),
        AnalyteSpec("triglycerides", "Triglycerides", "mg/dL", None, 150.0, "Lipid",
                    "Blood fats stored for energy.",
                    ("trig", "tg")),
        # ── Metabolic / endocrine / other ────────────────────────────────
        AnalyteSpec("hba1c", "HbA1c", "%", None, 5.7, "Metabolic",
                    "Average blood sugar over ~3 months. 5.7–6.4% is the prediabetes range.",
                    ("hemoglobin a1c", "a1c", "glycated hemoglobin")),
        AnalyteSpec("tsh", "TSH", "mIU/L", 0.4, 4.5, "Thyroid",
                    "Thyroid-stimulating hormone; screens thyroid function.",
                    ("thyroid stimulating hormone",)),
        AnalyteSpec("ferritin", "Ferritin", "ng/mL", 15.0, 200.0, "Iron",
                    "Your body's iron storage protein — the earliest marker of iron deficiency.",
                    ()),
        AnalyteSpec("iron", "Serum Iron", "µg/dL", 60.0, 170.0, "Iron",
                    "Iron currently circulating in blood.",
                    ("serum iron",)),
        AnalyteSpec("vitamin_d", "Vitamin D (25-OH)", "ng/mL", 30.0, 100.0, "Vitamins",
                    "Supports bone health and immune function.",
                    ("vitamin d", "25-hydroxyvitamin d", "25-oh vitamin d", "vit d")),
        AnalyteSpec("vitamin_b12", "Vitamin B12", "pg/mL", 200.0, 900.0, "Vitamins",
                    "Needed for nerve function and red-cell production.",
                    ("b12", "cobalamin")),
        AnalyteSpec("crp", "CRP", "mg/L", None, 3.0, "Inflammation",
                    "C-reactive protein, a general inflammation marker.",
                    ("c-reactive protein", "hs-crp")),
    ]
}

# alias -> canonical key lookup (lowercase)
ALIAS_INDEX: dict[str, str] = {}
for spec in ANALYTES.values():
    ALIAS_INDEX[spec.key.replace("_", " ")] = spec.key
    ALIAS_INDEX[spec.display.lower()] = spec.key
    for alias in spec.aliases:
        ALIAS_INDEX[alias.lower()] = spec.key


def flag_value(spec: AnalyteSpec, value: float,
               ref_low: float | None = None, ref_high: float | None = None) -> str:
    low = ref_low if ref_low is not None else spec.ref_low
    high = ref_high if ref_high is not None else spec.ref_high
    if low is not None and value < low:
        return "low"
    if high is not None and value > high:
        return "high"
    return "normal"

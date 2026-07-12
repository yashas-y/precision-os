"""Unit tests for the deterministic core: parsing, flagging, routing, safety."""
from __future__ import annotations

from app.agents.orchestrator import route_intents
from app.core.safety import DISCLAIMER, apply_guardrails
from app.services.interactions import check_interactions
from app.services.parsers import detect_doc_type, parse_labs, parse_medications
from app.services.reference_ranges import ANALYTES, flag_value


def test_parse_labs_extracts_values_and_flags():
    text = """LABCORP RESULTS  Collected: 06/20/2026
    Ferritin: 9 ng/mL (15 - 200)
    Hemoglobin 11.8 g/dL
    HbA1c 6.1 %
    ALT 26 U/L
    """
    parsed = {p.analyte: p for p in parse_labs(text)}
    assert parsed["ferritin"].value == 9 and parsed["ferritin"].flag == "low"
    assert parsed["ferritin"].ref_low == 15  # range printed on report wins
    assert parsed["hemoglobin"].flag == "low"
    assert parsed["hba1c"].flag == "high"
    assert parsed["alt"].flag == "normal"


def test_parse_medications():
    meds = parse_medications("Atorvastatin 10 mg once daily\nIbuprofen 400 mg as needed\n")
    names = {m["name"] for m in meds}
    assert names == {"Atorvastatin", "Ibuprofen"}


def test_doc_type_detection():
    assert detect_doc_type("cbc_panel.pdf", "") == "lab_report"
    assert detect_doc_type("report.pdf", "MRI of the right knee. Impression: no tear.") == "imaging_report"


def test_flagging_handles_one_sided_ranges():
    assert flag_value(ANALYTES["hba1c"], 6.1) == "high"
    assert flag_value(ANALYTES["hdl"], 35) == "low"
    assert flag_value(ANALYTES["egfr"], 95) == "normal"


def test_interaction_detection_normalizes_names():
    results = check_interactions(["Lisinopril 10 mg", "Ibuprofen 400 mg tablet"])
    assert len(results) == 1 and results[0].severity == "moderate"
    assert results[0].citations  # every interaction cites its source


def test_intent_routing():
    assert "lab_analysis" in route_intents("Explain my ferritin")
    assert "medication" in route_intents("Which medications affect my kidneys?")
    assert "timeline" in route_intents("What changed since my last blood test?")
    assert "care_planning" in route_intents("What questions should I ask my cardiologist?")
    assert route_intents("hello") == ["lab_analysis", "timeline"]  # sensible default


def test_guardrails_soften_diagnosis_and_append_disclaimer():
    out = apply_guardrails("You have iron deficiency anemia.")
    assert "you have iron deficiency" not in out.lower()
    assert DISCLAIMER.split("—")[0].strip() in out

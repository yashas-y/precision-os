"""Risk Assessment Agent — long-term risk signals with explicit uncertainty.

Rule-based signal detection over lab trends and history. Never diagnoses:
each signal is phrased as an association with an uncertainty statement, and
the synthesis layer preserves that framing.
"""
from __future__ import annotations

from dataclasses import dataclass

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.services.trends import compute_trends


@dataclass
class RiskSignal:
    name: str
    level: str        # attention | important
    rationale: str
    uncertainty: str  # explicit statement of what this does NOT establish
    evidence_query: str


def detect_risk_signals(ctx: AgentContext) -> list[RiskSignal]:
    signals: list[RiskSignal] = []
    trends = {t.analyte: t for t in compute_trends(ctx.snapshot.labs)}

    hba1c = trends.get("hba1c")
    if hba1c and 5.7 <= hba1c.latest_value < 6.5:
        rising = " and has been rising" if hba1c.direction == "rising" else ""
        signals.append(RiskSignal(
            "Blood sugar in the prediabetes range",
            "important" if hba1c.direction == "rising" else "attention",
            f"HbA1c is {hba1c.latest_value:g}% (5.7–6.4% is the prediabetes range){rising}. "
            "Sustained values here are associated with increased long-term risk of type 2 diabetes.",
            "Prediabetes is not diabetes; many people never progress, and lifestyle changes cut progression risk roughly in half in trials.",
            "prediabetes progression prevention lifestyle"))

    ferritin = trends.get("ferritin")
    if ferritin and (ferritin.latest_flag == "low" or (ferritin.direction == "falling" and ferritin.latest_value < 30)):
        signals.append(RiskSignal(
            "Declining iron stores",
            "important" if ferritin.latest_flag == "low" else "attention",
            f"Ferritin is {ferritin.latest_value:g} {ferritin.unit} and trending {ferritin.direction}. "
            "Low ferritin means depleted iron stores, which can progress to iron-deficiency anemia.",
            "A single low ferritin does not identify the cause; common benign causes (like menstrual blood loss) and ones that need work-up look identical on this test.",
            "ferritin iron deficiency evaluation adult"))

    ldl = trends.get("ldl")
    if ldl and ldl.latest_value >= 130:
        signals.append(RiskSignal(
            "Elevated LDL cholesterol",
            "attention",
            f"LDL is {ldl.latest_value:g} mg/dL. Long-term LDL elevation is causally linked to cardiovascular risk.",
            "Risk depends on the whole picture (blood pressure, smoking, family history) — a formal ASCVD risk score with your clinician gives real numbers.",
            "LDL cholesterol cardiovascular risk management"))

    alt = trends.get("alt")
    if alt and alt.latest_flag == "high":
        signals.append(RiskSignal(
            "Elevated liver enzyme (ALT)",
            "attention",
            f"ALT is {alt.latest_value:g} U/L, above the reference range. Mild elevations are common and often transient.",
            "Medications, recent exercise, alcohol, and fatty liver all cause this pattern; a repeat test is usually the first step, not a conclusion.",
            "mild ALT elevation evaluation"))

    egfr = trends.get("egfr")
    creatinine = trends.get("creatinine")
    if (egfr and egfr.direction == "falling") or (creatinine and creatinine.direction == "rising"):
        signals.append(RiskSignal(
            "Kidney function trend worth watching",
            "attention",
            "Kidney filtration markers have moved in the wrong direction across recent draws.",
            "Trends over 2–3 draws can reflect hydration or medication timing rather than kidney disease; consistency over time is what matters.",
            "eGFR decline monitoring NSAID"))

    return signals


class RiskAssessmentAgent(BaseAgent):
    name = "risk"
    title = "Risk Assessment Agent"

    async def run(self, ctx: AgentContext) -> AgentResult:
        signals = detect_risk_signals(ctx)
        if not signals:
            return AgentResult(self.name, self.title,
                               "No long-term risk signals detected in the current data. "
                               "This reflects only what has been uploaded — it is not a clean bill of health.")

        lines = [f"**{len(signals)} long-term signal(s) worth understanding (not diagnoses):**\n"]
        citations = []
        for s in signals:
            lines.append(f"- **{s.name}** ({s.level})\n  {s.rationale}\n  *Uncertainty: {s.uncertainty}*")
            evidence = await ctx.retriever.retrieve(s.evidence_query, use_pubmed=False)
            citations.extend(evidence.citations[:1])

        return AgentResult(self.name, self.title, "\n".join(lines), citations,
                           data={"signals": [s.name for s in signals]})

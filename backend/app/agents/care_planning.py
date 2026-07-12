"""Care Planning Agent — doctor-visit questions and age-based screening guidance."""
from __future__ import annotations

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.agents.risk import detect_risk_signals
from app.services.interactions import check_interactions
from app.services.trends import compute_trends


def screening_recommendations(age: int | None, sex: str) -> list[str]:
    """USPSTF A/B-grade screening items relevant to age and sex."""
    if age is None:
        return ["Add a date of birth to the profile to get age-based screening guidance."]
    items = ["Blood pressure check at least annually (all adults)."]
    if 35 <= age <= 70:
        items.append("Prediabetes/diabetes screening every 3 years (adults 35–70 with overweight).")
    if age >= 45:
        items.append("Colorectal cancer screening (colonoscopy every 10 years or annual stool testing), ages 45–75.")
    if sex.lower().startswith("f"):
        if 21 <= age <= 65:
            items.append("Cervical cancer screening every 3–5 years, ages 21–65.")
        if 40 <= age <= 74:
            items.append("Breast cancer screening (mammography) every 2 years, ages 40–74.")
    if age >= 50:
        items.append("Lung cancer screening if there is a significant smoking history (ages 50–80).")
    return items


class CarePlanningAgent(BaseAgent):
    name = "care_planning"
    title = "Care Planning Agent"

    async def run(self, ctx: AgentContext) -> AgentResult:
        snap = ctx.snapshot
        questions: list[str] = []

        # Questions from abnormal/moving labs
        for t in compute_trends(snap.labs):
            if t.latest_flag != "normal":
                questions.append(f'"My {t.display_name} is {t.latest_value:g} {t.unit} and {t.direction}. '
                                 f'What follow-up testing makes sense, and on what timeline?"')
            elif t.direction != "stable" and len(questions) < 6:
                questions.append(f'"My {t.display_name} has been {t.direction} — is that meaningful for me?"')

        # Questions from medication interactions
        names = [f"{m.name} {m.dosage}" for m in snap.active_medications]
        for ix in check_interactions(names)[:2]:
            questions.append(f'"I take {ix.drug_a} and {ix.drug_b} together — should we adjust anything?"')

        # Questions from risk signals
        for s in detect_risk_signals(ctx)[:2]:
            questions.append(f'"What would you want to see change before being concerned about {s.name.lower()}?"')

        lines = []
        if questions:
            lines.append("**Questions worth asking at the next appointment:**")
            lines.extend(f"{i}. {q}" for i, q in enumerate(questions[:7], 1))
        else:
            lines.append("No data-driven questions yet — upload labs or medications to generate them.")

        lines.append(f"\n**Screening guidance for a {snap.age or '—'}-year-old ({snap.patient.sex}):**")
        lines.extend(f"- {item}" for item in screening_recommendations(snap.age, snap.patient.sex))

        evidence = await ctx.retriever.retrieve("adult preventive screening recommendations", use_pubmed=False)
        return AgentResult(self.name, self.title, "\n".join(lines), evidence.citations[:2],
                           data={"question_count": len(questions)})

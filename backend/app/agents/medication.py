"""Medication Agent — interaction detection, explanations, organ-burden queries."""
from __future__ import annotations

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.services.interactions import check_interactions, organ_burden


class MedicationAgent(BaseAgent):
    name = "medication"
    title = "Medication Agent"

    async def run(self, ctx: AgentContext) -> AgentResult:
        meds = ctx.snapshot.active_medications
        if not meds:
            return AgentResult(self.name, self.title, "No active medications on file.")

        names = [f"{m.name} {m.dosage}".strip() for m in meds]
        lines: list[str] = [f"**Active medications ({len(meds)}):**"]
        for m in meds:
            purpose = f" — {m.purpose}" if m.purpose else ""
            lines.append(f"- **{m.name}** {m.dosage} {m.frequency}{purpose}")

        citations = []

        # Organ-specific question? ("which meds affect my kidneys")
        query = ctx.query.lower()
        for organ, keywords in (("kidney", ("kidney", "renal")), ("liver", ("liver", "hepatic"))):
            if any(k in query for k in keywords):
                hits = organ_burden(names, organ)
                if hits:
                    lines.append(f"\n**Medications with known {organ} considerations:**")
                    for med, why in hits:
                        lines.append(f"- **{med}** — {why}")
                else:
                    lines.append(f"\nNone of the active medications have well-known {organ} interactions "
                                 "in our reference set, but your clinician or pharmacist can review comprehensively.")

        # Always check pairwise interactions
        interactions = check_interactions(names)
        if interactions:
            lines.append(f"\n**Potential interactions detected ({len(interactions)}):**")
            for ix in interactions:
                lines.append(f"- **{ix.drug_a} + {ix.drug_b}** ({ix.severity}): {ix.description}")
                citations.extend(ix.citations)
        else:
            lines.append("\nNo interactions found among active medications in our curated reference set.")

        evidence = await ctx.retriever.retrieve(f"{meds[0].name} safety monitoring", use_pubmed=False)
        citations.extend(evidence.citations[:2])

        return AgentResult(self.name, self.title, "\n".join(lines), citations,
                           data={"interaction_count": len(interactions)})

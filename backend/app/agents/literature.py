"""Literature Agent — biomedical evidence retrieval with citations."""
from __future__ import annotations

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.agents.lab_analysis import analytes_in_query
from app.services.reference_ranges import ANALYTES


class LiteratureAgent(BaseAgent):
    name = "literature"
    title = "Literature Agent"

    async def run(self, ctx: AgentContext) -> AgentResult:
        # Enrich the search with the patient's context so evidence is on-topic
        query = ctx.query
        keys = analytes_in_query(ctx.query)
        if keys:
            query = " ".join(ANALYTES[k].display for k in keys[:2]) + " clinical significance"

        evidence = await ctx.retriever.retrieve(query, use_pubmed=True, k=4)
        if not evidence.citations:
            return AgentResult(self.name, self.title,
                               "No matching sources found (PubMed may be unreachable offline).")

        lines = ["**Relevant evidence:**"]
        for i, c in enumerate(evidence.citations, 1):
            snippet = f" — {c.snippet[:200]}…" if c.snippet else ""
            lines.append(f"- {c.title} ({c.source}){snippet}")
        return AgentResult(self.name, self.title, "\n".join(lines), evidence.citations)

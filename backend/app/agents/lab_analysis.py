"""Lab Analysis Agent — abnormal detection, plain-English explanation, trends."""
from __future__ import annotations

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.services.reference_ranges import ALIAS_INDEX, ANALYTES
from app.services.trends import compute_trends

_ARROW = {"rising": "↑ rising", "falling": "↓ falling", "stable": "→ stable"}


def analytes_in_query(query: str) -> list[str]:
    """Detect canonical analytes mentioned in a free-text question."""
    q = query.lower()
    found: list[str] = []
    for alias, key in ALIAS_INDEX.items():
        if alias in q and key not in found:
            found.append(key)
    return found


class LabAnalysisAgent(BaseAgent):
    name = "lab_analysis"
    title = "Lab Analysis Agent"

    async def run(self, ctx: AgentContext) -> AgentResult:
        trends = compute_trends(ctx.snapshot.labs)
        if not trends:
            return AgentResult(self.name, self.title,
                               "No lab results on file yet. Upload a blood test report to begin tracking.")

        focus_keys = analytes_in_query(ctx.query)
        wants_abnormal_only = any(w in ctx.query.lower() for w in ("abnormal", "out of range", "flagged"))
        wants_liver = "liver" in ctx.query.lower()
        wants_kidney = "kidney" in ctx.query.lower() or "renal" in ctx.query.lower()

        selected = trends
        if focus_keys:
            selected = [t for t in trends if t.analyte in focus_keys] or trends
        elif wants_liver:
            selected = [t for t in trends if t.analyte in ("alt", "ast", "alp", "bilirubin_total", "albumin")]
        elif wants_kidney:
            selected = [t for t in trends if t.analyte in ("creatinine", "egfr", "bun", "potassium")]
        if wants_abnormal_only:
            selected = [t for t in selected if t.latest_flag != "normal"] or selected

        lines: list[str] = []
        abnormal = [t for t in trends if t.latest_flag != "normal"]
        lines.append(f"**{len(abnormal)} of {len(trends)} tracked analytes are currently outside their reference range.**\n")

        for t in selected[:8]:
            spec = ANALYTES.get(t.analyte)
            ref = ""
            if t.ref_low is not None and t.ref_high is not None:
                ref = f" (ref {t.ref_low:g}–{t.ref_high:g} {t.unit})"
            elif t.ref_high is not None:
                ref = f" (ref < {t.ref_high:g} {t.unit})"
            elif t.ref_low is not None:
                ref = f" (ref > {t.ref_low:g} {t.unit})"
            status = "" if t.latest_flag == "normal" else f" — **{t.latest_flag.upper()}**"
            lines.append(f"- **{t.display_name}: {t.latest_value:g} {t.unit}**{ref}{status}, "
                         f"{_ARROW[t.direction]} across {len(t.points)} measurement(s).")
            if spec:
                lines.append(f"  {spec.description}")

        # Evidence for the most relevant abnormal/focused analyte
        citations = []
        topic = (selected or trends)[0]
        evidence = await ctx.retriever.retrieve(
            f"{topic.display_name} {topic.latest_flag} interpretation adult", use_pubmed=True)
        citations = evidence.citations[:3]

        return AgentResult(
            self.name, self.title, "\n".join(lines), citations,
            data={"abnormal_count": len(abnormal),
                  "focused": [t.analyte for t in selected[:8]]},
        )

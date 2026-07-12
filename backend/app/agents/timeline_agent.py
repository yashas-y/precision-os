"""Timeline Agent — chronological health history and "what changed" questions."""
from __future__ import annotations

from collections import defaultdict

from app.agents.base import AgentContext, AgentResult, BaseAgent


class TimelineAgent(BaseAgent):
    name = "timeline"
    title = "Timeline Agent"

    async def run(self, ctx: AgentContext) -> AgentResult:
        snap = ctx.snapshot
        query = ctx.query.lower()

        # "What changed since my last blood test?" → diff the two latest draws
        if "changed" in query or "since" in query or "last blood test" in query:
            return await self._diff_recent_draws(ctx)

        # Imaging / document question → surface document summaries
        if any(w in query for w in ("mri", "ct", "x-ray", "xray", "imaging", "scan", "report", "summarize")):
            doc_lines = []
            for doc in snap.documents:
                if doc.summary:
                    doc_lines.append(f"- **{doc.filename}** ({doc.doc_type.replace('_', ' ')}, "
                                     f"{doc.uploaded_at:%b %d, %Y}): {doc.summary}")
            if doc_lines:
                return AgentResult(self.name, self.title,
                                   "**Relevant documents on file:**\n" + "\n".join(doc_lines))

        # Default: recent history overview
        events = snap.events[-12:]
        if not events:
            return AgentResult(self.name, self.title, "No timeline events recorded yet.")
        lines = ["**Recent health history (newest first):**"]
        for e in reversed(events):
            lines.append(f"- **{e.occurred_at:%b %d, %Y}** — {e.title}"
                         + (f": {e.description}" if e.description else ""))
        return AgentResult(self.name, self.title, "\n".join(lines))

    async def _diff_recent_draws(self, ctx: AgentContext) -> AgentResult:
        labs = ctx.snapshot.labs
        draws: dict[str, list] = defaultdict(list)
        for lab in labs:
            draws[lab.collected_at.strftime("%Y-%m-%d")].append(lab)
        if len(draws) < 2:
            return AgentResult(self.name, self.title,
                               "Only one blood draw is on file — nothing to compare yet.")

        dates = sorted(draws)
        prev_date, last_date = dates[-2], dates[-1]
        prev = {l.analyte: l for l in draws[prev_date]}
        last = {l.analyte: l for l in draws[last_date]}

        lines = [f"**Comparing your last two blood draws ({prev_date} → {last_date}):**"]
        changes = 0
        for analyte, current in last.items():
            before = prev.get(analyte)
            if before is None:
                lines.append(f"- **{current.display_name}**: new this draw — {current.value:g} {current.unit} ({current.flag}).")
                changes += 1
                continue
            delta = current.value - before.value
            pct = (delta / abs(before.value) * 100) if before.value else 0.0
            if abs(pct) >= 5 or current.flag != before.flag:
                flag_note = f", now **{current.flag.upper()}**" if current.flag != "normal" else ""
                lines.append(f"- **{current.display_name}**: {before.value:g} → {current.value:g} {current.unit} "
                             f"({pct:+.0f}%){flag_note}")
                changes += 1
        if changes == 0:
            lines.append("- All shared analytes moved less than 5% and no flags changed — a stable picture.")

        evidence = await ctx.retriever.retrieve("interpreting change between blood test results", use_pubmed=False)
        return AgentResult(self.name, self.title, "\n".join(lines), evidence.citations[:2],
                           data={"changed_count": changes, "from": prev_date, "to": last_date})

"""Clinical Trial Agent — matches patients to recruiting trials.

Queries the public ClinicalTrials.gov v2 API (keyless) using conditions
derived from the patient's profile and lab signals, and explains *why* each
trial matched. Falls back silently when offline; previously stored matches
remain visible in the UI.
"""
from __future__ import annotations

import logging

import httpx

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.agents.risk import detect_risk_signals
from app.schemas import Citation

logger = logging.getLogger(__name__)

_API = "https://clinicaltrials.gov/api/v2/studies"


def derive_conditions(ctx: AgentContext) -> list[tuple[str, str]]:
    """Return (condition, reason) pairs from profile + data signals."""
    conditions: list[tuple[str, str]] = []
    for c in ctx.snapshot.patient.conditions or []:
        conditions.append((c, f"listed in the patient profile ({c})"))
    for signal in detect_risk_signals(ctx):
        if "prediabetes" in signal.name.lower():
            conditions.append(("prediabetes", "HbA1c in the 5.7–6.4% range"))
        if "iron" in signal.name.lower():
            conditions.append(("iron deficiency", "low/declining ferritin on recent labs"))
        if "ldl" in signal.name.lower() or "cholesterol" in signal.name.lower():
            conditions.append(("hypercholesterolemia", "elevated LDL cholesterol"))
    seen = set()
    unique = []
    for cond, reason in conditions:
        if cond not in seen:
            seen.add(cond)
            unique.append((cond, reason))
    return unique[:3]


async def fetch_trials(condition: str, max_results: int = 3) -> list[dict]:
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            response = await client.get(_API, params={
                "query.cond": condition,
                "filter.overallStatus": "RECRUITING",
                "pageSize": max_results,
                "fields": "NCTId,BriefTitle,Phase,OverallStatus,Condition",
            })
            studies = response.json().get("studies", [])
    except Exception as exc:
        logger.info("ClinicalTrials.gov unavailable: %s", exc)
        return []
    trials = []
    for study in studies:
        ident = study.get("protocolSection", {}).get("identificationModule", {})
        design = study.get("protocolSection", {}).get("designModule", {})
        status = study.get("protocolSection", {}).get("statusModule", {})
        nct = ident.get("nctId", "")
        trials.append({
            "nct_id": nct,
            "title": ident.get("briefTitle", "Untitled study"),
            "phase": ", ".join(design.get("phases", [])) or "N/A",
            "status": status.get("overallStatus", "RECRUITING"),
            "url": f"https://clinicaltrials.gov/study/{nct}",
        })
    return trials


class ClinicalTrialAgent(BaseAgent):
    name = "trials"
    title = "Clinical Trial Agent"

    async def run(self, ctx: AgentContext) -> AgentResult:
        conditions = derive_conditions(ctx)
        if not conditions:
            return AgentResult(self.name, self.title,
                               "No matchable conditions found in the profile or lab signals yet.")

        lines = ["**Recruiting trials matched to this profile:**"]
        citations: list[Citation] = []
        found = 0
        matches: list[dict] = []
        for condition, reason in conditions:
            for trial in await fetch_trials(condition):
                found += 1
                lines.append(f"- **{trial['title']}** ({trial['nct_id']}, {trial['phase']}) — "
                             f"matched because {reason}.")
                citations.append(Citation(title=trial["title"], source="ClinicalTrials.gov", url=trial["url"]))
                matches.append({**trial, "condition": condition, "match_reason": reason})
        if found == 0:
            lines.append("- Could not reach ClinicalTrials.gov — previously saved matches are shown on the Trials page.")
        lines.append("\nEligibility always has fine print (age, labs, location); the study team makes the final call.")

        return AgentResult(self.name, self.title, "\n".join(lines), citations, data={"matches": matches})

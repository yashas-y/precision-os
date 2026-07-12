"""LangGraph orchestrator: route → run agents → synthesize.

Pipeline for every chat message:

    ┌────────┐    ┌──────────────┐    ┌─────────────┐
    │ router │ →  │  run_agents  │ →  │ synthesizer │
    └────────┘    └──────────────┘    └─────────────┘

- **router** picks 1–3 specialized agents from lightweight intent rules
  (deterministic, so routing is testable and free).
- **run_agents** executes them; each returns facts + citations computed
  from the patient's actual data.
- **synthesizer** numbers the deduplicated citations, asks the LLM to write
  a conversational answer *only* from that evidence, and applies the safety
  guardrails. With no API key the deterministic evidence summary is returned
  verbatim (MockProvider), so behavior is fully testable offline.
"""
from __future__ import annotations

import logging
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.agents.base import AgentContext, AgentResult, BaseAgent
from app.agents.care_planning import CarePlanningAgent
from app.agents.lab_analysis import LabAnalysisAgent, analytes_in_query
from app.agents.literature import LiteratureAgent
from app.agents.medication import MedicationAgent
from app.agents.risk import RiskAssessmentAgent
from app.agents.timeline_agent import TimelineAgent
from app.agents.trials_agent import ClinicalTrialAgent
from app.core.safety import SAFETY_SYSTEM_PROMPT, apply_guardrails
from app.schemas import Citation
from app.services.llm import get_llm

logger = logging.getLogger(__name__)

AGENTS: dict[str, BaseAgent] = {
    agent.name: agent
    for agent in (LabAnalysisAgent(), MedicationAgent(), TimelineAgent(), LiteratureAgent(),
                  RiskAssessmentAgent(), ClinicalTrialAgent(), CarePlanningAgent())
}

_INTENT_KEYWORDS: dict[str, tuple[str, ...]] = {
    "medication": ("medication", "medicine", "drug", "interaction", "pill", "prescri", "dose", "taking"),
    "timeline": ("changed", "since", "timeline", "history", "when did", "mri", "ct scan",
                 "x-ray", "xray", "imaging", "scan", "summarize my"),
    "risk": ("risk", "long-term", "long term", "future", "worried", "chances", "likelihood"),
    "trials": ("trial", "clinical stud", "enroll", "research stud"),
    "care_planning": ("question", "ask my", "appointment", "screening", "checkup",
                      "check-up", "cardiologist", "doctor visit", "prepare"),
    "literature": ("research", "evidence", "literature", "studies", "papers", "pubmed"),
    "lab_analysis": ("lab", "blood test", "result", "abnormal", "level", "value", "range",
                     "high", "low", "explain my"),
}


def route_intents(query: str) -> list[str]:
    """Deterministic intent routing. Returns 1–3 agent names."""
    q = query.lower()
    scores: dict[str, int] = {}
    for agent_name, keywords in _INTENT_KEYWORDS.items():
        scores[agent_name] = sum(1 for kw in keywords if kw in q)
    if analytes_in_query(query):
        scores["lab_analysis"] = scores.get("lab_analysis", 0) + 2
    selected = [name for name, score in sorted(scores.items(), key=lambda kv: -kv[1]) if score > 0][:3]
    if not selected:
        selected = ["lab_analysis", "timeline"]  # general question → summarize the data
    return selected


class ChatState(TypedDict, total=False):
    ctx: AgentContext
    intents: list[str]
    results: list[AgentResult]
    answer: str
    citations: list[Citation]


async def _router_node(state: ChatState) -> ChatState:
    return {"intents": route_intents(state["ctx"].query)}


async def _run_agents_node(state: ChatState) -> ChatState:
    results: list[AgentResult] = []
    for name in state["intents"]:
        agent = AGENTS[name]
        try:
            results.append(await agent.run(state["ctx"]))
        except Exception:
            logger.exception("Agent %s failed", name)
            results.append(AgentResult(name, agent.title, "This agent hit an error and was skipped."))
    return {"results": results}


def _dedupe_citations(results: list[AgentResult]) -> list[Citation]:
    seen: set[str] = set()
    citations: list[Citation] = []
    for result in results:
        for c in result.citations:
            if c.url not in seen:
                seen.add(c.url)
                citations.append(c)
    return citations[:8]


async def _synthesizer_node(state: ChatState) -> ChatState:
    ctx = state["ctx"]
    results = state["results"]
    citations = _dedupe_citations(results)

    citation_list = "\n".join(
        f"[{i}] {c.title} — {c.source} ({c.url})" for i, c in enumerate(citations, 1)
    ) or "(no external sources retrieved)"

    evidence_summary = "\n\n".join(f"### {r.title}\n{r.content}" for r in results)

    snap = ctx.snapshot
    profile = (f"Patient: {snap.patient.name}, age {snap.age or 'unknown'}, sex {snap.patient.sex}. "
               f"{len(snap.labs)} lab results, {len(snap.active_medications)} active medications, "
               f"{len(snap.documents)} documents on file.")

    prompt = f"""{profile}

User question: {ctx.query}

Specialized agents analyzed the patient's actual records and produced the
findings below. Write a clear, warm answer to the user's question using ONLY
these findings and sources. Attach [n] citation markers to medical claims.
State uncertainty explicitly. Do not diagnose. Keep it under 300 words.

Available sources:
{citation_list}

=== EVIDENCE SUMMARY ===
{evidence_summary}"""

    raw = await get_llm().complete(SAFETY_SYSTEM_PROMPT, prompt)
    return {"answer": apply_guardrails(raw), "citations": citations}


def _build_graph():
    graph = StateGraph(ChatState)
    graph.add_node("router", _router_node)
    graph.add_node("run_agents", _run_agents_node)
    graph.add_node("synthesizer", _synthesizer_node)
    graph.add_edge(START, "router")
    graph.add_edge("router", "run_agents")
    graph.add_edge("run_agents", "synthesizer")
    graph.add_edge("synthesizer", END)
    return graph.compile()


_graph = _build_graph()


async def answer_question(ctx: AgentContext) -> dict:
    """Run the full pipeline. Returns answer, citations, and the agent trace."""
    final: ChatState = await _graph.ainvoke({"ctx": ctx})
    return {
        "answer": final["answer"],
        "citations": [c.model_dump() for c in final["citations"]],
        "agent_trace": [
            {"agent": r.agent, "title": r.title, "summary": r.content[:400], "data": r.data}
            for r in final["results"]
        ],
    }

"""Chat with your health data — sessions and messages through the orchestrator."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from sqlalchemy import select

from app.agents.base import AgentContext, build_snapshot
from app.agents.orchestrator import answer_question
from app.api.deps import DB, OwnedPatient
from app.core.audit import audit
from app.core.ratelimit import rate_limit
from app.db.models import ChatMessage, ChatSession
from app.rag.retriever import Retriever
from app.schemas import ChatMessageOut, ChatSessionOut, SendMessageRequest

router = APIRouter(prefix="/patients/{patient_id}/chat", tags=["chat"])


@router.get("/sessions", response_model=list[ChatSessionOut])
async def list_sessions(patient: OwnedPatient, db: DB) -> list[ChatSessionOut]:
    sessions = (await db.execute(
        select(ChatSession).where(ChatSession.patient_id == patient.id)
        .order_by(ChatSession.created_at.desc())
    )).scalars().all()
    return [ChatSessionOut.model_validate(s) for s in sessions]


@router.post("/sessions", response_model=ChatSessionOut, status_code=201)
async def create_session(patient: OwnedPatient, db: DB) -> ChatSessionOut:
    session = ChatSession(patient_id=patient.id)
    db.add(session)
    await db.commit()
    return ChatSessionOut.model_validate(session)


@router.get("/sessions/{session_id}/messages", response_model=list[ChatMessageOut])
async def list_messages(session_id: str, patient: OwnedPatient, db: DB) -> list[ChatMessageOut]:
    session = await _get_session(session_id, patient.id, db)
    messages = (await db.execute(
        select(ChatMessage).where(ChatMessage.session_id == session.id).order_by(ChatMessage.created_at)
    )).scalars().all()
    return [ChatMessageOut.model_validate(m) for m in messages]


@router.post("/sessions/{session_id}/messages", response_model=list[ChatMessageOut],
             dependencies=[rate_limit("chat", 20, 60)])
async def send_message(session_id: str, body: SendMessageRequest,
                       patient: OwnedPatient, db: DB) -> list[ChatMessageOut]:
    """Store the user message, run the agent pipeline, store + return both."""
    session = await _get_session(session_id, patient.id, db)

    user_msg = ChatMessage(session_id=session.id, role="user", content=body.content)
    db.add(user_msg)
    if session.title == "New conversation":
        session.title = body.content[:60]

    snapshot = await build_snapshot(db, patient)
    ctx = AgentContext(query=body.content, snapshot=snapshot, retriever=Retriever(patient.id))
    result = await answer_question(ctx)

    assistant_msg = ChatMessage(
        session_id=session.id, role="assistant", content=result["answer"],
        citations=result["citations"], agent_trace=result["agent_trace"],
    )
    db.add(assistant_msg)
    audit(db, patient.user_id, "chat_message", "chat_session", session.id)
    await db.commit()
    return [ChatMessageOut.model_validate(user_msg), ChatMessageOut.model_validate(assistant_msg)]


async def _get_session(session_id: str, patient_id: str, db) -> ChatSession:
    session = (await db.execute(select(ChatSession).where(
        ChatSession.id == session_id, ChatSession.patient_id == patient_id
    ))).scalar_one_or_none()
    if session is None:
        raise HTTPException(404, "Chat session not found")
    return session

"""PrecisionOS API entry point."""
from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import select

from app.api.routes import (account, auth, chat, dashboard, documents,
                            insights, labs, medications, patients)
from app.core.config import assert_production_safe, get_settings
from app.db.session import SessionLocal, init_db
from app.rag.knowledge import ensure_knowledge_indexed

logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
logger = logging.getLogger(__name__)


async def _recover_stuck_documents() -> None:
    """Re-queue documents whose processing was interrupted by a restart."""
    from app.db.models import Document
    from app.services.document_processor import process_document

    async with SessionLocal() as db:
        stuck = (await db.execute(
            select(Document).where(Document.status.in_(("pending", "processing")))
        )).scalars().all()
        for doc in stuck:
            doc.status = "pending"
        await db.commit()
        doc_ids = [d.id for d in stuck]
    for doc_id in doc_ids:
        logger.info("Re-queuing interrupted document %s", doc_id)
        asyncio.create_task(process_document(doc_id))


@asynccontextmanager
async def lifespan(app: FastAPI):
    assert_production_safe(get_settings())
    await init_db()
    await ensure_knowledge_indexed()
    await _recover_stuck_documents()
    yield


app = FastAPI(
    title="PrecisionOS API",
    version="0.1.0",
    description="AI-powered operating system for personalized medicine. "
                "Educational tool — not a medical device; no diagnoses.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for module in (auth, account, patients, documents, labs, medications, insights, chat, dashboard):
    app.include_router(module.router)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Never leak stack traces or internals to clients."""
    logger.exception("Unhandled error on %s %s", request.method, request.url.path)
    return JSONResponse(status_code=500, content={"detail": "Internal server error"})


@app.get("/health", tags=["meta"])
async def health() -> dict:
    from app.services.llm import get_llm

    return {"status": "ok", "llm_provider": get_llm().name}

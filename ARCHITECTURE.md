# PrecisionOS — Architecture

## System overview

```
┌────────────────────────────────────────────────────────────────────┐
│  Next.js 14 (TypeScript, Tailwind, Recharts)          :3000        │
│  dashboard · lab trends · chat · timeline · docs · meds · trials   │
└────────────────────────────┬───────────────────────────────────────┘
                             │ JSON / JWT bearer
┌────────────────────────────▼───────────────────────────────────────┐
│  FastAPI backend                                       :8000       │
│                                                                    │
│  API layer (routes/)  ── auth · patients · documents · labs ·      │
│                          medications · insights · chat · dashboard │
│         │                                                          │
│  ┌──────▼──────────────────────────────────────────────────────┐   │
│  │ Agent orchestrator (LangGraph)                              │   │
│  │   router → run_agents → synthesizer (+ safety guardrails)   │   │
│  │                                                             │   │
│  │  LabAnalysis · Medication · Timeline · Literature ·         │   │
│  │  Risk · ClinicalTrial · CarePlanning                        │   │
│  └──────┬───────────────────────────────┬──────────────────────┘   │
│         │                               │                          │
│  ┌──────▼─────────┐            ┌────────▼────────────────────┐     │
│  │ RAG retriever  │            │ Deterministic services      │     │
│  │ curated        │            │ reference_ranges · trends · │     │
│  │ guidelines +   │            │ interactions · parsers ·    │     │
│  │ patient docs + │            │ document_processor          │     │
│  │ live PubMed    │            └─────────────────────────────┘     │
│  └──────┬─────────┘                                                │
│         │ embeddings (OpenAI or feature-hash fallback)             │
│  ┌──────▼──────────┐   ┌──────────────┐   ┌────────────────────┐   │
│  │ Vector store    │   │ SQLAlchemy   │   │ File storage       │   │
│  │ (numpy local →  │   │ (SQLite dev →│   │ (local dir →       │   │
│  │  pgvector prod) │   │  Postgres)   │   │  S3/Supabase prod) │   │
│  └─────────────────┘   └──────────────┘   └────────────────────┘   │
│                                                                    │
│  External: Anthropic/OpenAI · PubMed E-utilities ·                 │
│            ClinicalTrials.gov v2 · (all fail-soft)                 │
└────────────────────────────────────────────────────────────────────┘
```

## Core design decisions

### 1. Facts are deterministic; the LLM only writes prose
Agents compute findings (abnormal labs, trends, interactions, risk signals)
from structured data with plain Python — no model in the loop. The LLM sees
those findings plus retrieved sources and is instructed to write **only** from
them, attaching `[n]` citation markers. With no API key, the `MockProvider`
returns the structured evidence verbatim, so the entire product (and its
tests) runs offline. This is the anti-hallucination architecture: language
may vary, facts may not.

### 2. Safety as a choke point, not a convention
`app/core/safety.py` owns the safety contract: one shared system prompt
(never diagnose, quantify uncertainty, cite or abstain), a regex pass that
softens diagnosis-shaped phrasing, and a disclaimer appended to every
outbound answer. Agents cannot bypass it because the orchestrator's
synthesizer is the only exit path for chat text.

### 3. Zero-setup dev, production-shaped seams
Every infrastructure dependency has a local default and a documented
production swap, behind an interface that doesn't change:

| Concern       | Local default              | Production                     |
|---------------|----------------------------|--------------------------------|
| Database      | SQLite (aiosqlite)         | PostgreSQL (asyncpg), Alembic  |
| Vector search | numpy cosine, on disk      | pgvector / Pinecone            |
| Embeddings    | feature hashing            | text-embedding-3-small         |
| LLM           | deterministic mock         | Claude (preferred) / GPT       |
| File storage  | `./storage` dir            | S3 / Supabase Storage          |
| Auth          | first-party JWT (pbkdf2)   | Clerk / Auth.js + MFA          |
| Drug data     | curated FDA-cited table    | RxNorm / First Databank        |
| OCR           | pypdf text layer           | Textract / Azure Doc Intel     |

### 4. Multi-tenancy by ownership check
All patient-scoped routes resolve through one dependency
(`get_owned_patient`) that 404s unless the row belongs to the caller.
Vector corpora are partitioned per patient (`patient_{id}`), so retrieval
can never leak across profiles.

### 5. Ingestion is a fail-soft pipeline
`document_processor.py` runs as a background task:
store → extract text → classify → parse labs/meds → timeline event →
chunk + embed → summarize → auto-insight. Any stage failing degrades the
document to "stored + indexed" rather than failing the upload.

## Chat request lifecycle

1. `POST /patients/{id}/chat/sessions/{sid}/messages`
2. `build_snapshot` loads labs, meds, events, documents (4 queries).
3. LangGraph `router` picks 1–3 agents by intent rules (testable, free).
4. Each agent computes findings and asks the `Retriever` for evidence
   (curated guidelines → patient chunks → live PubMed, deduplicated).
5. `synthesizer` numbers citations, prompts the LLM under the safety
   system prompt, then `apply_guardrails` post-processes.
6. Response persists with `citations` + `agent_trace` JSON — the UI renders
   sources and a "which agents ran and why" disclosure panel.

## Security & compliance posture (MVP → production)

Already in place: JWT auth, per-user data isolation, ownership checks on
every route, upload type/size validation, filename sanitization, no PHI in
logs, CORS allowlist.

Before real patient data (HIPAA path): BAA-covered hosting, encryption at
rest, field-level encryption for PHI, audit logging of every data access,
session revocation, MFA, data-retention/deletion workflows, pen testing,
and a formal determination of whether features cross from "educational"
into SaMD (software as a medical device) territory.

## Testing

- `backend/tests/test_core.py` covers the deterministic core: lab parsing,
  flagging with one-sided ranges, doc-type detection, interaction
  normalization, intent routing, and safety guardrails.
- The mock LLM makes the full chat path assertable in CI without keys.
- Next step: API-level tests with `httpx.AsyncClient` + a seeded SQLite
  fixture, and Playwright smoke tests for the five key screens.

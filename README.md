# PrecisionOS

**An AI-powered operating system for personalized medicine.**

Not a chatbot — a workspace where specialized AI agents continuously analyze a
patient's health data over time: labs become trends, documents become searchable
context, medications get interaction-checked, and every AI statement carries a
citation to PubMed, FDA labeling, NIH resources, or professional guidelines.

> ⚕️ PrecisionOS is an educational tool, **not a medical device**. It never
> diagnoses, always states uncertainty, and tells users to consult licensed
> healthcare professionals. See [Safety design](#safety-design).

## Quick start (zero keys required)

```bash
# 1. Backend — http://localhost:8000 (docs at /docs)
cd backend
python -m venv .venv && .venv/Scripts/activate     # Windows (use bin/activate on macOS/Linux)
pip install -r requirements.txt
python -m app.db.seed                              # demo account + 18 months of data
uvicorn app.main:app --reload

# 2. Frontend — http://localhost:3000
cd frontend
npm install
npm run dev
```

Sign in with the pre-filled demo account — **demo@precision-os.dev / demo1234** —
to explore Sarah Chen's workspace: declining ferritin, an HbA1c creeping into the
prediabetes range, a medication interaction, trial matches, and a full timeline.

Everything runs offline by default (SQLite, local vector store, deterministic
mock LLM). To enable conversational synthesis, pick **any one** of these in
`backend/.env`:

```bash
# Option A — 100% free & private: local LLM via Ollama (ollama.com)
#   after: ollama pull llama3.1:8b
OPENAI_BASE_URL=http://localhost:11434/v1
OPENAI_MODEL=llama3.1:8b

# Option B — free hosted tier: Groq (console.groq.com)
OPENAI_API_KEY=gsk_...
OPENAI_BASE_URL=https://api.groq.com/openai/v1
OPENAI_MODEL=llama-3.3-70b-versatile

# Option C — best quality: Claude
ANTHROPIC_API_KEY=sk-ant-...
```

Because agents compute all medical facts deterministically, the choice of LLM
only affects prose quality — claims and citations are identical on every
provider, including mock mode. Or `docker compose up` for the full
Postgres-backed stack.

## What's inside

| Area | Features |
|---|---|
| **Accounts & profiles** | JWT auth, multiple patient profiles per account, strict per-user data isolation |
| **Document ingestion** | Upload lab PDFs, imaging reports, doctor's notes, med lists, VCF/genetic reports, wearable CSVs → automatic text extraction, classification, structured lab/med parsing, timeline events, RAG indexing, AI summaries |
| **7 AI agents** | Lab Analysis · Medication · Timeline · Literature · Risk Assessment · Clinical Trials · Care Planning — orchestrated by LangGraph (route → analyze → synthesize) |
| **Chat with your data** | "What changed since my last blood test?", "Which medications affect my kidneys?" — grounded answers with numbered citations and a visible per-message agent trace |
| **RAG** | Curated USPSTF/ADA/ACC-AHA/NIH/FDA guideline base + the patient's own documents + **live PubMed search** (NCBI E-utilities), deduplicated into every answer |
| **Live integrations** | PubMed and ClinicalTrials.gov v2 — both keyless and fail-soft |
| **Dashboard** | Abnormal-lab count, key trends with sparklines, recent insights, pending follow-ups, trial matches, recent events |
| **Visualizations** | Interactive lab charts with reference-range bands and flag-colored points, sparklines, filterable timeline — colors CVD-validated for the dark surface |

## Safety design

Three layers, enforced in code (`backend/app/core/safety.py`):

1. **Deterministic facts.** Agents compute findings from structured data with
   plain Python. The LLM only converts findings + retrieved sources into prose —
   with no API key the facts are shown directly, so claims never depend on model
   memory.
2. **One safety contract.** A shared system prompt (never diagnose, quantify
   uncertainty, cite or abstain) plus a post-processing pass that softens
   diagnosis-shaped language and appends the consult-a-clinician disclaimer to
   every answer. The synthesizer is the only exit path for chat text.
3. **Citations or silence.** The retriever guarantees authoritative sources are
   available offline (curated guideline corpus) and prefers live PubMed when
   reachable; the UI renders sources on every insight, interaction, and message.

## Hardening already in place

- **Auth & abuse:** JWT auth, per-user data isolation on every route, sliding-window
  rate limits (login 10/5min, register 5/hr, chat 20/min, uploads 60/hr), per-patient
  storage quota, upload type/size validation, filename sanitization.
- **Boot guard:** with `ENVIRONMENT=production` the app refuses to start with a dev
  JWT secret, SQLite, or wildcard CORS.
- **Audit trail:** every login, registration, upload, chat message, patient
  create/delete, and export writes an `audit_logs` row.
- **Data rights:** `GET /account/export` (full JSON export) and `DELETE /account` —
  deletion purges every row, uploaded file, and vector index entry (also used by
  patient delete).
- **Crash recovery:** documents stuck mid-processing are automatically re-queued on
  startup.
- **Prompt-injection defense:** document/source text is declared as data-not-
  instructions in the safety system prompt; LLM-extracted lab values are validated
  against the analyte dictionary (known analyte, numeric, plausible bounds) before
  any database write.
- **Error hygiene:** security headers, generic 500s (no stack traces to clients),
  fail-soft external calls.

Still deliberately out of scope for the MVP (see roadmap): managed auth with MFA
(Clerk), Alembic migrations, S3 storage, a real task queue, and BAA/HIPAA hosting.

## Repository layout

```
backend/
  app/
    api/routes/     auth · patients · documents · labs · medications ·
                    insights · chat · dashboard
    agents/         base + 7 agents + LangGraph orchestrator
    rag/            embeddings · vector store · PubMed client · curated
                    knowledge · unified retriever
    services/       llm providers · document pipeline · parsers ·
                    reference ranges · trends · drug interactions
    core/           config · security (JWT) · safety guardrails
    db/             models · session · demo seed
  tests/            deterministic-core unit tests (pytest)
frontend/
  src/app/          login · register · patients · /p/[id]/{overview,labs,
                    chat,timeline,documents,medications,risks,trials}
  src/components/   ui kit · charts · shell · cards · chat · upload
ARCHITECTURE.md     system design, decisions, production swap table
docker-compose.yml  Postgres(pgvector) + backend + frontend
```

## Testing

```bash
cd backend && .venv/Scripts/python -m pytest tests -q   # 7 tests: parsing, flagging,
                                                        # routing, interactions, guardrails
cd frontend && npm run typecheck && npm run build
```

## Roadmap — where this goes next

Realistic for a solo developer, ordered by demo-impact-per-effort:

1. **Streaming chat (SSE)** — token streaming with progressive agent-trace
   updates; the infrastructure (per-message traces) already exists.
2. **Wearable analytics** — parse Apple Health/Fitbit CSVs into a vitals module
   (resting HR, sleep, steps) and correlate with lab trends ("HbA1c rose as
   average steps fell").
3. **Genetic report module** — parse consumer VCFs against a small curated
   pharmacogenomics set (CYP2C19/clopidogrel, SLCO1B1/statins) with CPIC
   citations — a natural extension of the Medication Agent.
4. **Proactive monitoring** — a scheduled job that re-runs Risk + Lab agents on
   new data and emails a weekly digest ("2 new insights for Sarah").
5. **Clinician share links** — read-only, expiring share of a visit-prep pack
   (trends + questions + med list) as PDF.
6. **LLM-assisted extraction fallback** — when regex parsing yields nothing,
   ask the LLM for JSON-schema-validated lab values, checked against the
   analyte dictionary before insert (design already documented in `parsers.py`).
7. **Evaluation harness** — a golden set of question→expected-citation pairs
   run in CI to catch grounding regressions; the mock provider makes this cheap.
8. **Real auth & compliance hardening** — Clerk + MFA, audit logging,
   field-level PHI encryption (the HIPAA path is mapped in ARCHITECTURE.md).

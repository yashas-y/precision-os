"""Live PubMed search via NCBI E-utilities (no API key required).

Rate limits: 3 req/s without a key — fine for interactive chat. Results are
cached in-process for the session. Failures degrade to an empty list so chat
never breaks when offline; the curated knowledge base still supplies citations.
"""
from __future__ import annotations

import logging

import httpx

from app.schemas import Citation

logger = logging.getLogger(__name__)

_BASE = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
_cache: dict[str, list[Citation]] = {}


async def search_pubmed(query: str, max_results: int = 3) -> list[Citation]:
    """Search PubMed and return citations (title, journal/year, URL, snippet)."""
    key = f"{query}::{max_results}"
    if key in _cache:
        return _cache[key]
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            search = await client.get(f"{_BASE}/esearch.fcgi", params={
                "db": "pubmed", "term": query, "retmax": max_results,
                "retmode": "json", "sort": "relevance",
            })
            ids = search.json().get("esearchresult", {}).get("idlist", [])
            if not ids:
                _cache[key] = []
                return []
            summary = await client.get(f"{_BASE}/esummary.fcgi", params={
                "db": "pubmed", "id": ",".join(ids), "retmode": "json",
            })
            docs = summary.json().get("result", {})
            citations = []
            for pmid in ids:
                doc = docs.get(pmid)
                if not doc:
                    continue
                journal = doc.get("fulljournalname") or doc.get("source", "")
                year = (doc.get("pubdate") or "").split(" ")[0]
                citations.append(Citation(
                    title=doc.get("title", "Untitled").rstrip("."),
                    source=f"PubMed — {journal} ({year})".strip(),
                    url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
                ))
            _cache[key] = citations
            return citations
    except Exception as exc:
        logger.info("PubMed unavailable (%s); falling back to curated sources", exc)
        _cache[key] = []
        return []

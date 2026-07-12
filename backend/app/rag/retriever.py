"""Unified retriever: curated guidelines + patient documents + live PubMed.

Every agent asks this one class for evidence; it returns deduplicated
Citations plus supporting snippets. This is the RAG contract that guarantees
"every medical statement carries a citation".
"""
from __future__ import annotations

from dataclasses import dataclass, field

from app.rag.pubmed import search_pubmed
from app.rag.store import get_store
from app.schemas import Citation


@dataclass
class Evidence:
    citations: list[Citation] = field(default_factory=list)
    snippets: list[str] = field(default_factory=list)


class Retriever:
    def __init__(self, patient_id: str) -> None:
        self._patient_id = patient_id

    async def retrieve(self, query: str, use_pubmed: bool = True, k: int = 4) -> Evidence:
        evidence = Evidence()
        seen_urls: set[str] = set()

        # 1. Curated guideline knowledge (always available, offline-safe)
        for hit in await get_store("knowledge").search(query, k=k):
            url = hit.meta.get("url", "")
            if url in seen_urls:
                continue
            seen_urls.add(url)
            evidence.citations.append(Citation(
                title=hit.meta.get("title", "Clinical guideline"),
                source=hit.meta.get("source", "Guideline"),
                url=url,
                snippet=hit.text[:300],
            ))
            evidence.snippets.append(hit.text)

        # 2. Patient's own document chunks (grounding in their records)
        for hit in await get_store(f"patient_{self._patient_id}").search(query, k=3):
            evidence.snippets.append(f"[From {hit.meta.get('filename', 'uploaded document')}]: {hit.text}")

        # 3. Live biomedical literature
        if use_pubmed:
            for citation in await search_pubmed(query, max_results=2):
                if citation.url not in seen_urls:
                    seen_urls.add(citation.url)
                    evidence.citations.append(citation)

        return evidence

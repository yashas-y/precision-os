"""Local vector store: numpy cosine search persisted to disk, one corpus per
patient plus a shared `knowledge` corpus for guidelines.

Deliberately simple — the interface (`add`, `search`) is what matters; the
production implementation swaps in pgvector (`vector` column + `<=>` operator)
or Pinecone without touching callers.
"""
from __future__ import annotations

import json
import threading
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from app.core.config import get_settings
from app.rag.embeddings import DIM, embed_texts


@dataclass
class SearchHit:
    text: str
    score: float
    meta: dict


class VectorStore:
    def __init__(self, corpus: str) -> None:
        self._corpus = corpus
        self._dir = get_settings().vector_path
        self._lock = threading.Lock()
        self._vectors, self._records = self._load()

    def _paths(self) -> tuple[Path, Path]:
        return self._dir / f"{self._corpus}.npy", self._dir / f"{self._corpus}.json"

    def _load(self) -> tuple[np.ndarray, list[dict]]:
        npy, meta = self._paths()
        if npy.exists() and meta.exists():
            try:
                return np.load(npy), json.loads(meta.read_text(encoding="utf-8"))
            except Exception:
                pass
        return np.zeros((0, DIM), dtype=np.float32), []

    def _save(self) -> None:
        npy, meta = self._paths()
        np.save(npy, self._vectors)
        meta.write_text(json.dumps(self._records), encoding="utf-8")

    async def add(self, texts: list[str], metas: list[dict]) -> None:
        if not texts:
            return
        vectors = await embed_texts(texts)
        with self._lock:
            self._vectors = np.vstack([self._vectors, vectors])
            self._records.extend({"text": t, "meta": m} for t, m in zip(texts, metas))
            self._save()

    async def search(self, query: str, k: int = 5, min_score: float = 0.05) -> list[SearchHit]:
        if len(self._records) == 0:
            return []
        query_vec = (await embed_texts([query]))[0]
        scores = self._vectors @ query_vec
        top = np.argsort(-scores)[:k]
        return [
            SearchHit(text=self._records[i]["text"], score=float(scores[i]), meta=self._records[i]["meta"])
            for i in top
            if float(scores[i]) >= min_score
        ]


_stores: dict[str, VectorStore] = {}
_stores_lock = threading.Lock()


def get_store(corpus: str) -> VectorStore:
    with _stores_lock:
        if corpus not in _stores:
            _stores[corpus] = VectorStore(corpus)
        return _stores[corpus]


def drop_corpus(corpus: str) -> None:
    """Delete a corpus from memory and disk (used when purging patient data)."""
    with _stores_lock:
        store = _stores.pop(corpus, None) or VectorStore(corpus)
        for path in store._paths():
            path.unlink(missing_ok=True)

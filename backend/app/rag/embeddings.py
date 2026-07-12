"""Text embeddings with graceful degradation.

- OpenAI `text-embedding-3-small` when OPENAI_API_KEY is set.
- Otherwise a deterministic feature-hashing embedding (bag-of-tokens hashed
  into 512 dims). Not semantically deep, but stable, fast, key-free, and good
  enough for retrieving guideline snippets by keyword overlap — which keeps
  the whole RAG path exercisable in demos and tests.

Production path: pgvector + a dedicated embedding model (see ARCHITECTURE.md).
"""
from __future__ import annotations

import hashlib
import math
import re

import numpy as np

from app.core.config import get_settings

DIM = 512
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _hash_embed(text: str) -> np.ndarray:
    vec = np.zeros(DIM, dtype=np.float32)
    for token in _TOKEN_RE.findall(text.lower()):
        h = int.from_bytes(hashlib.md5(token.encode()).digest()[:8], "little")
        idx = h % DIM
        sign = 1.0 if (h >> 63) & 1 else -1.0
        vec[idx] += sign
    norm = float(np.linalg.norm(vec))
    return vec / norm if norm > 0 else vec


async def embed_texts(texts: list[str]) -> np.ndarray:
    """Return an (n, dim) float32 matrix of unit-normalized embeddings."""
    settings = get_settings()
    if settings.openai_api_key:
        try:
            from openai import AsyncOpenAI

            client = AsyncOpenAI(api_key=settings.openai_api_key)
            response = await client.embeddings.create(
                model="text-embedding-3-small", input=texts, dimensions=DIM
            )
            matrix = np.array([d.embedding for d in response.data], dtype=np.float32)
            norms = np.linalg.norm(matrix, axis=1, keepdims=True)
            return matrix / np.where(norms == 0, 1, norms)
        except Exception:  # network/key failure -> degrade, don't break chat
            pass
    return np.stack([_hash_embed(t) for t in texts])


def chunk_text(text: str, max_chars: int = 1200, overlap: int = 150) -> list[str]:
    """Split extracted document text into overlapping chunks on sentence-ish
    boundaries for indexing."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= max_chars:
        return [text] if text else []
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + max_chars, len(text))
        if end < len(text):
            period = text.rfind(". ", start + max_chars // 2, end)
            if period != -1:
                end = period + 1
        chunks.append(text[start:end].strip())
        start = max(end - overlap, start + 1)
    return [c for c in chunks if c]

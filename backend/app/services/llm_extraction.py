"""LLM-based lab extraction fallback.

When regex parsing finds nothing in a lab report (unusual layout, OCR'd
text), ask the LLM for structured values — but never trust it blindly:
every candidate is validated against the canonical analyte dictionary
(known analyte, numeric value, physiologically plausible bounds) before it
can touch the database. Inactive under the mock provider, so offline
behavior is unchanged.
"""
from __future__ import annotations

import json
import logging
import re

from app.services.parsers import ParsedLab
from app.services.reference_ranges import ALIAS_INDEX, ANALYTES, flag_value

logger = logging.getLogger(__name__)

_PROMPT = """Extract laboratory test results from the following clinical document text.
Respond with ONLY a JSON array, no prose. Each element: {{"name": "<test name as written>", "value": <number>, "unit": "<unit or empty string>"}}.
Include only tests with an explicit numeric result in the text. Do not infer or estimate values.

DOCUMENT TEXT:
{text}"""

# Sanity bounds: no real lab value we track exceeds this.
_MAX_PLAUSIBLE = 100_000.0


def validate_candidates(raw_items: object) -> list[ParsedLab]:
    """Filter LLM output down to known analytes with plausible numeric values."""
    if not isinstance(raw_items, list):
        return []
    results: list[ParsedLab] = []
    seen: set[str] = set()
    for item in raw_items:
        if not isinstance(item, dict):
            continue
        name = str(item.get("name", "")).strip().lower()
        key = ALIAS_INDEX.get(name)
        if key is None:  # try substring match against aliases
            key = next((k for alias, k in ALIAS_INDEX.items() if alias in name), None)
        if key is None or key in seen:
            continue
        try:
            value = float(item.get("value"))  # type: ignore[arg-type]
        except (TypeError, ValueError):
            continue
        if not (0 <= value < _MAX_PLAUSIBLE):
            continue
        spec = ANALYTES[key]
        seen.add(key)
        results.append(ParsedLab(
            analyte=key, value=value,
            unit=str(item.get("unit") or spec.unit)[:30],
            ref_low=spec.ref_low, ref_high=spec.ref_high,
            flag=flag_value(spec, value),
        ))
    return results


async def llm_extract_labs(text: str) -> list[ParsedLab]:
    """Ask the configured LLM for lab values; returns [] under the mock provider."""
    from app.services.llm import get_llm

    llm = get_llm()
    if llm.name == "mock" or not text.strip():
        return []
    try:
        raw = await llm.complete(
            "You extract structured data from clinical documents. Output only valid JSON.",
            _PROMPT.format(text=text[:8000]), max_tokens=1500)
        match = re.search(r"\[.*\]", raw, re.DOTALL)
        if not match:
            return []
        return validate_candidates(json.loads(match.group(0)))
    except Exception:
        logger.exception("LLM lab extraction failed; continuing without it")
        return []

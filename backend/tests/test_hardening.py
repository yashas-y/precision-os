"""Tests for the hardening layer: rate limiting, LLM-output validation,
production config guard."""
from __future__ import annotations

import pytest

from app.core import ratelimit
from app.core.config import Settings, assert_production_safe
from app.services.llm_extraction import validate_candidates


def test_rate_limiter_blocks_after_limit_and_recovers():
    key = "test:1.2.3.4"
    ratelimit._WINDOWS.pop(key, None)
    assert all(ratelimit.check(key, limit=3, window_seconds=60, now=100.0 + i) for i in range(3))
    assert ratelimit.check(key, limit=3, window_seconds=60, now=103.0) is False
    # After the window slides past the old hits, requests flow again.
    assert ratelimit.check(key, limit=3, window_seconds=60, now=161.0) is True


def test_llm_extraction_rejects_garbage_and_keeps_valid():
    candidates = [
        {"name": "Ferritin", "value": 12, "unit": "ng/mL"},          # valid
        {"name": "Ferritin", "value": 30},                            # duplicate analyte → dropped
        {"name": "Midichlorians", "value": 9000},                     # unknown analyte → dropped
        {"name": "ALT", "value": "not-a-number"},                     # non-numeric → dropped
        {"name": "Hemoglobin", "value": -5},                          # implausible → dropped
        {"name": "hemoglobin a1c", "value": 6.2, "unit": "%"},        # alias resolution
        "just a string",                                              # malformed → dropped
    ]
    parsed = {p.analyte: p for p in validate_candidates(candidates)}
    assert set(parsed) == {"ferritin", "hba1c"}
    assert parsed["ferritin"].flag == "low"
    assert parsed["hba1c"].flag == "high"
    assert validate_candidates("not a list") == []


def test_production_guard_rejects_dev_settings():
    # _env_file=None isolates the test from any local backend/.env file.
    unsafe = Settings(_env_file=None, environment="production")  # dev secret + sqlite defaults
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        assert_production_safe(unsafe)
    # Development mode boots with defaults.
    assert_production_safe(Settings(_env_file=None, environment="development"))
    # Properly configured production passes.
    assert_production_safe(Settings(
        _env_file=None,
        environment="production",
        jwt_secret="x" * 48,
        database_url="postgresql+asyncpg://u:p@host/db",
        cors_origins="https://app.example.com",
    ))

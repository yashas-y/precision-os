"""Audit logging — who did what to which data, when.

Every security-relevant action (auth, uploads, chat, deletion, export) gets a
row. This is the seed of the HIPAA-style access trail; production adds
tamper-evidence (append-only store / hash chaining) and log shipping.
"""
from __future__ import annotations

from sqlalchemy.ext.asyncio import AsyncSession

from app.db.models import AuditLog


def audit(db: AsyncSession, user_id: str, action: str,
          target_type: str = "", target_id: str = "", **meta: object) -> None:
    """Queue an audit row on the current transaction (committed by the caller)."""
    db.add(AuditLog(user_id=user_id, action=action, target_type=target_type,
                    target_id=target_id, meta=dict(meta)))

"""Async SQLAlchemy engine/session factory.

SQLite by default for zero-setup dev; Postgres (asyncpg) in production via
DATABASE_URL. Schema is created with `create_all` for the MVP — the migration
path is Alembic once the schema stabilizes (see ARCHITECTURE.md).
"""
from __future__ import annotations

from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from app.core.config import get_settings


class Base(DeclarativeBase):
    pass


engine = create_async_engine(get_settings().database_url, echo=False)
SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def get_db() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session


async def init_db() -> None:
    from app.db import models  # noqa: F401 — register mappings

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

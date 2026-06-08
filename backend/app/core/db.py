from __future__ import annotations

import asyncpg
from fastapi import Request
from .settings import Settings

_pool: asyncpg.Pool | None = None


async def connect_db(settings: Settings) -> None:
    global _pool
    if _pool is None:
        _pool = await asyncpg.create_pool(
            dsn=settings.database_url,
            min_size=1,
            max_size=settings.db_pool_size,
            command_timeout=45,
            server_settings={"application_name": "supportpilot_api"},
        )


async def close_db() -> None:
    global _pool
    if _pool is not None:
        await _pool.close()
        _pool = None


def get_pool() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("Database pool is not initialized")
    return _pool


async def db_pool_dependency(request: Request) -> asyncpg.Pool:
    return get_pool()


def vector_literal(values: list[float]) -> str:
    return "[" + ",".join(f"{float(v):.8f}" for v in values) + "]"

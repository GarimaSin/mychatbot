from __future__ import annotations

from uuid import UUID
import asyncpg
from fastapi import APIRouter, Depends, Request

from app.core.db import db_pool_dependency
from app.core.rate_limit import enforce_rate_limit
from app.core.settings import get_settings
from app.models.schemas import ChatRequest, ChatResponse, HandoffRequest, HandoffResponse
from app.services.rag import generate_answer

router = APIRouter(prefix="/api/v1", tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
async def chat(
    payload: ChatRequest,
    request: Request,
    pool: asyncpg.Pool = Depends(db_pool_dependency),
) -> ChatResponse:
    await enforce_rate_limit(request)
    settings = get_settings()
    org_id = payload.org_id or UUID(settings.default_org_id)

    session_id = await get_or_create_session(
        pool=pool,
        org_id=org_id,
        session_id=payload.session_id,
        customer_id=payload.customer_id,
        customer_email=str(payload.customer_email) if payload.customer_email else None,
    )

    await insert_message(pool, org_id, session_id, "user", payload.message, [], None)
    answer, sources = await generate_answer(pool, org_id, session_id, payload.message)
    assistant_message_id = await insert_message(
        pool,
        org_id,
        session_id,
        "assistant",
        answer.answer,
        [source.model_dump(mode="json") for source in sources],
        answer.confidence,
    )

    if answer.needs_handoff:
        await maybe_create_automatic_handoff(pool, org_id, session_id, payload.customer_email, payload.message)

    return ChatResponse(
        session_id=session_id,
        message_id=assistant_message_id,
        answer=answer.answer,
        confidence=answer.confidence,
        needs_handoff=answer.needs_handoff,
        sources=sources,
    )


async def get_or_create_session(
    pool: asyncpg.Pool,
    org_id: UUID,
    session_id: UUID | None,
    customer_id: str | None,
    customer_email: str | None,
) -> UUID:
    async with pool.acquire() as conn:
        if session_id:
            row = await conn.fetchrow(
                """
                UPDATE chat_sessions
                SET updated_at = now(), customer_email = COALESCE($3, customer_email)
                WHERE id = $1 AND org_id = $2
                RETURNING id
                """,
                session_id,
                org_id,
                customer_email,
            )
            if row:
                return row["id"]

        row = await conn.fetchrow(
            """
            INSERT INTO chat_sessions (org_id, customer_id, customer_email)
            VALUES ($1, $2, $3)
            RETURNING id
            """,
            org_id,
            customer_id,
            customer_email,
        )
        return row["id"]


async def insert_message(
    pool: asyncpg.Pool,
    org_id: UUID,
    session_id: UUID,
    role: str,
    content: str,
    citations: list[dict],
    confidence: float | None,
) -> UUID:
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO messages (org_id, session_id, role, content, citations, confidence)
            VALUES ($1, $2, $3, $4, $5::jsonb, $6)
            RETURNING id
            """,
            org_id,
            session_id,
            role,
            content,
            __import__("json").dumps(citations),
            confidence,
        )
        await conn.execute("UPDATE chat_sessions SET updated_at = now() WHERE id = $1", session_id)
        return row["id"]


async def maybe_create_automatic_handoff(
    pool: asyncpg.Pool,
    org_id: UUID,
    session_id: UUID,
    customer_email,
    latest_question: str,
) -> None:
    async with pool.acquire() as conn:
        existing = await conn.fetchval(
            "SELECT id FROM handoff_tickets WHERE session_id = $1 AND status = 'open' LIMIT 1",
            session_id,
        )
        if existing:
            return
        await conn.execute(
            """
            INSERT INTO handoff_tickets (org_id, session_id, customer_email, summary)
            VALUES ($1, $2, $3, $4)
            """,
            org_id,
            session_id,
            str(customer_email) if customer_email else None,
            f"Automatic handoff suggested. Latest customer question: {latest_question[:500]}",
        )


@router.post("/handoff", response_model=HandoffResponse)
async def create_handoff(
    payload: HandoffRequest,
    pool: asyncpg.Pool = Depends(db_pool_dependency),
) -> HandoffResponse:
    settings = get_settings()
    org_id = payload.org_id or UUID(settings.default_org_id)
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO handoff_tickets (org_id, session_id, customer_email, summary)
            VALUES ($1, $2, $3, $4)
            RETURNING id, status
            """,
            org_id,
            payload.session_id,
            str(payload.customer_email) if payload.customer_email else None,
            payload.summary,
        )
    return HandoffResponse(id=row["id"], status=row["status"])

from __future__ import annotations

from uuid import UUID
import asyncpg
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.db import db_pool_dependency
from app.core.settings import get_settings
from app.models.schemas import FeedbackRequest, FeedbackResponse

router = APIRouter(prefix="/api/v1/feedback", tags=["feedback"])


@router.post("", response_model=FeedbackResponse)
async def create_feedback(
    payload: FeedbackRequest,
    pool: asyncpg.Pool = Depends(db_pool_dependency),
) -> FeedbackResponse:
    settings = get_settings()
    org_id = payload.org_id or UUID(settings.default_org_id)
    async with pool.acquire() as conn:
        message_exists = await conn.fetchval(
            "SELECT EXISTS(SELECT 1 FROM messages WHERE id = $1 AND org_id = $2)",
            payload.message_id,
            org_id,
        )
        if not message_exists:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Message not found")

        row = await conn.fetchrow(
            """
            INSERT INTO feedback (org_id, message_id, rating, comment)
            VALUES ($1, $2, $3, $4)
            RETURNING id
            """,
            org_id,
            payload.message_id,
            payload.rating,
            payload.comment,
        )
    return FeedbackResponse(id=row["id"])

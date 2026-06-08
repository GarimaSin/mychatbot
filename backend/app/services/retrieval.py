from __future__ import annotations

from uuid import UUID
import asyncpg
from pydantic import BaseModel

from app.core.db import vector_literal
from app.core.settings import get_settings
from app.services.openai_service import embed_texts


class RetrievedChunk(BaseModel):
    chunk_id: UUID
    document_id: UUID
    title: str
    chunk_index: int
    content: str
    score: float
    vector_score: float
    text_score: float

    @property
    def preview(self) -> str:
        compact = " ".join(self.content.split())
        return compact[:280] + ("..." if len(compact) > 280 else "")


SEARCH_SQL = """
WITH vector_search AS (
    SELECT
        c.id AS chunk_id,
        c.document_id,
        d.title,
        c.chunk_index,
        c.content,
        GREATEST(0, 1 - (c.embedding <=> $2::vector)) AS vector_score,
        0::double precision AS text_score
    FROM document_chunks c
    JOIN documents d ON d.id = c.document_id
    WHERE c.org_id = $1
    ORDER BY c.embedding <=> $2::vector
    LIMIT $4
), text_search AS (
    SELECT
        c.id AS chunk_id,
        c.document_id,
        d.title,
        c.chunk_index,
        c.content,
        0::double precision AS vector_score,
        ts_rank_cd(c.tsv, plainto_tsquery('english', $3))::double precision AS text_score
    FROM document_chunks c
    JOIN documents d ON d.id = c.document_id
    WHERE c.org_id = $1
      AND c.tsv @@ plainto_tsquery('english', $3)
    ORDER BY text_score DESC
    LIMIT $5
), merged AS (
    SELECT * FROM vector_search
    UNION ALL
    SELECT * FROM text_search
)
SELECT
    chunk_id,
    document_id,
    title,
    chunk_index,
    content,
    MAX(vector_score) AS vector_score,
    MAX(text_score) AS text_score,
    (0.78 * MAX(vector_score) + 0.22 * LEAST(1, MAX(text_score))) AS score
FROM merged
GROUP BY chunk_id, document_id, title, chunk_index, content
ORDER BY score DESC
LIMIT $6;
"""


async def retrieve_chunks(pool: asyncpg.Pool, org_id: UUID, question: str) -> list[RetrievedChunk]:
    settings = get_settings()
    query_embedding = (await embed_texts([question]))[0]
    vec = vector_literal(query_embedding)
    vector_limit = max(settings.retrieve_top_k * 3, 20)
    text_limit = max(settings.retrieve_top_k * 2, 10)

    async with pool.acquire() as conn:
        rows = await conn.fetch(
            SEARCH_SQL,
            org_id,
            vec,
            question,
            vector_limit,
            text_limit,
            settings.retrieve_top_k,
        )

    return [
        RetrievedChunk(
            chunk_id=row["chunk_id"],
            document_id=row["document_id"],
            title=row["title"],
            chunk_index=row["chunk_index"],
            content=row["content"],
            vector_score=float(row["vector_score"] or 0),
            text_score=float(row["text_score"] or 0),
            score=float(row["score"] or 0),
        )
        for row in rows
    ]

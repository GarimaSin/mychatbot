from __future__ import annotations

from uuid import UUID
import asyncpg

from app.core.settings import get_settings
from app.models.schemas import CitationSource
from app.services.openai_service import SupportAnswer, create_support_answer
from app.services.retrieval import RetrievedChunk, retrieve_chunks

SYSTEM_PROMPT = """
You are SupportPilot AI, a highly accurate customer support assistant.

Rules:
- Answer only from the provided knowledge context.
- Never invent policy, pricing, refunds, legal promises, shipping dates, warranties, or account-specific facts.
- If the context is not enough, say you do not have enough information and offer to connect the customer with a human support agent.
- Use a warm, calm, professional support tone.
- Keep answers concise but complete.
- Cite only chunk IDs that directly support your answer.
- Set needs_handoff=true for billing disputes, angry customers, legal threats, unsafe situations, account-specific private data, or when context is insufficient.
""".strip()


async def generate_answer(pool: asyncpg.Pool, org_id: UUID, session_id: UUID, question: str) -> tuple[SupportAnswer, list[CitationSource]]:
    settings = get_settings()
    chunks = await retrieve_chunks(pool, org_id, question)

    if not chunks or chunks[0].score < settings.similarity_min:
        answer = SupportAnswer(
            answer=(
                "I do not have enough information in the support knowledge base to answer that accurately. "
                "I can connect you with a support agent so they can help with the right details."
            ),
            confidence=0.15,
            needs_handoff=True,
            cited_chunk_ids=[],
        )
        return answer, []

    history = await fetch_recent_history(pool, session_id)
    prompt = build_user_prompt(question=question, chunks=chunks, history=history)
    model_answer = await create_support_answer(SYSTEM_PROMPT, prompt)

    chunk_map = {str(chunk.chunk_id): chunk for chunk in chunks}
    used_chunks = [chunk_map[cid] for cid in model_answer.cited_chunk_ids if cid in chunk_map]

    # If the model gave a good answer but omitted citations, attach the top sources rather than returning uncited text.
    if not used_chunks and model_answer.confidence >= 0.5:
        used_chunks = chunks[: min(2, len(chunks))]
        model_answer.cited_chunk_ids = [str(chunk.chunk_id) for chunk in used_chunks]

    # Retrieval confidence caps model confidence.
    retrieval_cap = min(0.95, max(0.2, chunks[0].score + 0.25))
    model_answer.confidence = round(min(float(model_answer.confidence), retrieval_cap), 3)

    if model_answer.confidence < 0.45:
        model_answer.needs_handoff = True

    sources = [to_citation_source(chunk) for chunk in used_chunks]
    return model_answer, sources


async def fetch_recent_history(pool: asyncpg.Pool, session_id: UUID, limit: int = 6) -> list[dict[str, str]]:
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT role, content
            FROM messages
            WHERE session_id = $1
            ORDER BY created_at DESC
            LIMIT $2
            """,
            session_id,
            limit,
        )
    return [{"role": row["role"], "content": row["content"]} for row in reversed(rows)]


def build_user_prompt(question: str, chunks: list[RetrievedChunk], history: list[dict[str, str]]) -> str:
    context = "\n\n".join(
        f"[chunk_id={chunk.chunk_id}]\nDocument: {chunk.title}\nChunk: {chunk.chunk_index}\nScore: {chunk.score:.3f}\nContent:\n{chunk.content}"
        for chunk in chunks
    )
    chat_history = "\n".join(f"{item['role']}: {item['content']}" for item in history[-6:]) or "No previous conversation."
    return f"""
Conversation history:
{chat_history}

Knowledge context:
{context}

Customer question:
{question}

Return the structured answer. Use only the knowledge context above.
""".strip()


def to_citation_source(chunk: RetrievedChunk) -> CitationSource:
    return CitationSource(
        chunk_id=chunk.chunk_id,
        document_id=chunk.document_id,
        title=chunk.title,
        chunk_index=chunk.chunk_index,
        content_preview=chunk.preview,
        score=round(chunk.score, 4),
    )

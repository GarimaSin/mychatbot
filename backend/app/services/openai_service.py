from __future__ import annotations

import json
from typing import Any
from openai import AsyncOpenAI, OpenAI
from pydantic import BaseModel, Field, ValidationError
from tenacity import retry, stop_after_attempt, wait_random_exponential

from app.core.settings import get_settings


class SupportAnswer(BaseModel):
    answer: str = Field(..., description="Customer-facing answer in a warm support tone.")
    confidence: float = Field(..., ge=0, le=1, description="How well the answer is supported by supplied context.")
    needs_handoff: bool = Field(..., description="True when a human support agent should take over.")
    cited_chunk_ids: list[str] = Field(default_factory=list, description="Chunk IDs used to answer.")


_async_client: AsyncOpenAI | None = None
_sync_client: OpenAI | None = None


def get_async_client() -> AsyncOpenAI:
    global _async_client
    settings = get_settings()
    if _async_client is None:
        _async_client = AsyncOpenAI(api_key=settings.openai_api_key, timeout=settings.openai_timeout_seconds)
    return _async_client


def get_sync_client() -> OpenAI:
    global _sync_client
    settings = get_settings()
    if _sync_client is None:
        _sync_client = OpenAI(api_key=settings.openai_api_key, timeout=settings.openai_timeout_seconds)
    return _sync_client


def _embedding_kwargs(texts: list[str]) -> dict[str, Any]:
    settings = get_settings()
    kwargs: dict[str, Any] = {
        "model": settings.openai_embedding_model,
        "input": texts,
    }
    if settings.embedding_dimensions:
        kwargs["dimensions"] = settings.embedding_dimensions
    return kwargs


@retry(wait=wait_random_exponential(min=1, max=12), stop=stop_after_attempt(4))
async def embed_texts(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    client = get_async_client()
    response = await client.embeddings.create(**_embedding_kwargs(texts))
    ordered = sorted(response.data, key=lambda item: item.index)
    return [item.embedding for item in ordered]


@retry(wait=wait_random_exponential(min=1, max=20), stop=stop_after_attempt(4))
def embed_texts_sync(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    client = get_sync_client()
    response = client.embeddings.create(**_embedding_kwargs(texts))
    ordered = sorted(response.data, key=lambda item: item.index)
    return [item.embedding for item in ordered]


ANSWER_SCHEMA: dict[str, Any] = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "answer": {
            "type": "string",
            "description": "A helpful, concise, customer-facing answer based only on the supplied context.",
        },
        "confidence": {
            "type": "number",
            "minimum": 0,
            "maximum": 1,
            "description": "Confidence that the answer is fully supported by context.",
        },
        "needs_handoff": {
            "type": "boolean",
            "description": "Whether a human agent should handle the conversation.",
        },
        "cited_chunk_ids": {
            "type": "array",
            "items": {"type": "string"},
            "description": "IDs of the context chunks that support the answer.",
        },
    },
    "required": ["answer", "confidence", "needs_handoff", "cited_chunk_ids"],
}


@retry(wait=wait_random_exponential(min=1, max=12), stop=stop_after_attempt(3))
async def create_support_answer(system_prompt: str, user_prompt: str) -> SupportAnswer:
    settings = get_settings()
    client = get_async_client()

    response = await client.responses.create(
        model=settings.openai_chat_model,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        text={
            "format": {
                "type": "json_schema",
                "name": "support_answer",
                "schema": ANSWER_SCHEMA,
                "strict": True,
            }
        },
    )

    output_text = getattr(response, "output_text", "") or ""
    try:
        return SupportAnswer.model_validate_json(output_text)
    except ValidationError:
        data = _extract_json(output_text)
        return SupportAnswer.model_validate(data)


def _extract_json(text: str) -> dict[str, Any]:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("Model did not return a JSON object")
    return json.loads(text[start : end + 1])

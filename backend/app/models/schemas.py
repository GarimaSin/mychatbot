from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID
from pydantic import BaseModel, Field, EmailStr


class CitationSource(BaseModel):
    chunk_id: UUID
    document_id: UUID
    title: str
    chunk_index: int
    content_preview: str
    score: float


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=4000)
    session_id: UUID | None = None
    customer_id: str | None = Field(default=None, max_length=128)
    customer_email: EmailStr | None = None
    org_id: UUID | None = None


class ChatResponse(BaseModel):
    session_id: UUID
    message_id: UUID
    answer: str
    confidence: float
    needs_handoff: bool
    sources: list[CitationSource]


class DocumentResponse(BaseModel):
    id: UUID
    title: str
    file_name: str | None = None
    mime_type: str | None = None
    status: Literal["queued", "processing", "ready", "failed"] | str
    error: str | None = None
    chunk_count: int = 0
    created_at: datetime
    updated_at: datetime


class FeedbackRequest(BaseModel):
    message_id: UUID
    rating: Literal[-1, 1]
    comment: str | None = Field(default=None, max_length=2000)
    org_id: UUID | None = None


class FeedbackResponse(BaseModel):
    id: UUID
    status: str = "stored"


class HandoffRequest(BaseModel):
    session_id: UUID
    customer_email: EmailStr | None = None
    summary: str = Field(..., min_length=3, max_length=2000)
    org_id: UUID | None = None


class HandoffResponse(BaseModel):
    id: UUID
    status: str


class HealthResponse(BaseModel):
    status: str
    app: str
    environment: str

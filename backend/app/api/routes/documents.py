from __future__ import annotations

import re
from pathlib import Path
from uuid import UUID
import asyncpg
from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status

from app.core.db import db_pool_dependency
from app.core.security import require_admin_api_key
from app.core.settings import get_settings
from app.models.schemas import DocumentResponse
from app.workers.ingest import ingest_document_task

router = APIRouter(prefix="/api/v1/documents", tags=["documents"])

ALLOWED_EXTENSIONS = {".pdf", ".txt", ".md", ".markdown", ".html", ".htm", ".docx", ".csv", ".log"}


@router.post("", response_model=DocumentResponse, dependencies=[Depends(require_admin_api_key)])
async def upload_document(
    file: UploadFile = File(...),
    title: str | None = Form(default=None),
    org_id: UUID | None = Form(default=None),
    pool: asyncpg.Pool = Depends(db_pool_dependency),
) -> DocumentResponse:
    settings = get_settings()
    resolved_org_id = org_id or UUID(settings.default_org_id)

    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type. Allowed: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    max_bytes = settings.max_upload_mb * 1024 * 1024
    content = await file.read()
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File is too large. Max upload size is {settings.max_upload_mb} MB.",
        )

    safe_name = slugify(file.filename or "knowledge")
    doc_title = title or Path(file.filename or "Knowledge document").stem

    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            INSERT INTO documents (org_id, title, file_name, mime_type, status)
            VALUES ($1, $2, $3, $4, 'queued')
            RETURNING *
            """,
            resolved_org_id,
            doc_title,
            file.filename,
            file.content_type,
        )
        document_id = row["id"]

    storage_dir = Path("/app/storage/uploads")
    storage_dir.mkdir(parents=True, exist_ok=True)
    storage_path = storage_dir / f"{document_id}_{safe_name}"
    storage_path.write_bytes(content)

    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            """
            UPDATE documents
            SET storage_path = $1, updated_at = now()
            WHERE id = $2
            RETURNING *
            """,
            str(storage_path),
            document_id,
        )

    ingest_document_task.delay(str(document_id))
    return document_from_row(row)


@router.get("", response_model=list[DocumentResponse], dependencies=[Depends(require_admin_api_key)])
async def list_documents(
    org_id: UUID | None = None,
    pool: asyncpg.Pool = Depends(db_pool_dependency),
) -> list[DocumentResponse]:
    settings = get_settings()
    resolved_org_id = org_id or UUID(settings.default_org_id)
    async with pool.acquire() as conn:
        rows = await conn.fetch(
            """
            SELECT * FROM documents
            WHERE org_id = $1
            ORDER BY created_at DESC
            LIMIT 100
            """,
            resolved_org_id,
        )
    return [document_from_row(row) for row in rows]


@router.delete("/{document_id}", status_code=204, dependencies=[Depends(require_admin_api_key)])
async def delete_document(
    document_id: UUID,
    org_id: UUID | None = None,
    pool: asyncpg.Pool = Depends(db_pool_dependency),
) -> None:
    settings = get_settings()
    resolved_org_id = org_id or UUID(settings.default_org_id)
    async with pool.acquire() as conn:
        row = await conn.fetchrow(
            "DELETE FROM documents WHERE id = $1 AND org_id = $2 RETURNING storage_path",
            document_id,
            resolved_org_id,
        )
    if row and row["storage_path"]:
        try:
            Path(row["storage_path"]).unlink(missing_ok=True)
        except OSError:
            pass


def document_from_row(row: asyncpg.Record) -> DocumentResponse:
    return DocumentResponse(
        id=row["id"],
        title=row["title"],
        file_name=row["file_name"],
        mime_type=row["mime_type"],
        status=row["status"],
        error=row["error"],
        chunk_count=row["chunk_count"],
        created_at=row["created_at"],
        updated_at=row["updated_at"],
    )


def slugify(name: str) -> str:
    name = re.sub(r"[^a-zA-Z0-9_.-]+", "-", name).strip("-._")
    return name or "knowledge"

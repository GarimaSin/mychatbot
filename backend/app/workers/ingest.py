from __future__ import annotations

from itertools import islice
from typing import Iterable
import psycopg
from psycopg.rows import dict_row

from app.core.db import vector_literal
from app.core.settings import get_settings
from app.services.chunking import chunk_text, normalize_text
from app.services.extractors import UnsupportedFileType, extract_text
from app.services.openai_service import embed_texts_sync
from app.workers.celery_app import celery_app


def batched(iterable: Iterable, size: int):
    iterator = iter(iterable)
    while batch := list(islice(iterator, size)):
        yield batch


@celery_app.task(bind=True, autoretry_for=(Exception,), retry_backoff=True, retry_jitter=True, max_retries=3)
def ingest_document_task(self, document_id: str) -> dict:
    settings = get_settings()

    with psycopg.connect(settings.database_url, row_factory=dict_row) as conn:
        with conn.cursor() as cur:
            cur.execute(
                "UPDATE documents SET status='processing', error=NULL, updated_at=now() WHERE id=%s RETURNING *",
                (document_id,),
            )
            document = cur.fetchone()
            if not document:
                raise ValueError(f"Document not found: {document_id}")
            conn.commit()

        try:
            raw_text = extract_text(document["storage_path"], document["mime_type"], document["file_name"])
            text = normalize_text(raw_text)
            if not text:
                raise ValueError("No readable text found in document")

            chunks = chunk_text(text, chunk_size=settings.chunk_size, overlap=settings.chunk_overlap)
            if not chunks:
                raise ValueError("Document produced zero chunks")

            with conn.cursor() as cur:
                cur.execute("DELETE FROM document_chunks WHERE document_id=%s", (document_id,))
                conn.commit()

            inserted = 0
            for chunk_batch in batched(chunks, 64):
                embeddings = embed_texts_sync([chunk.content for chunk in chunk_batch])
                with conn.cursor() as cur:
                    for chunk, embedding in zip(chunk_batch, embeddings, strict=True):
                        cur.execute(
                            """
                            INSERT INTO document_chunks
                            (org_id, document_id, chunk_index, content, token_count, embedding)
                            VALUES (%s, %s, %s, %s, %s, %s::vector)
                            ON CONFLICT (document_id, chunk_index)
                            DO UPDATE SET content = EXCLUDED.content,
                                          token_count = EXCLUDED.token_count,
                                          embedding = EXCLUDED.embedding
                            """,
                            (
                                document["org_id"],
                                document_id,
                                chunk.index,
                                chunk.content,
                                chunk.token_count,
                                vector_literal(embedding),
                            ),
                        )
                        inserted += 1
                    conn.commit()

            with conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE documents
                    SET status='ready', error=NULL, chunk_count=%s, updated_at=now()
                    WHERE id=%s
                    """,
                    (inserted, document_id),
                )
                conn.commit()

            return {"document_id": document_id, "status": "ready", "chunks": inserted}

        except UnsupportedFileType as exc:
            mark_failed(conn, document_id, str(exc))
            raise
        except Exception as exc:
            mark_failed(conn, document_id, str(exc))
            raise


def mark_failed(conn: psycopg.Connection, document_id: str, error: str) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE documents SET status='failed', error=%s, updated_at=now() WHERE id=%s",
            (error[:2000], document_id),
        )
    conn.commit()

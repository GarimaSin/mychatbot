from __future__ import annotations

import time
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import chat, documents, feedback, health
from app.core.db import close_db, connect_db
from app.core.redis_client import close_redis, connect_redis
from app.core.settings import get_settings


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    await connect_db(settings)
    await connect_redis(settings)
    yield
    await close_redis()
    await close_db()


settings = get_settings()
app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Scalable AI customer support chatbot with RAG, pgvector, Redis, Celery, and Next.js.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def add_request_context(request: Request, call_next):
    request.state.request_started_at = time.time()
    response = await call_next(request)
    response.headers["x-process-time-ms"] = str(round((time.time() - request.state.request_started_at) * 1000, 2))
    return response


app.include_router(health.router)
app.include_router(chat.router)
app.include_router(documents.router)
app.include_router(feedback.router)

# SupportPilot AI — Scalable AI Customer Support Chatbot

A production-style AI customer support chatbot with:

- FastAPI backend
- Next.js frontend
- RAG over uploaded support documents
- PostgreSQL + pgvector semantic search
- Redis rate limiting and Celery background ingestion
- OpenAI embeddings + structured support answers
- Source citations, confidence scores, feedback, and human handoff tickets
- Docker Compose for end-to-end local deployment

This is intentionally more advanced than a basic chatbot. It is built like a portfolio-ready SaaS project: API service, worker service, database, cache, frontend, admin upload UI, and evaluation utilities.

---

## Architecture

```text
                     ┌─────────────────────┐
                     │ Next.js Frontend     │
                     │ Chat + Admin UI      │
                     └──────────┬──────────┘
                                │ HTTP
                     ┌──────────▼──────────┐
                     │ FastAPI API          │
                     │ Rate limit, chat,    │
                     │ feedback, handoff    │
                     └──────┬────────┬─────┘
                            │        │
                 semantic   │        │ enqueue ingest
                 search     │        ▼
          ┌─────────────────▼──┐  ┌─────────────────┐
          │ PostgreSQL +        │  │ Celery Worker   │
          │ pgvector + FTS      │  │ parse + chunk + │
          │ documents/chats     │  │ embed docs      │
          └────────────────────┘  └────────┬────────┘
                                           │
                                  ┌────────▼────────┐
                                  │ OpenAI API       │
                                  │ embeddings + RAG │
                                  └─────────────────┘
                            ┌───────────────────────┐
                            │ Redis                 │
                            │ rate limit + broker   │
                            └───────────────────────┘
```

---

## Features

### Customer chat

- Warm support tone
- Answers only from uploaded knowledge base
- Citations from retrieved document chunks
- Confidence score
- Low-confidence fallback
- Human handoff detection
- Conversation history stored in Postgres

### Admin knowledge base

- Upload `.pdf`, `.txt`, `.md`, `.html`, `.docx`
- Background ingestion via Celery
- Chunking with overlap
- Batched embeddings
- Hybrid retrieval: pgvector cosine similarity + PostgreSQL full-text search

### Scalability patterns

- Stateless API service can be horizontally scaled
- Worker service can be scaled separately for ingestion load
- Redis used for request rate limiting and Celery broker
- HNSW vector index for fast ANN search
- Postgres indexes for tenant/org filtering, full-text search, sessions, and feedback
- Admin API key separated from customer chat API
- Gunicorn + Uvicorn worker process model

---

## Quick start

### 1. Copy environment file

```bash
cp .env.example .env
```

Edit `.env` and set:

```bash
OPENAI_API_KEY=sk-your-key
ADMIN_API_KEY=change-me-admin-key
```

### 2. Start everything

```bash
docker compose up --build
```

### 3. Open the app

- Chat UI: http://localhost:3000
- Admin upload UI: http://localhost:3000/admin
- Backend health: http://localhost:8000/health
- API docs: http://localhost:8000/docs

### 4. Upload knowledge

Use the admin page with your `ADMIN_API_KEY`, or upload the included sample knowledge file:

```bash
curl -X POST http://localhost:8000/api/v1/documents \
  -H "x-admin-api-key: change-me-admin-key" \
  -F "title=Demo Store Policy" \
  -F "file=@evals/sample_knowledge.md"
```

Wait until status becomes `ready`:

```bash
curl -H "x-admin-api-key: change-me-admin-key" \
  http://localhost:8000/api/v1/documents
```

Then ask in the chat UI:

```text
What is the refund policy for damaged items?
```

---

## API examples

### Chat

```bash
curl -X POST http://localhost:8000/api/v1/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"How long does shipping take?"}'
```

### Feedback

```bash
curl -X POST http://localhost:8000/api/v1/feedback \
  -H "Content-Type: application/json" \
  -d '{"message_id":"ASSISTANT_MESSAGE_UUID","rating":1,"comment":"Helpful"}'
```

### Handoff ticket

```bash
curl -X POST http://localhost:8000/api/v1/handoff \
  -H "Content-Type: application/json" \
  -d '{"session_id":"SESSION_UUID","customer_email":"customer@example.com","summary":"Need billing help"}'
```

---

## Configuration

Important `.env` variables:

```bash
OPENAI_CHAT_MODEL=gpt-4.1-mini
OPENAI_EMBEDDING_MODEL=text-embedding-3-small
EMBEDDING_DIMENSIONS=1536
RETRIEVE_TOP_K=8
SIMILARITY_MIN=0.18
RATE_LIMIT_PER_MINUTE=60
API_WORKERS=2
CELERY_CONCURRENCY=2
```

For high traffic:

- Increase API replicas behind a load balancer.
- Increase `DB_POOL_SIZE` according to database capacity.
- Increase Celery worker replicas for ingestion bursts.
- Add object storage such as S3 for uploaded files.
- Add observability: OpenTelemetry, Prometheus, Grafana, structured logs.
- Add auth provider: Clerk, Auth0, Cognito, or your own JWT service.

---

## Folder structure

```text
backend/       FastAPI API and Celery worker
frontend/      Next.js chat and admin UI
infra/         Postgres schema and indexes
evals/         Sample knowledge base and smoke test
```

---

## Accuracy design

This app uses a conservative RAG strategy:

1. Convert user question to an embedding.
2. Retrieve candidate chunks using vector similarity.
3. Retrieve additional candidates using Postgres full-text search.
4. Merge and score candidates.
5. Ask the model to answer only from the supplied context.
6. Require structured JSON with answer, confidence, handoff flag, and cited chunk IDs.
7. If confidence or retrieval score is low, the bot says it does not have enough information and offers handoff.

---

## Production hardening checklist

- Replace demo org with real multi-tenant auth.
- Move uploads to S3/GCS/Azure Blob.
- Use managed Postgres with pgvector enabled.
- Set CORS to exact domains only.
- Rotate `ADMIN_API_KEY` through a secrets manager.
- Add request tracing and response quality monitoring.
- Add background evals for regression testing.
- Add abuse detection and PII redaction.
- Use separate read/write DB users.
- Add backups and point-in-time recovery.

---

## License

MIT — use it freely for learning and portfolio projects.

# Scaling Notes

## API scaling

The FastAPI app is stateless. Put multiple `api` replicas behind a load balancer. Each replica maintains its own async Postgres pool and Redis connection.

Recommended starting points:

- Small demo: 2 API workers, 1 API container
- Moderate traffic: 2 to 4 API containers, 2 to 4 workers per container
- Heavy traffic: autoscale API containers on CPU, latency, and request rate

Keep total Postgres connections below database capacity:

```text
total_connections ≈ api_replicas × DB_POOL_SIZE + worker_replicas × worker_db_connections
```

## Ingestion scaling

Document parsing and embedding are handled by Celery, so uploads do not block the customer chat path. Scale worker replicas separately when ingestion volume grows.

## Retrieval scaling

This project uses pgvector HNSW indexes and Postgres full-text search. For very large corpora:

- Partition chunks by organization.
- Use strict org filters.
- Tune HNSW parameters and memory.
- Consider a dedicated vector database only when Postgres becomes the bottleneck.

## Accuracy scaling

Add an eval set for your domain:

- question
- expected answer
- required source document
- whether handoff should happen

Run evals on every prompt, chunking, model, and retrieval change.

## Reliability

Add:

- OpenTelemetry traces
- structured JSON logs
- dead-letter queue for failed ingestion
- retry policies with exponential backoff
- dashboards for answer confidence and feedback rate

from celery import Celery
from app.core.settings import get_settings

settings = get_settings()

celery_app = Celery(
    "supportpilot",
    broker=settings.redis_url,
    backend=settings.redis_url,
    include=["app.workers.ingest"],
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="UTC",
    enable_utc=True,
    worker_prefetch_multiplier=1,
    task_acks_late=True,
    task_time_limit=900,
    task_soft_time_limit=840,
)

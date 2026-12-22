"""Celery application for background jobs."""

from celery import Celery

from app.core.config import settings

celery_app = Celery(
    name="ott_content_aggregator",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.task_default_retry_delay = 5
celery_app.conf.task_max_retries = 3
celery_app.conf.task_time_limit = 600
celery_app.conf.result_backend = settings.REDIS_URL
celery_app.conf.result_backend_transport_options = {
    "url": settings.REDIS_URL,
    "connect_timeout": 1,
    "retry_policy": {
        "max_retries": 1,
        "interval_start": 0,
        "interval_step": 0.1,
        "interval_max": 0.2,
    },
}
# fail fast when the broker is unreachable instead of retrying for minutes
celery_app.conf.broker_transport_options = {
    "connect_timeout": 1,
    "retry_policy": {
        "max_retries": 1,
        "interval_start": 0,
        "interval_step": 0.1,
        "interval_max": 0.2,
    },
}

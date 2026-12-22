"""Celery tasks for synchronization."""

import uuid
from datetime import datetime, timezone
from typing import Any, Callable

from celery import Celery

from app.workers.celery_app import celery_app
from app.workers.store import get_store

store = get_store()


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _wrap_task(task_name: str) -> Callable:
    """Wrap a task so it records its status in the job store."""

    def decorator(func: Callable) -> Callable:
        async def _task() -> dict:
            job_id = str(uuid.uuid4())
            store.record(job_id, task_name, "running", started_at=_now())
            try:
                result = await func()
                store.record(
                    job_id,
                    task_name,
                    "succeeded",
                    started_at=_now(),
                    finished_at=_now(),
                    result=result,
                )
                return result
            except Exception as exc:
                store.record(
                    job_id,
                    task_name,
                    "failed",
                    started_at=_now(),
                    finished_at=_now(),
                    error=str(exc),
                )
                raise

        return celery_app.task(name=task_name)(_task)

    return decorator


@_wrap_task("ott.sync")
async def sync_ott_data() -> dict:
    """Scheduled/manual synchronization task."""
    from app.database.session import SessionLocal
    from app.services.sync_service import SyncService

    async with SessionLocal() as session:
        service = SyncService(session)
        return await service.sync()


@_wrap_task("ott.force_sync")
async def force_sync_ott_data() -> dict:
    """Force synchronization task (idempotent full refresh)."""
    from app.database.session import SessionLocal
    from app.services.sync_service import SyncService

    async with SessionLocal() as session:
        service = SyncService(session)
        return await service.sync()

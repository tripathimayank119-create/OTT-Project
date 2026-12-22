"""Synchronization endpoints."""

import logging
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi import Query

from app.core.dependencies import get_admin
from app.workers.store import get_store

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/sync", tags=["Sync"])


def _queue_task(task_name: str) -> bool:
    """Publish a Celery task; return False when the broker is unavailable.

    ``ignore_result=True`` avoids touching the Redis result backend on the
    caller side (job status is tracked by the in-memory SyncJobStore), which
    would otherwise block for minutes when Redis is down.
    """
    from app.workers.celery_app import celery_app

    try:
        celery_app.send_task(task_name, ignore_result=True)
        return True
    except Exception:
        logger.warning("Celery broker unavailable; task %s not queued", task_name)
        return False


async def _run_sync_inline() -> None:
    """Run a synchronization in-process when no broker is configured."""
    from app.database.session import SessionLocal
    from app.services.sync_service import SyncService

    try:
        async with SessionLocal() as session:
            await SyncService(session).sync()
    except Exception:
        logger.exception("Inline synchronization failed")


def _dispatch(background_tasks: BackgroundTasks, task_name: str, queued_message: str) -> Dict[str, str]:
    """Queue on the broker when possible, else fall back to in-process execution."""
    if _queue_task(task_name):
        return {"message": queued_message}
    background_tasks.add_task(_run_sync_inline)
    return {"message": "Sync task started in background"}


@router.post("/start", status_code=202, dependencies=[Depends(get_admin)])
async def start_sync(background_tasks: BackgroundTasks) -> Dict[str, str]:
    """Queue a synchronization task (admin only)."""
    return _dispatch(background_tasks, "ott.sync", "Sync task queued")


@router.post("/force", status_code=202, dependencies=[Depends(get_admin)])
async def force_sync(background_tasks: BackgroundTasks) -> Dict[str, str]:
    """Queue a force synchronization task (admin only)."""
    return _dispatch(background_tasks, "ott.force_sync", "Force sync task queued")


@router.get("/status", dependencies=[Depends(get_admin)])
async def sync_status(job_id: Optional[str] = Query(default=None)) -> Any:
    """Get the status of a job, or a summary when no job id is given."""
    store = get_store()
    if job_id is not None:
        job = store.get(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Job not found")
        return job
    return {"jobs": store.list()}


@router.get("/history", dependencies=[Depends(get_admin)])
async def sync_history() -> List[Dict[str, Any]]:
    """List synchronization job history."""
    return get_store().list()

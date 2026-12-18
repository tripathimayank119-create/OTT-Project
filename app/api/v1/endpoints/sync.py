from fastapi import APIRouter, BackgroundTasks, status
from typing import Dict, Any

from app.tasks.sync_tasks import sync_ott_data, force_sync_ott_data

router = APIRouter(prefix="/sync", tags=["Sync"])


@router.post("/start", status_code=status.HTTP_202_ACCEPTED)
async def start_sync(background_tasks: BackgroundTasks) -> Dict[str, Any]:
    """Start background OTT data synchronization."""
    background_tasks.add_task(sync_ott_data)
    return {"message": "Sync task started in background"}


@router.post("/force", status_code=status.HTTP_202_ACCEPTED)
async def force_sync(background_tasks: BackgroundTasks) -> Dict[str, Any]:
    """Start a force (full) background synchronization."""
    background_tasks.add_task(force_sync_ott_data)
    return {"message": "Force sync task started in background"}

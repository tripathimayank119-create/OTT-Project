from typing import Dict, Any
from fastapi import BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.session import get_session
from app.services.sync_service import SyncService


async def sync_ott_data() -> Dict[str, Any]:
    """Background task to synchronize OTT platform data."""
    result = {"synced": 0}
    async for session in get_session():
        sync_service = SyncService(session)
        result = await sync_service.sync_titles()
    return {
        "synced": result.get("synced", 0),
        "message": "OTT synchronization completed in background",
        "source": "multiple_ott_platforms",
    }


async def force_sync_ott_data() -> Dict[str, Any]:
    """Background task to force a full OTT platform data synchronization."""
    result = {"synced": 0}
    async for session in get_session():
        sync_service = SyncService(session)
        result = await sync_service.force_sync()
    return {
        "synced": result.get("synced", 0),
        "message": "Force OTT synchronization completed in background",
        "source": "multiple_ott_platforms",
    }
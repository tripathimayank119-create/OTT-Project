"""In-memory store for synchronization job records."""

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional


class SyncJobStore:
    """Tracks job status for synchronization tasks (in-memory; swap for Redis in production)."""

    def __init__(self):
        self._jobs: Dict[str, dict] = {}

    def record(
        self,
        job_id: str,
        task: str,
        status: str,
        started_at: Optional[datetime] = None,
        finished_at: Optional[datetime] = None,
        result: Any = None,
        error: Optional[str] = None,
    ) -> dict:
        job = {
            "job_id": job_id,
            "task": task,
            "status": status,
            "started_at": started_at or datetime.now(timezone.utc),
            "finished_at": finished_at,
            "result": result,
            "error": error,
        }
        self._jobs[job_id] = job
        return job

    def get(self, job_id: str) -> Optional[dict]:
        return self._jobs.get(job_id)

    def list(self) -> List[dict]:
        return list(self._jobs.values())


_store: Optional[SyncJobStore] = None


def get_store() -> SyncJobStore:
    global _store
    if _store is None:
        _store = SyncJobStore()
    return _store

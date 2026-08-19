import uuid
import threading
from typing import Optional
import pandas as pd


class JobStore:
    """Thread-safe in-memory store for background scrape jobs."""

    def __init__(self):
        self._jobs: dict[str, dict] = {}
        self._lock = threading.Lock()

    def create_job(self, state: str, category: str) -> str:
        job_id = str(uuid.uuid4())
        with self._lock:
            self._jobs[job_id] = {
                "job_id": job_id,
                "status": "queued",
                "state": state,
                "category": category,
                "total": None,
                "records": None,
                "error": None,
            }
        return job_id

    def set_running(self, job_id: str):
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id]["status"] = "running"

    def set_done(self, job_id: str, df: pd.DataFrame):
        with self._lock:
            if job_id in self._jobs:
                records = df.to_dict(orient="records") if not df.empty else []
                self._jobs[job_id].update({
                    "status": "done",
                    "total": len(records),
                    "records": records,
                })

    def set_error(self, job_id: str, error: str):
        with self._lock:
            if job_id in self._jobs:
                self._jobs[job_id].update({"status": "error", "error": error})

    def get(self, job_id: str) -> Optional[dict]:
        with self._lock:
            return self._jobs.get(job_id)

    def delete(self, job_id: str) -> bool:
        with self._lock:
            if job_id in self._jobs:
                del self._jobs[job_id]
                return True
            return False


# Singleton used across the app
job_store = JobStore()

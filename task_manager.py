import os
from datetime import datetime, timezone
from typing import Any

from dotenv import load_dotenv
from redis import Redis
from rq import Queue
from rq.exceptions import NoSuchJobError
from rq.job import Job

from shopee_service import process_post_video_task

load_dotenv()

TASK_STATUS = {
    "QUEUED": "queued",
    "PROCESSING": "processing",
    "SUCCESS": "success",
    "FAILED": "failed",
}
SEVEN_DAYS_IN_SECONDS = 7 * 24 * 60 * 60

QUEUE_NAME = os.getenv("BULLMQ_QUEUE_NAME", "post-video")
REDIS_HOST = os.getenv("REDIS_HOST", "127.0.0.1")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
REDIS_PASSWORD = os.getenv("REDIS_PASSWORD") or None
RESULT_TTL = int(os.getenv("BULLMQ_REMOVE_ON_COMPLETE_AGE", str(SEVEN_DAYS_IN_SECONDS)))
FAILURE_TTL = int(os.getenv("BULLMQ_REMOVE_ON_FAIL_AGE", str(SEVEN_DAYS_IN_SECONDS)))


def create_redis_connection() -> Redis:
    return Redis(host=REDIS_HOST, port=REDIS_PORT, password=REDIS_PASSWORD)


redis_connection = create_redis_connection()
task_queue = Queue(
    QUEUE_NAME,
    connection=redis_connection,
    default_timeout=600,
)


def map_rq_status(job_status: str, result: Any) -> str:
    if job_status == "finished":
        return TASK_STATUS["SUCCESS"] if isinstance(result, dict) and result.get("status") == 1 else TASK_STATUS["FAILED"]
    if job_status in {"failed", "stopped", "canceled"}:
        return TASK_STATUS["FAILED"]
    if job_status in {"started", "busy"}:
        return TASK_STATUS["PROCESSING"]
    return TASK_STATUS["QUEUED"]


def serialize_error(error: Any) -> dict[str, Any] | None:
    if not error:
        return None
    if isinstance(error, str):
        return {"message": error}
    if isinstance(error, dict):
        return {
            "message": error.get("message") or "Task failed",
            "code": error.get("code"),
            "details": error.get("error") or error.get("details"),
        }
    return {"message": str(error)}


def to_iso_time(value: datetime | None) -> str | None:
    if not value:
        return None
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.isoformat()


def to_public_task(job: Job) -> dict[str, Any]:
    status = job.get_status(refresh=True)
    result = job.result
    error = None

    if status == "failed":
        error = {"message": job.exc_info or "Task failed"}
    elif isinstance(result, dict) and result.get("status") != 1:
        error = serialize_error(result)

    return {
        "taskId": job.id,
        "type": job.meta.get("type", "post_video"),
        "status": map_rq_status(status, result),
        "metadata": job.meta.get("metadata", {}),
        "result": result,
        "error": error,
        "createdAt": to_iso_time(job.created_at),
        "startedAt": to_iso_time(job.started_at),
        "finishedAt": to_iso_time(job.ended_at),
    }


def create_task(task_type: str, payload: dict[str, Any], metadata: dict[str, Any] | None = None) -> dict[str, Any]:
    metadata = metadata or {}
    job = task_queue.enqueue(
        process_post_video_task,
        payload,
        job_timeout=600,
        result_ttl=RESULT_TTL,
        failure_ttl=FAILURE_TTL,
        meta={"type": task_type, "metadata": metadata},
    )
    return to_public_task(job)


def get_task(task_id: str) -> dict[str, Any] | None:
    try:
        job = Job.fetch(task_id, connection=redis_connection)
    except NoSuchJobError:
        return None
    return to_public_task(job)

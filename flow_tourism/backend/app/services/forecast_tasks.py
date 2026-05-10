import asyncio
import uuid
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Optional

from app.schemas.admin import PredictRequest
from app.services.forecast import run_forecast


@dataclass
class ForecastTask:
    task_id: str
    status: str
    created_at: datetime
    finished_at: Optional[datetime] = None
    result: Optional[dict[str, Any]] = None
    error: Optional[str] = None


_TASKS: dict[str, ForecastTask] = {}


def create_forecast_task(payload: PredictRequest) -> ForecastTask:
    task_id = uuid.uuid4().hex
    task = ForecastTask(task_id=task_id, status="pending", created_at=datetime.utcnow())
    _TASKS[task_id] = task
    asyncio.create_task(_run_forecast_task(task_id, payload))
    return task


def get_forecast_task(task_id: str) -> Optional[ForecastTask]:
    return _TASKS.get(task_id)


async def _run_forecast_task(task_id: str, payload: PredictRequest) -> None:
    task = _TASKS.get(task_id)
    if not task:
        return
    task.status = "running"
    try:
        result = await run_forecast(payload)
        task.result = result
        task.status = "success"
    except Exception as exc:  # noqa: BLE001
        task.error = str(exc)
        task.status = "failed"
    finally:
        task.finished_at = datetime.utcnow()

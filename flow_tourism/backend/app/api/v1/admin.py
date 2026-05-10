from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends

from app.api.deps import get_current_admin
from app.schemas.admin import (
    DashboardResponse,
    DashboardStatsResponse,
    RealTimeResponse,
    PredictRequest,
    PredictResponse,
    PredictTaskResponse,
    PredictCompareResponse,
    ScheduleResponse,
    StatisticsResponse,
    RecordsResponse,
    ConfigRequest,
    EntryRequest,
    EntryResponse,
    DispatchSuggestionRequest,
    DispatchSuggestionBatchRequest,
    DispatchSuggestionCreateRequest,
    DispatchSuggestionUpdateRequest,
    DispatchSuggestionResponse
)
from app.services.realtime import get_realtime_detail
from app.services.dashboard import get_dashboard_charts, get_dashboard_cards, get_dashboard_stats
from app.services.forecast import get_forecast_compare, get_forecast_snapshot, run_forecast
from app.services.forecast_tasks import create_forecast_task, get_forecast_task
from app.services.schedule import generate_schedule
from app.services.statistics import get_statistics, get_records
from app.services.qrcode_service import generate_qrcode
from app.services.entries import list_entries, create_entry, update_entry, delete_entry
from app.services.dispatch_suggestion import (
    create_suggestion,
    delete_suggestion,
    generate_suggestions,
    generate_suggestions_by_date,
    generate_suggestions_for_range,
    list_suggestions,
    update_suggestion,
    update_suggestion_status
)

router = APIRouter()


def _status_to_int(status: str) -> int:
    return 0 if status == "停用" else 1


def _capacity_from_device_info(device_info: Optional[str]) -> int:
    if not device_info:
        return 1000
    if "capacity=" in device_info:
        try:
            return int(device_info.split("capacity=", 1)[1].split(";", 1)[0])
        except ValueError:
            return 1000
    return 1000


@router.get("/dashboard")
async def dashboard(dimension: Optional[str] = "day", admin=Depends(get_current_admin)):
    data = await get_dashboard_charts()
    cards = await get_dashboard_cards()
    data["cards"] = cards
    return {"code": 0, "data": DashboardResponse(**data).model_dump(), "msg": "ok"}


@router.get("/dashboard/stats")
async def dashboard_stats(dimension: Optional[str] = "day", admin=Depends(get_current_admin)):
    data = await get_dashboard_stats(dimension)
    return {"code": 0, "data": DashboardStatsResponse(**data).model_dump(), "msg": "ok"}


@router.get("/real-time")
async def real_time(admin=Depends(get_current_admin)):
    data = await get_realtime_detail()
    return {"code": 0, "data": RealTimeResponse(**data).model_dump(), "msg": "ok"}


@router.post("/predict")
async def predict(payload: PredictRequest, admin=Depends(get_current_admin)):
    data = await run_forecast(payload)
    return {"code": 0, "data": PredictResponse(**data).model_dump(), "msg": "ok"}


@router.get("/predict-snapshot")
async def predict_snapshot(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    admin=Depends(get_current_admin)
):
    data = await get_forecast_snapshot(start_date, end_date)
    return {"code": 0, "data": PredictResponse(**data).model_dump(), "msg": "ok"}


@router.get("/predict-compare")
async def predict_compare(
    end_date: Optional[str] = None,
    admin=Depends(get_current_admin)
):
    series = await get_forecast_compare(end_date)
    return {"code": 0, "data": PredictCompareResponse(series=series).model_dump(), "msg": "ok"}


@router.post("/predict-async")
async def predict_async(payload: PredictRequest, admin=Depends(get_current_admin)):
    task = create_forecast_task(payload)
    data = PredictTaskResponse(
        task_id=task.task_id,
        status=task.status,
        created_at=task.created_at.isoformat(),
        finished_at=task.finished_at.isoformat() if task.finished_at else None,
        error=task.error,
        result=task.result
    ).model_dump()
    return {"code": 0, "data": data, "msg": "ok"}


@router.get("/predict-async/{task_id}")
async def predict_async_status(task_id: str, admin=Depends(get_current_admin)):
    task = get_forecast_task(task_id)
    if not task:
        return {"code": 1, "data": {}, "msg": "not found"}
    data = PredictTaskResponse(
        task_id=task.task_id,
        status=task.status,
        created_at=task.created_at.isoformat(),
        finished_at=task.finished_at.isoformat() if task.finished_at else None,
        error=task.error,
        result=task.result
    ).model_dump()
    return {"code": 0, "data": data, "msg": "ok"}


@router.get("/schedule")
async def schedule(admin=Depends(get_current_admin)):
    data = await generate_schedule()
    return {"code": 0, "data": ScheduleResponse(**data).model_dump(), "msg": "ok"}


@router.get("/statistics")
async def statistics(dimension: str = "day", admin=Depends(get_current_admin)):
    data = await get_statistics(dimension)
    return {"code": 0, "data": StatisticsResponse(**data).model_dump(), "msg": "ok"}


@router.get("/records")
async def records(keyword: Optional[str] = None, admin=Depends(get_current_admin)):
    data = await get_records(keyword)
    return {"code": 0, "data": RecordsResponse(**data).model_dump(), "msg": "ok"}


@router.get("/entries")
async def entries(admin=Depends(get_current_admin)):
    rows = await list_entries()
    data = [
        EntryResponse(
            id=row.entrance_id,
            entrance_name=row.entrance_name,
            max_capacity=_capacity_from_device_info(row.device_info),
            status=_status_to_int(row.status),
            device_info=row.device_info,
            qr_code_url=row.qr_code_url,
            qr_code_content=row.qr_code_content,
            qr_code_generated_at=row.qr_code_generated_at.isoformat() if row.qr_code_generated_at else None
        ).model_dump()
        for row in rows
    ]
    return {"code": 0, "data": {"entries": data}, "msg": "ok"}


@router.post("/entries")
async def create_entry_api(payload: EntryRequest, admin=Depends(get_current_admin)):
    entry = await create_entry(payload.model_dump())
    data = EntryResponse(
        id=entry.entrance_id,
        entrance_name=entry.entrance_name,
        max_capacity=_capacity_from_device_info(entry.device_info),
        status=_status_to_int(entry.status),
        device_info=entry.device_info,
        qr_code_url=entry.qr_code_url,
        qr_code_content=entry.qr_code_content,
        qr_code_generated_at=entry.qr_code_generated_at.isoformat() if entry.qr_code_generated_at else None
    ).model_dump()
    return {"code": 0, "data": data, "msg": "created"}


@router.put("/entries/{entry_id}")
async def update_entry_api(entry_id: int, payload: EntryRequest, admin=Depends(get_current_admin)):
    entry = await update_entry(entry_id, payload.model_dump())
    if not entry:
        return {"code": 1, "data": {}, "msg": "not found"}
    data = EntryResponse(
        id=entry.entrance_id,
        entrance_name=entry.entrance_name,
        max_capacity=_capacity_from_device_info(entry.device_info),
        status=_status_to_int(entry.status),
        device_info=entry.device_info,
        qr_code_url=entry.qr_code_url,
        qr_code_content=entry.qr_code_content,
        qr_code_generated_at=entry.qr_code_generated_at.isoformat() if entry.qr_code_generated_at else None
    ).model_dump()
    return {"code": 0, "data": data, "msg": "updated"}


@router.delete("/entries/{entry_id}")
async def delete_entry_api(entry_id: int, admin=Depends(get_current_admin)):
    ok = await delete_entry(entry_id)
    return {"code": 0 if ok else 1, "data": {}, "msg": "deleted" if ok else "not found"}


@router.post("/config")
async def config(payload: ConfigRequest, admin=Depends(get_current_admin)):
    return {"code": 0, "data": payload.model_dump(), "msg": "配置已更新"}


@router.get("/generate-qrcode")
async def generate_qrcode_api(entrance_id: int, admin=Depends(get_current_admin)):
    data = await generate_qrcode(entrance_id)
    if not data:
        return {"code": 1, "data": {}, "msg": "入口不存在"}
    if data.get("error"):
        return {"code": 1, "data": {}, "msg": data.get("error")}
    return {"code": 0, "data": data, "msg": "ok"}


@router.post("/dispatch-suggestions")
async def dispatch_suggestions(payload: DispatchSuggestionRequest, admin=Depends(get_current_admin)):
    rows = []
    if payload.target_date:
        rows = await generate_suggestions_by_date(payload.target_date)
    elif payload.forecast_id:
        rows = await generate_suggestions(payload.forecast_id)

    if not rows:
        return {"code": 1, "data": {"items": []}, "msg": "no forecast found for target"}

    data = [
        DispatchSuggestionResponse(
            id=row.suggestion_id,
            forecast_id=row.related_forecast_id or 0,
            target_date=row.target_date.isoformat(),
            suggestion_content=row.suggestion_text,
            suggestion_level=row.suggestion_level,
            status=row.status,
            execute_time=row.execute_time.isoformat() if row.execute_time else None,
            create_time=row.create_time.isoformat()
        ).model_dump()
        for row in rows
    ]
    return {"code": 0, "data": {"items": data}, "msg": "ok"}


@router.post("/dispatch-suggestions/batch")
async def dispatch_suggestions_batch(
    payload: DispatchSuggestionBatchRequest,
    admin=Depends(get_current_admin)
):
    total = await generate_suggestions_for_range(payload.start_date, payload.end_date)
    return {"code": 0, "data": {"total": total}, "msg": "ok"}


@router.get("/dispatch-suggestions")
async def dispatch_suggestion_list(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    level: Optional[str] = None,
    admin=Depends(get_current_admin)
):
    rows = await list_suggestions(start_date, end_date, level)
    data = [
        DispatchSuggestionResponse(
            id=row.suggestion_id,
            forecast_id=row.related_forecast_id or 0,
            target_date=row.target_date.isoformat(),
            suggestion_content=row.suggestion_text,
            suggestion_level=row.suggestion_level,
            status=row.status,
            execute_time=row.execute_time.isoformat() if row.execute_time else None,
            create_time=row.create_time.isoformat()
        ).model_dump()
        for row in rows
    ]
    return {"code": 0, "data": {"items": data}, "msg": "ok"}


@router.patch("/dispatch-suggestions/{suggestion_id}")
async def dispatch_suggestion_update(
    suggestion_id: int,
    payload: DispatchSuggestionUpdateRequest,
    admin=Depends(get_current_admin)
):
    if payload.status is not None and payload.status not in (0, 1, 2):
        return {"code": 1, "data": {}, "msg": "invalid status"}
    target_date = None
    if payload.target_date:
        try:
            target_date = datetime.fromisoformat(payload.target_date).date()
        except ValueError:
            return {"code": 1, "data": {}, "msg": "invalid target_date"}
    if payload.status is not None and (
        payload.suggestion_text is None
        and payload.suggestion_level is None
        and target_date is None
    ):
        row = await update_suggestion_status(suggestion_id, payload.status)
    else:
        row = await update_suggestion(
            suggestion_id,
            target_date=target_date,
            suggestion_text=payload.suggestion_text,
            suggestion_level=payload.suggestion_level,
            status=payload.status
        )
    if not row:
        return {"code": 1, "data": {}, "msg": "not found"}
    data = DispatchSuggestionResponse(
        id=row.suggestion_id,
        forecast_id=row.related_forecast_id or 0,
        target_date=row.target_date.isoformat(),
        suggestion_content=row.suggestion_text,
        suggestion_level=row.suggestion_level,
        status=row.status,
        execute_time=row.execute_time.isoformat() if row.execute_time else None,
        create_time=row.create_time.isoformat()
    ).model_dump()
    return {"code": 0, "data": data, "msg": "ok"}


@router.post("/dispatch-suggestions/manual")
async def dispatch_suggestion_create(
    payload: DispatchSuggestionCreateRequest,
    admin=Depends(get_current_admin)
):
    try:
        target_date = datetime.fromisoformat(payload.target_date).date()
    except ValueError:
        return {"code": 1, "data": {}, "msg": "invalid target_date"}
    row = await create_suggestion(
        target_date=target_date,
        suggestion_text=payload.suggestion_text,
        suggestion_level=payload.suggestion_level
    )
    data = DispatchSuggestionResponse(
        id=row.suggestion_id,
        forecast_id=row.related_forecast_id or 0,
        target_date=row.target_date.isoformat(),
        suggestion_content=row.suggestion_text,
        suggestion_level=row.suggestion_level,
        status=row.status,
        execute_time=row.execute_time.isoformat() if row.execute_time else None,
        create_time=row.create_time.isoformat()
    ).model_dump()
    return {"code": 0, "data": data, "msg": "created"}


@router.delete("/dispatch-suggestions/{suggestion_id}")
async def dispatch_suggestion_delete(
    suggestion_id: int,
    admin=Depends(get_current_admin)
):
    ok = await delete_suggestion(suggestion_id)
    return {"code": 0 if ok else 1, "data": {}, "msg": "deleted" if ok else "not found"}

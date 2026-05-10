from datetime import date, datetime, timedelta
from typing import Optional, Tuple
from urllib.parse import urlparse, parse_qs
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_db
from app.core.config import settings
from app.models.daily_traffic import DailyTraffic
from app.models.hourly_aggregation import HourlyAggregation
from app.models.entry import Entrance
from app.models.entry_record import EntryRecord
from app.models.qrcode import QrCodeRecord
from app.schemas.visitor import CheckInRequest, QrCodeCheckInRequest, HeatResponse, RecommendResponse, WarningResponse
from app.services.realtime import get_heat_snapshot, get_entry_heat_snapshot
from app.services.forecast import get_recommendation

router = APIRouter()


def parse_qrcode_payload(payload: str) -> Optional[Tuple[Optional[int], Optional[str], Optional[datetime]]]:
    try:
        if not payload.startswith("scenic_entrance:"):
            if payload.startswith("http"):
                parsed = urlparse(payload)
                query = parse_qs(parsed.query)
                entrance_id = query.get("e", [None])[0]
                timestamp = query.get("t", [None])[0]
                return (
                    int(entrance_id) if entrance_id else None,
                    None,
                    datetime.strptime(timestamp, "%Y%m%d%H%M%S") if timestamp else None
                )
            if payload.startswith("entrance:"):
                entrance_name = payload.split(":", 1)[1].strip() or None
                return None, entrance_name, None
            return None
        parts = payload.split(":", 3)
        if len(parts) != 4:
            return None
        entrance_id = int(parts[1])
        entrance_name = parts[2]
        expire_time = datetime.fromisoformat(parts[3])
        return entrance_id, entrance_name, expire_time
    except (ValueError, TypeError):
        return None


def _is_active(status: str) -> bool:
    return status != "停用"


async def _increase_hourly_flow(
    session: AsyncSession,
    stat_date: date,
    hour_start: datetime,
    entrance_id: int,
    delta: int = 1
):
    result = await session.execute(
        select(HourlyAggregation).where(
            HourlyAggregation.hour_start == hour_start,
            HourlyAggregation.entrance_id == entrance_id
        )
    )
    row = result.scalar_one_or_none()
    if row:
        row.people_count += delta
    else:
        session.add(
            HourlyAggregation(
                hour_start=hour_start,
                entrance_id=entrance_id,
                people_count=delta
            )
        )
    daily_result = await session.execute(
        select(DailyTraffic).where(DailyTraffic.date_id == stat_date)
    )
    daily_row = daily_result.scalar_one_or_none()
    if daily_row:
        daily_row.total_visitors += delta
    else:
        session.add(
            DailyTraffic(
                date_id=stat_date,
                total_visitors=delta,
                weather="未知",
                high_temp=0.0,
                low_temp=0.0,
                is_holiday=False,
                day_of_week=stat_date.weekday()
            )
        )


@router.post("/check-in")
async def check_in(payload: CheckInRequest, session: AsyncSession = Depends(get_db)):
    now = datetime.utcnow() + timedelta(hours=8)
    stat_date = now.date()
    hour_start = now.replace(minute=0, second=0, microsecond=0)
    await _increase_hourly_flow(session, stat_date, hour_start, payload.entrance_id, 1)
    entry_id = f"V-{now.strftime('%Y%m%d%H%M%S')}"
    session.add(
        EntryRecord(
            ticket_number=entry_id,
            visitor_device_id=payload.device_id,
            entry_time=now,
            entrance_id=payload.entrance_id,
            record_source="设备"
        )
    )
    await session.commit()

    return {
        "code": 0,
        "data": {"check_in_id": entry_id, "current_count": 1},
        "msg": "入园成功"
    }


@router.get("/heat")
async def heat():
    snapshot = await get_entry_heat_snapshot()
    total_count = sum(item.get("count", 0) for item in snapshot["areas"])
    return {
        "code": 0,
        "data": HeatResponse(
            overall_heat=snapshot["overall"],
            total_count=total_count,
            areas=snapshot["areas"]
        ).model_dump(),
        "msg": "ok"
    }


@router.get("/recommend")
async def recommend(date: Optional[str] = None):
    result = await get_recommendation(date)
    return {"code": 0, "data": RecommendResponse(**result).model_dump(), "msg": "ok"}


@router.get("/warning")
async def warning(device_id: str, area_id: str):
    snapshot = await get_entry_heat_snapshot()
    area = next((a for a in snapshot["areas"] if a["id"] == area_id), None)
    saturation = area["heat"] if area else 0
    message = "入口拥堵，请留意分流" if saturation >= settings.warning_saturation else "通行顺畅"
    advice = "建议选择其他入口" if saturation >= settings.warning_saturation else "保持游览节奏"
    payload = WarningResponse(
        saturation=saturation,
        wait_time=max(5, int(saturation / 6)),
        message=message,
        advice=advice
    ).model_dump()
    return {"code": 0, "data": payload, "msg": "ok"}


@router.post("/qrcode-check-in")
async def qrcode_check_in(payload: QrCodeCheckInRequest, session: AsyncSession = Depends(get_db)):
    parsed = parse_qrcode_payload(payload.qrcode_payload)
    if not parsed:
        return {"code": 1, "data": {}, "msg": "二维码格式无效"}
    entrance_id, entrance_name, expire_time = parsed

    qr_result = await session.execute(
        select(QrCodeRecord).where(QrCodeRecord.payload == payload.qrcode_payload)
    )
    qr_row = qr_result.scalar_one_or_none()
    now_utc = datetime.utcnow()
    if qr_row and qr_row.expire_time and qr_row.expire_time < now_utc:
        return {"code": 1, "data": {}, "msg": "二维码已过期"}
    if not qr_row and expire_time:
        if expire_time + timedelta(hours=24) < now_utc:
            return {"code": 1, "data": {}, "msg": "二维码已过期"}

    if entrance_id is None and entrance_name:
        entry = await session.execute(
            select(Entrance).where(Entrance.entrance_name == entrance_name)
        )
        entry = entry.scalar_one_or_none()
        if entry:
            entrance_id = entry.entrance_id
    if entrance_id is None:
        return {"code": 1, "data": {}, "msg": "二维码无效"}

    if not qr_row:
        entry = await session.get(Entrance, entrance_id)
        if not entry:
            return {"code": 1, "data": {}, "msg": "二维码无效"}
        session.add(
            QrCodeRecord(
                entrance_id=entrance_id,
                entrance_code=entry.entrance_name,
                payload=payload.qrcode_payload,
                expire_time=(expire_time + timedelta(hours=24)) if expire_time else (now_utc + timedelta(hours=24))
            )
        )

    now = datetime.utcnow() + timedelta(hours=8)
    stat_date = now.date()
    hour_start = now.replace(minute=0, second=0, microsecond=0)
    await _increase_hourly_flow(session, stat_date, hour_start, entrance_id, 1)
    entry = await session.get(Entrance, entrance_id)
    entry_id = f"V-{now.strftime('%Y%m%d%H%M%S')}"
    session.add(
        EntryRecord(
            ticket_number=entry_id,
            visitor_device_id=payload.device_id,
            entry_time=now,
            entrance_id=entrance_id,
            record_source="设备"
        )
    )
    await session.commit()

    return {
        "code": 0,
        "data": {"check_in_id": entry_id, "entrance_name": entry.entrance_name if entry else ""},
        "msg": "入园成功"
    }


@router.get("/entries")
async def entries(session: AsyncSession = Depends(get_db)):
    result = await session.execute(select(Entrance).order_by(Entrance.entrance_id))
    rows = result.scalars().all()
    data = [
        {
            "id": row.entrance_id,
            "name": row.entrance_name,
            "capacity": 1000,
            "status": 1 if _is_active(row.status) else 0
        }
        for row in rows
        if _is_active(row.status)
    ]
    return {"code": 0, "data": {"entries": data}, "msg": "ok"}

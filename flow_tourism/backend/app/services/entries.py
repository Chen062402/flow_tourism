from typing import Optional, Union

from sqlalchemy import select, func, delete

from app.core.database import SessionLocal
from app.models.entry import Entrance
from app.models.entry_record import EntryRecord
from app.models.hourly_aggregation import HourlyAggregation
from app.models.qrcode import QrCodeRecord


DEFAULT_CAPACITY = 1000


def _status_to_label(status: Union[int, str, None]) -> str:
    if isinstance(status, str):
        return status
    return "启用" if status in (1, True, "1") else "停用"


def _capacity_to_device_info(capacity: Optional[int]) -> Optional[str]:
    if not capacity:
        return None
    return f"capacity={capacity}"


def _capacity_from_device_info(device_info: Optional[str]) -> int:
    if not device_info:
        return DEFAULT_CAPACITY
    if "capacity=" in device_info:
        try:
            return int(device_info.split("capacity=", 1)[1].split(";", 1)[0])
        except ValueError:
            return DEFAULT_CAPACITY
    return DEFAULT_CAPACITY


async def list_entries() -> list[Entrance]:
    async with SessionLocal() as session:
        result = await session.execute(select(Entrance).order_by(Entrance.entrance_id))
        return result.scalars().all()


async def create_entry(payload: dict) -> Entrance:
    async with SessionLocal() as session:
        payload = payload.copy()
        payload["status"] = _status_to_label(payload.get("status"))
        capacity = payload.pop("max_capacity", None)
        if "device_info" not in payload:
            payload["device_info"] = _capacity_to_device_info(capacity)
        entry = Entrance(**payload)
        session.add(entry)
        await session.commit()
        await session.refresh(entry)
        return entry


async def update_entry(entry_id: int, payload: dict) -> Optional[Entrance]:
    async with SessionLocal() as session:
        entry = await session.get(Entrance, entry_id)
        if not entry:
            return None
        payload = payload.copy()
        if "status" in payload:
            payload["status"] = _status_to_label(payload.get("status"))
        capacity = payload.pop("max_capacity", None)
        if capacity is not None:
            payload["device_info"] = _capacity_to_device_info(capacity)
        for key, value in payload.items():
            setattr(entry, key, value)
        await session.commit()
        await session.refresh(entry)
        return entry


async def delete_entry(entry_id: int) -> bool:
    async with SessionLocal() as session:
        entry = await session.get(Entrance, entry_id)
        if not entry:
            return False

        # 删除相关的记录
        await session.execute(delete(EntryRecord).where(EntryRecord.entrance_id == entry_id))
        await session.execute(delete(HourlyAggregation).where(HourlyAggregation.entrance_id == entry_id))
        await session.execute(delete(QrCodeRecord).where(QrCodeRecord.entrance_id == entry_id))

        await session.delete(entry)
        await session.commit()
        return True

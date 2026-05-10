from typing import Optional

from sqlalchemy import func, select, or_

from app.core.database import SessionLocal
from app.models.daily_traffic import DailyTraffic
from app.models.entry_record import EntryRecord
from app.models.entry import Entrance


async def get_statistics(dimension: str) -> dict:
    async with SessionLocal() as session:
        if dimension == "month":
            result = await session.execute(
                select(func.date_format(DailyTraffic.date_id, "%Y-%m"), func.sum(DailyTraffic.total_visitors))
                .group_by(func.date_format(DailyTraffic.date_id, "%Y-%m"))
                .order_by(func.date_format(DailyTraffic.date_id, "%Y-%m").desc())
                .limit(6)
            )
            rows = result.all()[::-1]
            return {"series": [{"label": row[0], "value": int(row[1] or 0)} for row in rows]}
        if dimension == "holiday":
            result = await session.execute(
                select(DailyTraffic.date_id, DailyTraffic.total_visitors)
                .where(DailyTraffic.is_holiday == 1)
                .order_by(DailyTraffic.total_visitors.desc())
                .limit(7)
            )
            rows = result.all()
            return {"series": [{"label": row[0].isoformat(), "value": int(row[1] or 0)} for row in rows]}

        result = await session.execute(
            select(DailyTraffic.date_id, DailyTraffic.total_visitors)
            .order_by(DailyTraffic.date_id.desc())
            .limit(7)
        )
        rows = result.all()[::-1]
        return {"series": [{"label": row[0].isoformat(), "value": int(row[1] or 0)} for row in rows]}


async def get_records(keyword: Optional[str]) -> dict:
    async with SessionLocal() as session:
        query = (
            select(EntryRecord, Entrance.entrance_name)
            .join(Entrance, Entrance.entrance_id == EntryRecord.entrance_id, isouter=True)
        )
        if keyword:
            query = query.where(
                or_(
                    Entrance.entrance_name.like(f"%{keyword}%"),
                    func.date_format(EntryRecord.entry_time, "%Y-%m-%d").like(f"%{keyword}%"),
                    EntryRecord.ticket_number.like(f"%{keyword}%"),
                    EntryRecord.visitor_device_id.like(f"%{keyword}%")
                )
            )
        result = await session.execute(
            query.order_by(EntryRecord.entry_time.is_(None), EntryRecord.entry_time.desc()).limit(30)
        )
        rows = result.all()

    records = [
        {
            "check_in_id": row[0].ticket_number or "",
            "entrance_id": row[0].entrance_id,
            "entry_name": row[1] or "",
            "device_id": row[0].visitor_device_id or "-",
            "time": row[0].entry_time.isoformat() if row[0].entry_time else ""
        }
        for row in rows
    ]
    return {"records": records}

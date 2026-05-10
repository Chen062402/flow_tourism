import asyncio
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

from sqlalchemy import delete, select

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.core.database import SessionLocal, engine
from app.models.daily_traffic import DailyTraffic
from app.models.entry import Entrance
from app.models.entry_record import EntryRecord
from app.models.hourly_aggregation import HourlyAggregation

START_DATE = date(2026, 4, 22)
END_DATE = date(2026, 4, 23)

ENTRANCE_WEIGHTS = [
    ("南门", 0.30),
    ("西门", 0.15),
    ("东门", 0.55)
]

HOURS = list(range(8, 19))
HOUR_WEIGHTS = [
    0.07,
    0.09,
    0.20,
    0.14,
    0.06,
    0.09,
    0.16,
    0.10,
    0.05,
    0.03,
    0.01
]

BATCH_SIZE = 1000


def distribute_counts(total: int, weights: list[float]) -> list[int]:
    if total <= 0:
        return [0 for _ in weights]
    raw = [total * weight for weight in weights]
    base = [int(value) for value in raw]
    remainder = total - sum(base)
    if remainder <= 0:
        return base
    fractions = [value - int(value) for value in raw]
    order = sorted(range(len(weights)), key=lambda i: fractions[i], reverse=True)
    idx = 0
    while remainder > 0:
        base[order[idx % len(order)]] += 1
        remainder -= 1
        idx += 1
    return base


async def ensure_entrances(session) -> dict[str, int]:
    names = [name for name, _ in ENTRANCE_WEIGHTS]
    existing = await session.execute(select(Entrance).where(Entrance.entrance_name.in_(names)))
    mapping = {row.entrance_name: row.entrance_id for row in existing.scalars()}
    for name in names:
        if name not in mapping:
            entrance = Entrance(entrance_name=name, status="启用", device_info="")
            session.add(entrance)
            await session.flush()
            mapping[name] = entrance.entrance_id
    return mapping


async def main() -> None:
    start_dt = datetime.combine(START_DATE, time.min)
    end_dt_exclusive = datetime.combine(END_DATE + timedelta(days=1), time.min)

    async with SessionLocal() as session:
        entrance_ids = await ensure_entrances(session)

        rows = await session.execute(
            select(DailyTraffic).where(
                DailyTraffic.date_id >= START_DATE,
                DailyTraffic.date_id <= END_DATE
            ).order_by(DailyTraffic.date_id)
        )
        daily_rows = list(rows.scalars())
        if not daily_rows:
            raise ValueError("daily_traffic has no data in the requested range")

        await session.execute(
            delete(EntryRecord).where(
                EntryRecord.entry_time >= start_dt,
                EntryRecord.entry_time < end_dt_exclusive
            )
        )
        await session.execute(
            delete(HourlyAggregation).where(
                HourlyAggregation.hour_start >= start_dt,
                HourlyAggregation.hour_start < end_dt_exclusive
            )
        )

        hourly_rows: list[dict] = []
        entry_rows: list[dict] = []
        counters: dict[tuple[date, int], int] = {}

        for daily in daily_rows:
            total = int(daily.total_visitors or 0)
            hour_counts = distribute_counts(total, HOUR_WEIGHTS)
            for hour_idx, hour in enumerate(HOURS):
                hour_total = hour_counts[hour_idx]
                hour_start = datetime.combine(daily.date_id, time(hour, 0, 0))
                entrance_counts = distribute_counts(
                    hour_total,
                    [weight for _, weight in ENTRANCE_WEIGHTS]
                )
                for (entrance_name, _), people_count in zip(ENTRANCE_WEIGHTS, entrance_counts):
                    entrance_id = entrance_ids[entrance_name]
                    hourly_rows.append(
                        {
                            "hour_start": hour_start,
                            "entrance_id": entrance_id,
                            "people_count": people_count
                        }
                    )
                    if people_count <= 0:
                        continue
                    for i in range(people_count):
                        offset = int(i * 3600 / people_count)
                        entry_time = hour_start + timedelta(seconds=offset)
                        key = (daily.date_id, entrance_id)
                        counters[key] = counters.get(key, 0) + 1
                        seq = counters[key]
                        entry_rows.append(
                            {
                                "ticket_number": f"T{daily.date_id:%Y%m%d}{entrance_id:02d}{seq:06d}",
                                "visitor_device_id": f"D{daily.date_id:%Y%m%d}{entrance_id:02d}{seq:06d}",
                                "entry_time": entry_time,
                                "entrance_id": entrance_id,
                                "record_source": "sim"
                            }
                        )
                        if len(entry_rows) >= BATCH_SIZE:
                            await session.execute(EntryRecord.__table__.insert(), entry_rows)
                            entry_rows.clear()

                if len(hourly_rows) >= BATCH_SIZE:
                    await session.execute(HourlyAggregation.__table__.insert(), hourly_rows)
                    hourly_rows.clear()

        if hourly_rows:
            await session.execute(HourlyAggregation.__table__.insert(), hourly_rows)
        if entry_rows:
            await session.execute(EntryRecord.__table__.insert(), entry_rows)

        await session.commit()

        print(f"generated_entry_record_dates: {START_DATE} to {END_DATE}")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())

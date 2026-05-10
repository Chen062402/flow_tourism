import asyncio
import sys
from pathlib import Path
from sqlalchemy import select, func

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.core.database import SessionLocal
from app.models.daily_traffic import DailyTraffic
from app.models.forecast import Forecast
from app.models.holiday_config import HolidayConfig


async def main():
    async with SessionLocal() as session:
        dt = await session.execute(select(func.min(DailyTraffic.date_id), func.max(DailyTraffic.date_id)))
        fr = await session.execute(select(func.min(Forecast.target_date), func.max(Forecast.target_date)))
        hc = await session.execute(select(func.min(HolidayConfig.holiday_date), func.max(HolidayConfig.holiday_date)))
        print("daily_traffic", dt.first())
        print("forecast", fr.first())
        print("holiday_config", hc.first())


if __name__ == "__main__":
    asyncio.run(main())

from datetime import datetime
from typing import Optional

import requests
from sqlalchemy import select, text

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.external_weather import ExternalWeather


def _fetch_openweather_daily() -> list[dict]:
    if not settings.openweather_api_key:
        return []
    url = "https://api.openweathermap.org/data/3.0/onecall"
    params = {
        "lat": settings.openweather_lat,
        "lon": settings.openweather_lon,
        "units": settings.openweather_units,
        "appid": settings.openweather_api_key,
        "exclude": "minutely,hourly,alerts"
    }
    resp = requests.get(url, params=params, timeout=10)
    resp.raise_for_status()
    data = resp.json() or {}
    return data.get("daily", [])


def _to_celsius(value: Optional[float]) -> Optional[float]:
    if value is None:
        return None
    return float(value)


async def fetch_and_store_external_weather() -> int:
    daily = _fetch_openweather_daily()
    if not daily:
        return 0
    async with SessionLocal() as session:
        await session.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS external_weather (
                    id bigint not null auto_increment primary key,
                    forecast_date date not null,
                    weather_main varchar(20) default null,
                    weather_desc varchar(50) default null,
                    temp_high decimal(5,2) default null,
                    temp_low decimal(5,2) default null,
                    source varchar(30) default 'openweathermap',
                    fetched_at datetime default current_timestamp,
                    unique key uk_forecast_date (forecast_date),
                    key idx_forecast_date (forecast_date)
                )
                """
            )
        )
        count = 0
        for item in daily:
            date_value = datetime.utcfromtimestamp(int(item.get("dt"))).date()
            temps = item.get("temp") or {}
            weather_item = (item.get("weather") or [{}])[0] or {}
            row = ExternalWeather(
                forecast_date=date_value,
                weather_main=weather_item.get("main"),
                weather_desc=weather_item.get("description"),
                temp_high=_to_celsius(temps.get("max")),
                temp_low=_to_celsius(temps.get("min")),
                source="openweathermap",
                fetched_at=datetime.utcnow()
            )
            existing = await session.execute(
                select(ExternalWeather).where(ExternalWeather.forecast_date == date_value)
            )
            existing_row = existing.scalar_one_or_none()
            if existing_row:
                existing_row.weather_main = row.weather_main
                existing_row.weather_desc = row.weather_desc
                existing_row.temp_high = row.temp_high
                existing_row.temp_low = row.temp_low
                existing_row.source = row.source
                existing_row.fetched_at = row.fetched_at
            else:
                session.add(row)
            count += 1
        await session.commit()
        return count

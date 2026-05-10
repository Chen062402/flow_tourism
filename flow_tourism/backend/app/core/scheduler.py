from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.core.config import settings
from app.services.external_weather import fetch_and_store_external_weather
from app.services.realtime import refresh_cache

scheduler = AsyncIOScheduler()


def start_scheduler():
    if scheduler.running:
        return
    scheduler.add_job(refresh_cache, "interval", minutes=5, id="refresh_cache", replace_existing=True)
    if settings.openweather_api_key:
        scheduler.add_job(
            fetch_and_store_external_weather,
            "interval",
            hours=6,
            id="external_weather",
            replace_existing=True
        )
    scheduler.start()

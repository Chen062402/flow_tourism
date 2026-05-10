from app.models.admin import AdminUser
from app.models.daily_traffic import DailyTraffic
from app.models.hourly_aggregation import HourlyAggregation
from app.models.entry_record import EntryRecord
from app.models.forecast import Forecast
from app.models.schedule_suggestion import ScheduleSuggestion
from app.models.holiday_config import HolidayConfig
from app.models.qrcode import QrCodeRecord
from app.models.entry import Entrance
from app.models.external_weather import ExternalWeather

__all__ = [
    "AdminUser",
    "DailyTraffic",
    "HourlyAggregation",
    "EntryRecord",
    "Forecast",
    "ScheduleSuggestion",
    "HolidayConfig",
    "Entrance",
    "QrCodeRecord",
    "ExternalWeather"
]

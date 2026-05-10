from datetime import date as dt_date, datetime
from typing import Optional

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class ExternalWeather(Base):
    __tablename__ = "external_weather"

    id= Column(primary_key=True, autoincrement=True)
    forecast_date= Column(Date, unique=True, index=True)
    weather_main= Column(String(20), default=None, nullable=True)
    weather_desc= Column(String(50), default=None, nullable=True)
    temp_high= Column(Float, default=None, nullable=True)
    temp_low= Column(Float, default=None, nullable=True)
    source= Column(String(30), default="openweathermap")
    fetched_at= Column(DateTime, default=datetime.utcnow)

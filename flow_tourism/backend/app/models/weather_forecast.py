from datetime import date as dt_date

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class WeatherForecast(Base):
    __tablename__ = "weather_forecast"

    id= Column(primary_key=True, autoincrement=True)
    date= Column(Date, unique=True, index=True)
    weather= Column(String(32))
    temp_high= Column(Float)
    temp_low= Column(Float)
    is_holiday= Column(Integer, default=0)

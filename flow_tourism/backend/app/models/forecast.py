from datetime import date as dt_date, datetime
from typing import Optional

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class Forecast(Base):
    __tablename__ = "forecast"

    forecast_id = Column(Integer, primary_key=True, autoincrement=True)
    target_date = Column(Date, index=True)
    predicted_visitors = Column(Integer)
    forecast_granularity = Column(String(10), default="day")
    model_version = Column(String(30), default=None, nullable=True)
    create_time = Column(DateTime, default=datetime.utcnow)

from datetime import date as dt_date, datetime
from typing import Optional

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class DailyTraffic(Base):
    __tablename__ = "daily_traffic"

    date_id= Column(Date, primary_key=True)
    total_visitors= Column(Integer)
    weather= Column(String(20), default=None, nullable=True)
    high_temp= Column(Float, default=None, nullable=True)
    low_temp= Column(Float, default=None, nullable=True)
    is_holiday= Column(Integer, default=0)
    day_of_week= Column(Integer)
    create_time= Column(DateTime, default=datetime.utcnow)
    update_time= Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

from datetime import date, datetime
from typing import Optional

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class CheckInRecord(Base):
    __tablename__ = "check_in_records"

    id= Column(primary_key=True, autoincrement=True)
    check_in_id= Column(String(64), unique=True, index=True)
    visitor_id= Column(String(32), index=True, nullable=True)
    entrance_id= Column(Integer, index=True)
    area_id= Column(Integer, index=True, nullable=True)
    device_id= Column(String(64), index=True)
    qrcode_id= Column(String(128), nullable=True)
    check_in_time= Column(DateTime, nullable=True)
    check_in_date= Column(Date, index=True, nullable=True)
    check_in_hour= Column(Integer, index=True, nullable=True)
    visitor_count= Column(Integer, nullable=True)
    weather_id= Column(Integer, nullable=True)
    is_holiday= Column(Integer, nullable=True)
    create_time= Column(DateTime, default=datetime.utcnow, nullable=True)
    created_at= Column(DateTime, default=datetime.utcnow)

from datetime import date as dt_date, datetime
from typing import Optional

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class HolidayConfig(Base):
    __tablename__ = "holiday_config"

    holiday_id= Column(primary_key=True, autoincrement=True)
    holiday_date= Column(Date, unique=True, index=True)
    holiday_name= Column(String(50))
    holiday_type= Column(String(20), default="法定节假日")
    is_off_day= Column(Boolean, default=True)
    description= Column(Text, default=None, nullable=True)
    create_time= Column(DateTime, default=datetime.utcnow)
    update_time= Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

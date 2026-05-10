from datetime import date as dt_date, datetime
from typing import Optional

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class ScheduleSuggestion(Base):
    __tablename__ = "schedule_suggestion"

    suggestion_id = Column(Integer, primary_key=True, autoincrement=True)
    target_date = Column(Date, index=True)
    suggestion_text = Column(Text)
    suggestion_level = Column(String(10), default="中")
    status = Column(Integer, default=0)
    execute_time = Column(DateTime, default=None, nullable=True)
    related_forecast_id = Column(Integer, index=True, nullable=True)
    create_time = Column(DateTime, default=datetime.utcnow)
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

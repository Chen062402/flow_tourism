from datetime import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class ScheduleAdvice(Base):
    __tablename__ = "schedule_advices"

    id= Column(primary_key=True, autoincrement=True)
    title= Column(String(64))
    description= Column(String(255))
    priority= Column(String(16))
    effect= Column(String(128))
    created_at= Column(DateTime, default=datetime.utcnow)

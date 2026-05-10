from datetime import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class HourlyAggregation(Base):
    __tablename__ = "hourly_aggregation"

    id = Column(Integer, primary_key=True, autoincrement=True)
    hour_start = Column(DateTime, index=True)
    entrance_id = Column(Integer, index=True)
    people_count = Column(Integer, default=0)
    update_time = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

from datetime import datetime
from typing import Optional

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class EntryRecord(Base):
    __tablename__ = "entry_record"

    record_id = Column(Integer, primary_key=True, autoincrement=True)
    ticket_number = Column(String(50), default=None, nullable=True)
    visitor_device_id = Column(String(100), default=None, nullable=True)
    entry_time = Column(DateTime)
    entrance_id = Column(Integer, index=True)
    record_source = Column(String(20), default=None, nullable=True)
    create_time = Column(DateTime, default=datetime.utcnow)

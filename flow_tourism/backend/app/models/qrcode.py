from datetime import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class QrCodeRecord(Base):
    __tablename__ = "qrcode"

    id = Column(Integer, primary_key=True, autoincrement=True)
    entrance_id = Column(Integer, index=True)
    entrance_code = Column(String(64))
    payload = Column(String(128), unique=True, index=True)
    expire_time = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)

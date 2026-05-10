from datetime import datetime
from typing import Optional

from sqlalchemy import Column, Integer, String, Text, DateTime

from app.core.database import Base


class Entrance(Base):
    __tablename__ = "entrance"

    entrance_id = Column(Integer, primary_key=True, autoincrement=True)
    entrance_name = Column(String(50))
    status = Column(String(20), default="启用")
    device_info = Column(String(100), nullable=True)
    qr_code_url = Column(Text, nullable=True)
    qr_code_content = Column(Text, nullable=True)
    qr_code_generated_at = Column(DateTime, nullable=True)
    create_time = Column(DateTime, default=datetime.utcnow)
    update_time= Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

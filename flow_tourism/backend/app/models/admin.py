from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean

from app.core.database import Base


class AdminUser(Base):
    __tablename__ = "admin_users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, index=True)
    password_hash = Column(String(255))
    role = Column(String(50), default="manager")

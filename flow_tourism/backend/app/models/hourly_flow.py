from datetime import date as dt_date

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class HourlyFlow(Base):
    __tablename__ = "hourly_flow"

    id= Column(primary_key=True, autoincrement=True)
    date= Column(Date, index=True)
    hour= Column(Integer, index=True)
    visitor_count= Column(Integer)
    entrance_id= Column(Integer, index=True)
    area_id= Column(Integer, index=True)

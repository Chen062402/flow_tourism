from datetime import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class DispatchSuggestion(Base):
    __tablename__ = "dispatch_suggestion"

    id= Column(primary_key=True, autoincrement=True)
    forecast_id= Column(Integer, index=True)
    suggestion_content= Column(Text)
    priority= Column(Integer, default=2)
    status= Column(Integer, default=0)
    create_time= Column(DateTime, default=datetime.utcnow)
    update_time= Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

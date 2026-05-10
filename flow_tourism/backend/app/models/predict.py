from datetime import date

from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class ForecastResult(Base):
    __tablename__ = "forecast_results"

    id= Column(primary_key=True, autoincrement=True)
    forecast_date= Column(Date, index=True)
    predicted= Column(Float)
    lower_bound= Column(Float)
    upper_bound= Column(Float)
    mae= Column(Float)
    rmse= Column(Float)
    mape= Column(Float)

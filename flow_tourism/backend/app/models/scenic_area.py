from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Date, Time, Boolean


from app.core.database import Base


class ScenicArea(Base):
    __tablename__ = "scenic_area"

    id= Column(primary_key=True, autoincrement=True)
    area_name= Column(String(64))
    max_capacity= Column(Integer, default=1000)
    current_visitor= Column(Integer, default=0)
    saturation= Column(Integer, default=0)

from typing import List, Dict, Any, Optional
from pydantic import BaseModel


class CheckInRequest(BaseModel):
    entrance_id: int
    device_id: str
    timestamp: Optional[str] = None


class QrCodeCheckInRequest(BaseModel):
    qrcode_payload: str
    device_id: str


class HeatResponse(BaseModel):
    overall_heat: int
    total_count: int
    areas: List[Dict[str, Any]]


class RecommendResponse(BaseModel):
    series: List[Dict[str, Any]]
    recommend_range: str
    peak_hour: str
    tip: str


class WarningResponse(BaseModel):
    saturation: int
    wait_time: int
    message: str
    advice: str

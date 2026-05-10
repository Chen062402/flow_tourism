from typing import Optional, List, Dict, Any

from pydantic import BaseModel, ConfigDict


class DashboardResponse(BaseModel):
    trend: List[dict]
    area_distribution: List[dict]
    hour_heat: List[dict]
    forecast_compare: List[dict]
    cards: Dict[str, Any]


class DashboardStatsResponse(BaseModel):
    trend: List[dict]
    area_distribution: List[dict]
    hour_heat: List[dict]
    forecast_compare: List[dict]


class RealTimeResponse(BaseModel):
    areas: List[dict]
    trend: List[dict]
    forecast_compare: List[dict] = []
    weather_flow: List[dict] = []
    temp_flow_corr: List[dict] = []
    flow_trend: List[dict] = []
    temp_flow_bins: List[dict] = []


class PredictRequest(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    model_param: Optional[str] = None


class PredictResponse(BaseModel):
    series: List[dict]
    metrics: List[dict]
    records: List[dict]


class PredictTaskResponse(BaseModel):
    task_id: str
    status: str
    created_at: str
    finished_at: Optional[str] = None
    error: Optional[str] = None
    result: Optional[dict] = None


class PredictCompareResponse(BaseModel):
    series: List[dict]


class ScheduleResponse(BaseModel):
    items: List[dict]


class DispatchSuggestionRequest(BaseModel):
    forecast_id: Optional[int] = None
    target_date: Optional[str] = None


class DispatchSuggestionBatchRequest(BaseModel):
    start_date: Optional[str] = None
    end_date: Optional[str] = None


class DispatchSuggestionCreateRequest(BaseModel):
    target_date: str
    suggestion_text: str
    suggestion_level: str


class DispatchSuggestionUpdateRequest(BaseModel):
    status: Optional[int] = None
    suggestion_text: Optional[str] = None
    suggestion_level: Optional[str] = None
    target_date: Optional[str] = None


class DispatchSuggestionResponse(BaseModel):
    id: int
    forecast_id: int
    target_date: str
    suggestion_content: str
    suggestion_level: str
    status: int
    execute_time: Optional[str] = None
    create_time: str


class StatisticsResponse(BaseModel):
    series: List[dict]


class RecordsResponse(BaseModel):
    records: List[dict]


class ConfigRequest(BaseModel):
    name: str
    warning: int
    window: str
    roles: str


class EntryRequest(BaseModel):
    entrance_name: str
    max_capacity: int
    status: int
    device_info: Optional[str] = None


class EntryResponse(BaseModel):
    id: int
    entrance_name: str
    max_capacity: int
    status: int
    device_info: Optional[str] = None
    qr_code_url: Optional[str] = None
    qr_code_content: Optional[str] = None
    qr_code_generated_at: Optional[str] = None

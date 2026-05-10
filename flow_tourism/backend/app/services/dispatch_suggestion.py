from datetime import date, datetime, timedelta
from typing import Optional

from sqlalchemy import delete, select

from app.core.database import SessionLocal
from app.models.daily_traffic import DailyTraffic
from app.models.external_weather import ExternalWeather
from app.models.forecast import Forecast
from app.models.holiday_config import HolidayConfig
from app.models.schedule_suggestion import ScheduleSuggestion


LEVEL_HIGH = "高"
LEVEL_MEDIUM = "中"
LEVEL_LOW = "低"


def _parse_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).date()
    except ValueError:
        return None


def _today_cn() -> date:
    return (datetime.utcnow() + timedelta(hours=8)).date()


def _is_weather_match(weather: str, keywords: tuple[str, ...]) -> bool:
    return any(key in weather for key in keywords)


async def generate_suggestions(forecast_id: int) -> list[ScheduleSuggestion]:
    async with SessionLocal() as session:
        forecast = await session.get(Forecast, forecast_id)
        if not forecast:
            return []
        weather_row = await session.execute(
            select(ExternalWeather).where(ExternalWeather.forecast_date == forecast.target_date)
        )
        weather = weather_row.scalar_one_or_none()
        daily_row = await session.execute(
            select(DailyTraffic).where(DailyTraffic.date_id == forecast.target_date)
        )
        daily = daily_row.scalar_one_or_none()
        holiday_row = await session.execute(
            select(HolidayConfig).where(HolidayConfig.holiday_date == forecast.target_date)
        )
        holiday = holiday_row.scalar_one_or_none()

        forecast_value = int(forecast.predicted_visitors or 0)
        raw_weather = (
            (weather.weather_main if weather else None)
            or (weather.weather_desc if weather else None)
            or (daily.weather if daily else None)
            or ""
        )
        is_holiday = bool(holiday and holiday.is_off_day) or bool(daily and daily.is_holiday == 1)

        suggestions_payload = []

        if forecast_value >= 35000:
            suggestions_payload.append(
                (LEVEL_HIGH, "客流极限，启动一级应急响应，实行预约限流，增派安保50人。")
            )
        elif forecast_value >= 25000:
            suggestions_payload.append(
                (LEVEL_MEDIUM, "客流高峰，增开全部闸机，启动限流措施，部署机动队10人。")
            )
        elif forecast_value >= 15000:
            suggestions_payload.append(
                (LEVEL_LOW, "客流较高，增派入口引导员，增加广播频次。")
            )

        if _is_weather_match(raw_weather, ("大雨", "暴雨", "雪")) and forecast_value >= 15000:
            suggestions_payload.append(
                (LEVEL_HIGH, "恶劣天气叠加较大客流，暂停户外项目，开放所有室内避雨区。")
            )
        if _is_weather_match(raw_weather, ("中雨", "小雨")) and forecast_value >= 10000:
            suggestions_payload.append(
                (LEVEL_MEDIUM, "雨天客流较大，准备雨具租赁，增加室内休息区座椅。")
            )
        if _is_weather_match(raw_weather, ("中雨", "小雨", "大雨", "暴雨")):
            suggestions_payload.append(
                (LEVEL_LOW, "明日有雨，提醒游客携带雨具，广播注意防滑。")
            )

        if is_holiday and forecast_value >= 35000:
            suggestions_payload.append(
                (LEVEL_HIGH, "节假日极限客流，提前开园，实行分时段预约，暂停线上售票。")
            )
        elif is_holiday and forecast_value >= 20000:
            suggestions_payload.append(
                (LEVEL_MEDIUM, "节假日大客流，延长运营1.5小时，增开临时出口。")
            )

        if forecast_value < 5000:
            suggestions_payload.append(
                (LEVEL_LOW, "客流低，关闭部分闸机，将员工调至其他岗位。")
            )

        if raw_weather == "晴" and forecast_value > 25000:
            suggestions_payload.append(
                (LEVEL_MEDIUM, "天气晴好且客流大，注意防暑降温，增加饮水点。")
            )

        if not suggestions_payload:
            suggestions_payload.append(
                (LEVEL_LOW, "客流整体平稳，维持常规值守与分时巡检。")
            )

        await session.execute(
            delete(ScheduleSuggestion).where(
                ScheduleSuggestion.target_date == forecast.target_date
            )
        )

        suggestions = [
            ScheduleSuggestion(
                target_date=forecast.target_date,
                related_forecast_id=forecast_id,
                suggestion_text=text,
                suggestion_level=level,
                status=0,
            )
            for level, text in suggestions_payload
        ]
        session.add_all(suggestions)
        await session.commit()
        for item in suggestions:
            await session.refresh(item)
        return suggestions


async def generate_suggestions_by_date(target_date: str) -> list[ScheduleSuggestion]:
    parsed_date = _parse_date(target_date)
    if not parsed_date:
        return []
    async with SessionLocal() as session:
        row = await session.execute(
            select(Forecast.forecast_id)
            .where(Forecast.target_date == parsed_date)
            .order_by(Forecast.forecast_id.desc())
            .limit(1)
        )
        forecast_id = row.scalar_one_or_none()
    if not forecast_id:
        return []
    return await generate_suggestions(forecast_id)


async def generate_suggestions_for_range(start_date: Optional[str], end_date: Optional[str]) -> int:
    start = _parse_date(start_date) or (_today_cn() + timedelta(days=1))
    end = _parse_date(end_date) or (_today_cn() + timedelta(days=7))
    if end < start:
        end = start
    async with SessionLocal() as session:
        rows = await session.execute(
            select(Forecast.forecast_id).where(
                Forecast.target_date >= start,
                Forecast.target_date <= end,
            )
        )
        forecast_ids = [row[0] for row in rows]
    total = 0
    for forecast_id in forecast_ids:
        suggestions = await generate_suggestions(forecast_id)
        total += len(suggestions)
    return total


async def list_suggestions(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    level: Optional[str] = None
) -> list[ScheduleSuggestion]:
    async with SessionLocal() as session:
        start = _parse_date(start_date) or (_today_cn() + timedelta(days=1))
        end = _parse_date(end_date) or (_today_cn() + timedelta(days=7))
        if end < start:
            end = start
        query = select(ScheduleSuggestion).where(
            ScheduleSuggestion.target_date >= start,
            ScheduleSuggestion.target_date <= end,
        )
        if level:
            query = query.where(ScheduleSuggestion.suggestion_level == level)
        query = query.order_by(ScheduleSuggestion.target_date.asc(), ScheduleSuggestion.create_time.desc())
        result = await session.execute(query.limit(200))
        return result.scalars().all()


async def update_suggestion_status(suggestion_id: int, status: int) -> Optional[ScheduleSuggestion]:
    async with SessionLocal() as session:
        row = await session.get(ScheduleSuggestion, suggestion_id)
        if not row:
            return None
        row.status = status
        row.execute_time = datetime.utcnow() if status == 1 else None
        row.update_time = datetime.utcnow()
        await session.commit()
        await session.refresh(row)
        return row


async def create_suggestion(
    target_date: date,
    suggestion_text: str,
    suggestion_level: str
) -> ScheduleSuggestion:
    async with SessionLocal() as session:
        row = ScheduleSuggestion(
            target_date=target_date,
            suggestion_text=suggestion_text,
            suggestion_level=suggestion_level,
            status=0,
        )
        session.add(row)
        await session.commit()
        await session.refresh(row)
        return row


async def update_suggestion(
    suggestion_id: int,
    target_date: Optional[date] = None,
    suggestion_text: Optional[str] = None,
    suggestion_level: Optional[str] = None,
    status: Optional[int] = None
) -> Optional[ScheduleSuggestion]:
    async with SessionLocal() as session:
        row = await session.get(ScheduleSuggestion, suggestion_id)
        if not row:
            return None
        if target_date:
            row.target_date = target_date
        if suggestion_text is not None:
            row.suggestion_text = suggestion_text
        if suggestion_level is not None:
            row.suggestion_level = suggestion_level
        if status is not None:
            row.status = status
            row.execute_time = datetime.utcnow() if status == 1 else None
        row.update_time = datetime.utcnow()
        await session.commit()
        await session.refresh(row)
        return row


async def delete_suggestion(suggestion_id: int) -> bool:
    async with SessionLocal() as session:
        row = await session.get(ScheduleSuggestion, suggestion_id)
        if not row:
            return False
        await session.delete(row)
        await session.commit()
        return True

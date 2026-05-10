from datetime import date, datetime, timedelta
from typing import Optional, Tuple

from sqlalchemy import delete, select, func

from app.core.database import SessionLocal
from app.models.daily_traffic import DailyTraffic
from app.models.hourly_aggregation import HourlyAggregation
from app.models.forecast import Forecast
from app.schemas.admin import PredictRequest
from app.spark.forecast_job import run_spark_forecast_async


def _parse_date(value: Optional[str]) -> Optional[date]:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value).date()
    except ValueError:
        return None


def _resolve_range(payload: PredictRequest) -> Tuple[date, date]:
    today = (datetime.utcnow() + timedelta(hours=8)).date()
    start_date = _parse_date(payload.start_date) or (today + timedelta(days=1))
    end_date = _parse_date(payload.end_date) or (start_date + timedelta(days=6))
    if end_date < start_date:
        end_date = start_date
    return start_date, end_date


def _resolve_range_strings(start_date: Optional[str], end_date: Optional[str]) -> Tuple[date, date]:
    today = (datetime.utcnow() + timedelta(hours=8)).date()
    start = _parse_date(start_date) or (today + timedelta(days=1))
    end = _parse_date(end_date) or (start + timedelta(days=6))
    if end < start:
        end = start
    return start, end


def _calc_metrics(samples: list[Tuple[date, int]], weekday_avg: dict[int, int], fallback: int) -> list[dict]:
    if not samples:
        return [
            {"metric": "MAE", "value": "0"},
            {"metric": "RMSE", "value": "0"},
            {"metric": "MAPE", "value": "0%"}
        ]
    errors = []
    abs_errors = []
    abs_pct_errors = []
    for stat_date, actual in samples:
        predicted = weekday_avg.get(stat_date.weekday(), fallback)
        diff = predicted - actual
        errors.append(diff)
        abs_errors.append(abs(diff))
        if actual > 0:
            abs_pct_errors.append(abs(diff) / actual)
    mae = sum(abs_errors) / len(abs_errors)
    rmse = (sum(err * err for err in errors) / len(errors)) ** 0.5
    mape = (sum(abs_pct_errors) / len(abs_pct_errors)) if abs_pct_errors else 0
    return [
        {"metric": "MAE", "value": f"{mae:.1f}"},
        {"metric": "RMSE", "value": f"{rmse:.1f}"},
        {"metric": "MAPE", "value": f"{mape * 100:.1f}%"}
    ]


async def run_forecast(payload: PredictRequest) -> dict:
    if payload.model_param and payload.model_param.lower() in {"spark", "spark_mllib"}:
        start_date, end_date = _resolve_range(payload)
        series, metrics = await run_spark_forecast_async(start_date, end_date)
        return {
            "series": series,
            "metrics": metrics,
            "records": []
        }
    start_date, end_date = _resolve_range(payload)
    records = []
    async with SessionLocal() as session:
        await session.execute(
            delete(Forecast).where(
                Forecast.target_date >= start_date,
                Forecast.target_date <= end_date
            )
        )
        history_start = start_date - timedelta(days=60)
        result = await session.execute(
            select(DailyTraffic.date_id, DailyTraffic.total_visitors)
            .where(DailyTraffic.date_id >= history_start, DailyTraffic.date_id < start_date)
        )
        rows = result.all()

        weekday_buckets: dict[int, list[int]] = {}
        for stat_date, count in rows:
            weekday_buckets.setdefault(stat_date.weekday(), []).append(int(count or 0))
        all_counts = [int(count or 0) for _, count in rows]
        fallback = int(sum(all_counts) / len(all_counts)) if all_counts else 0
        weekday_avg = {
            weekday: int(sum(values) / len(values)) if values else fallback
            for weekday, values in weekday_buckets.items()
        }

        series = []
        cursor = start_date
        while cursor <= end_date:
            predicted = weekday_avg.get(cursor.weekday(), fallback)
            series.append(
                {
                    "date": cursor.isoformat(),
                    "predicted": int(predicted),
                    "lower": int(predicted * 0.9),
                    "upper": int(predicted * 1.1)
                }
            )
            cursor += timedelta(days=1)

        samples = [(row[0], int(row[1] or 0)) for row in rows[-7:]]
        metrics = _calc_metrics(samples, weekday_avg, fallback)

        for item in series:
            forecast_date = datetime.fromisoformat(item["date"]).date()
            actual_result = await session.execute(
                select(DailyTraffic.total_visitors).where(DailyTraffic.date_id == forecast_date)
            )
            actual = int(actual_result.scalar() or 0)
            forecast_value = int(item["predicted"])
            error_rate = 0 if actual == 0 else abs(forecast_value - actual) / actual
            record = Forecast(
                target_date=forecast_date,
                predicted_visitors=forecast_value,
                forecast_granularity="day",
                model_version=payload.model_param
            )
            session.add(record)
            await session.flush()
            records.append(
                {
                    "id": record.forecast_id,
                    "forecast_date": forecast_date.isoformat(),
                    "forecast_value": forecast_value,
                    "actual_value": actual,
                    "error_rate": round(error_rate, 4)
                }
            )
        await session.commit()

    return {
        "series": series,
        "metrics": metrics,
        "records": records
    }


async def get_forecast_snapshot(start_date: Optional[str], end_date: Optional[str]) -> dict:
    start, end = _resolve_range_strings(start_date, end_date)
    async with SessionLocal() as session:
        rows = await session.execute(
            select(Forecast).where(
                Forecast.target_date >= start,
                Forecast.target_date <= end
            ).order_by(Forecast.target_date.asc())
        )
        forecasts = rows.scalars().all()
        actual_rows = await session.execute(
            select(DailyTraffic.date_id, DailyTraffic.total_visitors)
            .where(DailyTraffic.date_id >= start, DailyTraffic.date_id <= end)
        )
        actual_map = {row[0]: int(row[1] or 0) for row in actual_rows}

    series = []
    records = []
    for row in forecasts:
        predicted = int(row.predicted_visitors or 0)
        series.append(
            {
                "date": row.target_date.isoformat(),
                "predicted": predicted,
                "lower": int(predicted * 0.9),
                "upper": int(predicted * 1.1)
            }
        )
        actual = int(actual_map.get(row.target_date, 0))
        error_rate = 0 if actual == 0 else abs(predicted - actual) / actual
        records.append(
            {
                "id": row.forecast_id,
                "forecast_date": row.target_date.isoformat(),
                "forecast_value": predicted,
                "actual_value": actual,
                "error_rate": round(error_rate, 4)
            }
        )

    return {
        "series": series,
        "metrics": [
            {"metric": "MAE", "value": "N/A"},
            {"metric": "RMSE", "value": "N/A"},
            {"metric": "MAPE", "value": "N/A"}
        ],
        "records": records
    }


async def get_forecast_compare(end_date: Optional[str]) -> list[dict]:
    base_date = _parse_date(end_date) or (datetime.utcnow() + timedelta(hours=8)).date()
    start_date = base_date - timedelta(days=6)
    async with SessionLocal() as session:
        forecast_rows = await session.execute(
            select(Forecast).where(
                Forecast.target_date >= start_date,
                Forecast.target_date <= base_date
            )
        )
        forecast_map = {row.target_date: row for row in forecast_rows.scalars().all()}
        actual_rows = await session.execute(
            select(DailyTraffic.date_id, DailyTraffic.total_visitors)
            .where(DailyTraffic.date_id >= start_date, DailyTraffic.date_id <= base_date)
        )
        actual_map = {row[0]: int(row[1] or 0) for row in actual_rows}

    series = []
    for offset in range(7):
        stat_date = start_date + timedelta(days=offset)
        actual = actual_map.get(stat_date, 0)
        forecast = forecast_map.get(stat_date)
        predicted = int(forecast.predicted_visitors) if forecast else 0
        series.append(
            {
                "date": stat_date.isoformat(),
                "predicted": predicted,
                "actual": actual
            }
        )
    return series


async def get_recommendation(date: Optional[str]) -> dict:
    target_date = _parse_date(date) or (datetime.utcnow() + timedelta(hours=8)).date()
    async with SessionLocal() as session:
        result = await session.execute(
            select(func.hour(HourlyAggregation.hour_start), func.sum(HourlyAggregation.people_count))
            .where(
                func.date(HourlyAggregation.hour_start) == target_date,
                func.hour(HourlyAggregation.hour_start) >= 9,
                func.hour(HourlyAggregation.hour_start) <= 18
            )
            .group_by(func.hour(HourlyAggregation.hour_start))
        )
        hour_map = {int(row[0]): int(row[1] or 0) for row in result}

        weather_result = await session.execute(
            select(DailyTraffic.weather).where(DailyTraffic.date_id == target_date)
        )
        condition = weather_result.scalar_one_or_none() or ""

    series = []
    for hour in range(9, 19):
        series.append({"time": f"{hour:02d}:00", "value": int(hour_map.get(hour, 0))})

    peak_hour = ""
    recommend_range = ""
    if series:
        peak_slot = max(series, key=lambda x: x["value"])
        peak_hour = peak_slot["time"]
        min_slot = min(series, key=lambda x: x["value"])
        recommend_range = f"{min_slot['time']}-{int(min_slot['time'][:2]) + 1:02d}:00"

    tip = ""
    if condition:
        if condition in ("雨", "小雨", "中雨", "大雨", "雷阵雨"):
            tip = "今日有雨，建议优先游览室内区域"
        elif condition in ("雪", "小雪", "中雪", "大雪"):
            tip = "今日有雪，注意防滑保暖"
        else:
            tip = f"今日天气：{condition}，合理安排游览"

    return {
        "series": series,
        "recommend_range": recommend_range,
        "peak_hour": peak_hour,
        "tip": tip
    }

from datetime import datetime, timedelta

from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.models.daily_traffic import DailyTraffic
from app.models.hourly_aggregation import HourlyAggregation
from app.models.entry import Entrance
from app.models.forecast import Forecast
from app.services.data_seed import seed_data_if_empty


async def _resolve_base_date(session, today):
    return today


async def _build_forecast_compare(session, today):
    start_date = today - timedelta(days=3)
    end_date = today + timedelta(days=3)
    forecast_rows = await session.execute(
        select(Forecast).where(
            Forecast.target_date >= start_date,
            Forecast.target_date <= end_date
        )
    )
    forecast_map = {row.target_date: row for row in forecast_rows.scalars().all()}

    actual_rows = await session.execute(
        select(DailyTraffic.date_id, DailyTraffic.total_visitors)
        .where(DailyTraffic.date_id >= start_date, DailyTraffic.date_id <= today)
    )
    actual_map = {row[0]: int(row[1] or 0) for row in actual_rows}

    series = []
    for offset in range(7):
        stat_date = start_date + timedelta(days=offset)
        actual = actual_map.get(stat_date) if stat_date <= today else None
        forecast = forecast_map.get(stat_date)
        predicted = int(forecast.predicted_visitors) if forecast else None
        series.append(
            {
                "date": stat_date.isoformat(),
                "predicted": predicted,
                "actual": actual
            }
        )
    return series


async def refresh_cache():
    await seed_data_if_empty()
    return {"overall": 0, "areas": []}


async def get_heat_snapshot():
    return await refresh_cache()


async def get_realtime_detail():
    async with SessionLocal() as session:
        today = (datetime.utcnow() + timedelta(hours=8)).date()
        base_date = await _resolve_base_date(session, today)
        yesterday = base_date - timedelta(days=1)

        hourly_rows = await session.execute(
            select(func.hour(HourlyAggregation.hour_start), func.sum(HourlyAggregation.people_count))
            .where(
                func.date(HourlyAggregation.hour_start) == yesterday,
                func.hour(HourlyAggregation.hour_start) >= 9,
                func.hour(HourlyAggregation.hour_start) <= 18
            )
            .group_by(func.hour(HourlyAggregation.hour_start))
        )
        hour_map = {int(row[0]): int(row[1] or 0) for row in hourly_rows}
        trend = [
            {"time": f"{hour:02d}", "value": hour_map.get(hour, 0)}
            for hour in range(9, 19)
        ]

        daily_rows = await session.execute(
            select(DailyTraffic.date_id, DailyTraffic.total_visitors)
            .order_by(DailyTraffic.date_id.desc())
            .limit(30)
        )
        daily_map = {row[0]: int(row[1] or 0) for row in daily_rows}
        dates_sorted = sorted(daily_map.keys())

        flow_trend = []
        rolling = []
        for stat_date in dates_sorted[-14:]:
            rolling.append(daily_map.get(stat_date, 0))
            window = rolling[-7:]
            flow_trend.append(
                {
                    "date": stat_date.isoformat(),
                    "value": daily_map.get(stat_date, 0),
                    "avg": int(sum(window) / len(window)) if window else 0
                }
            )

        weather_rows = await session.execute(
            select(DailyTraffic.weather, func.avg(DailyTraffic.total_visitors))
            .where(DailyTraffic.weather.isnot(None), DailyTraffic.weather != "")
            .group_by(DailyTraffic.weather)
        )
        weather_flow_series = [
            {"condition": row[0], "value": int(row[1] or 0)} for row in weather_rows
        ]

        temp_rows = await session.execute(
            select(DailyTraffic.high_temp, DailyTraffic.low_temp, DailyTraffic.total_visitors)
        )
        temp_flow_corr = []
        for temp_high, temp_low, flow in temp_rows:
            temp_value = None
            if temp_high is not None and temp_low is not None:
                try:
                    temp_value = (float(temp_high) + float(temp_low)) / 2
                except (TypeError, ValueError):
                    temp_value = None
            elif temp_high is not None:
                try:
                    temp_value = float(temp_high)
                except (TypeError, ValueError):
                    temp_value = None
            elif temp_low is not None:
                try:
                    temp_value = float(temp_low)
                except (TypeError, ValueError):
                    temp_value = None

            if temp_value is None:
                continue
            temp_flow_corr.append({"temp": int(round(temp_value)), "flow": int(flow or 0)})

        temp_bins = [
            {"label": "0-10", "min": 0, "max": 10},
            {"label": "11-15", "min": 11, "max": 15},
            {"label": "16-20", "min": 16, "max": 20},
            {"label": "21-25", "min": 21, "max": 25},
            {"label": "26-30", "min": 26, "max": 30},
            {"label": "31+", "min": 31, "max": 99}
        ]
        temp_buckets = {item["label"]: [] for item in temp_bins}
        for item in temp_flow_corr:
            for temp_bin in temp_bins:
                if temp_bin["min"] <= item["temp"] <= temp_bin["max"]:
                    temp_buckets[temp_bin["label"]].append(item["flow"])
                    break
        temp_flow_bins = []
        for temp_bin in temp_bins:
            values = temp_buckets.get(temp_bin["label"], [])
            value = int(sum(values) / len(values)) if values else 0
            temp_flow_bins.append({"label": temp_bin["label"], "value": value})

        forecast_compare = await _build_forecast_compare(session, today)

        entrance_rows = await session.execute(select(Entrance).order_by(Entrance.entrance_id))
        entrances = entrance_rows.scalars().all()
        entrance_ids = [entry.entrance_id for entry in entrances if entry.status != "停用"]
        if not entrance_ids:
            entrance_ids = [entry.entrance_id for entry in entrances]

        area_rows = await session.execute(
            select(HourlyAggregation.entrance_id, func.sum(HourlyAggregation.people_count))
            .where(
                func.date(HourlyAggregation.hour_start) == yesterday,
                HourlyAggregation.entrance_id.in_(entrance_ids)
            )
            .group_by(HourlyAggregation.entrance_id)
        )
        area_map = {int(row[0]): int(row[1] or 0) for row in area_rows}
        entry_heat = []
        for entry in entrances:
            if entry.entrance_id not in entrance_ids:
                continue
            count_value = int(area_map.get(entry.entrance_id, 0))
            capacity_value = 1000
            heat = 0
            if capacity_value > 0:
                heat = min(100, int((count_value / capacity_value) * 100))
            entry_heat.append(
                {"id": entry.entrance_id, "name": entry.entrance_name, "heat": heat, "count": count_value}
            )

    return {
        "areas": entry_heat,
        "trend": trend,
        "forecast_compare": forecast_compare,
        "weather_flow": weather_flow_series,
        "temp_flow_corr": temp_flow_corr,
        "flow_trend": flow_trend,
        "temp_flow_bins": temp_flow_bins
    }


async def get_entry_heat_snapshot() -> dict:
    async with SessionLocal() as session:
        today = (datetime.utcnow() + timedelta(hours=8)).date()
        base_date = await _resolve_base_date(session, today)
        entrance_rows = await session.execute(select(Entrance).order_by(Entrance.entrance_id))
        entrances = entrance_rows.scalars().all()
        entrance_ids = [entry.entrance_id for entry in entrances if entry.status != "停用"]
        if not entrance_ids:
            entrance_ids = [entry.entrance_id for entry in entrances]

        area_rows = await session.execute(
            select(HourlyAggregation.entrance_id, func.sum(HourlyAggregation.people_count))
            .where(
                func.date(HourlyAggregation.hour_start) == base_date,
                HourlyAggregation.entrance_id.in_(entrance_ids)
            )
            .group_by(HourlyAggregation.entrance_id)
        )
        area_map = {int(row[0]): int(row[1] or 0) for row in area_rows}

        areas = []
        for entry in entrances:
            if entry.entrance_id not in entrance_ids:
                continue
            count_value = int(area_map.get(entry.entrance_id, 0))
            capacity_value = 1000
            heat = 0
            if capacity_value > 0:
                heat = min(100, int((count_value / capacity_value) * 100))
            areas.append(
                {"id": entry.entrance_id, "name": entry.entrance_name, "heat": heat, "count": count_value}
            )

        overall = int(sum(item["heat"] for item in areas) / len(areas)) if areas else 0
        return {"overall": overall, "areas": areas}

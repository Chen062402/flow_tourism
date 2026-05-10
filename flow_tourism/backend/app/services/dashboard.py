from datetime import datetime, timedelta

from sqlalchemy import func, select

from app.core.database import SessionLocal
from app.models.daily_traffic import DailyTraffic
from app.models.hourly_aggregation import HourlyAggregation
from app.models.entry import Entrance
from app.models.forecast import Forecast

HOURS = list(range(9, 19))


async def _resolve_base_date(session, today):
    return today


async def _build_forecast_compare(session, end_date):
    start_date = end_date - timedelta(days=6)
    forecast_rows = await session.execute(
        select(Forecast).where(
            Forecast.target_date >= start_date,
            Forecast.target_date <= end_date
        )
    )
    forecast_map = {row.target_date: row for row in forecast_rows.scalars().all()}

    actual_rows = await session.execute(
        select(DailyTraffic.date_id, DailyTraffic.total_visitors)
        .where(DailyTraffic.date_id >= start_date, DailyTraffic.date_id <= end_date)
    )
    actual_map = {row[0]: int(row[1] or 0) for row in actual_rows}

    series = []
    for offset in range(7):
        stat_date = start_date + timedelta(days=offset)
        actual = actual_map.get(stat_date, 0)
        forecast = forecast_map.get(stat_date)
        predicted = int(forecast.predicted_visitors) if forecast else actual
        series.append(
            {
                "date": stat_date.isoformat(),
                "predicted": predicted,
                "actual": actual
            }
        )
    return series


async def get_dashboard_charts() -> dict:
    async with SessionLocal() as session:
        today = (datetime.utcnow() + timedelta(hours=8)).date()
        base_date = await _resolve_base_date(session, today)
        yesterday = base_date - timedelta(days=1)
        week_start = base_date - timedelta(days=6)

        today_rows = await session.execute(
            select(func.hour(HourlyAggregation.hour_start), func.sum(HourlyAggregation.people_count))
            .where(
                func.date(HourlyAggregation.hour_start) == base_date,
                func.hour(HourlyAggregation.hour_start) >= 9,
                func.hour(HourlyAggregation.hour_start) <= 18
            )
            .group_by(func.hour(HourlyAggregation.hour_start))
        )
        today_map = {int(row[0]): int(row[1] or 0) for row in today_rows}

        yesterday_rows = await session.execute(
            select(func.hour(HourlyAggregation.hour_start), func.sum(HourlyAggregation.people_count))
            .where(
                func.date(HourlyAggregation.hour_start) == yesterday,
                func.hour(HourlyAggregation.hour_start) >= 9,
                func.hour(HourlyAggregation.hour_start) <= 18
            )
            .group_by(func.hour(HourlyAggregation.hour_start))
        )
        yesterday_map = {int(row[0]): int(row[1] or 0) for row in yesterday_rows}

        week_rows = await session.execute(
            select(func.hour(HourlyAggregation.hour_start), func.avg(HourlyAggregation.people_count))
            .where(
                func.date(HourlyAggregation.hour_start) >= week_start,
                func.date(HourlyAggregation.hour_start) <= base_date,
                func.hour(HourlyAggregation.hour_start) >= 9,
                func.hour(HourlyAggregation.hour_start) <= 18
            )
            .group_by(func.hour(HourlyAggregation.hour_start))
        )
        week_map = {int(row[0]): int(row[1] or 0) for row in week_rows}

        trend = []
        for hour in HOURS:
            trend.append(
                {
                    "hour": f"{hour:02d}",
                    "today": today_map.get(hour, 0),
                    "yesterday": yesterday_map.get(hour, 0),
                    "week_avg": week_map.get(hour, 0)
                }
            )

        entry_rows = await session.execute(select(Entrance).order_by(Entrance.entrance_id))
        entries = entry_rows.scalars().all()
        active_ids = [entry.entrance_id for entry in entries if entry.status != "停用"]
        if not active_ids:
            active_ids = [entry.entrance_id for entry in entries]

        area_rows = await session.execute(
            select(HourlyAggregation.entrance_id, func.sum(HourlyAggregation.people_count))
            .where(
                func.date(HourlyAggregation.hour_start) == base_date,
                HourlyAggregation.entrance_id.in_(active_ids)
            )
            .group_by(HourlyAggregation.entrance_id)
        )
        area_map = {int(row[0]): int(row[1] or 0) for row in area_rows}
        area_distribution = [
            {"name": entry.entrance_name, "value": int(area_map.get(entry.entrance_id, 0))}
            for entry in entries
            if entry.entrance_id in active_ids
        ]

        hour_heat = []
        max_value = max((item["today"] for item in trend), default=0)
        for hour in HOURS:
            value = today_map.get(hour, 0)
            saturation = int((value / max_value) * 100) if max_value else 0
            hour_heat.append({"hour": f"{hour:02d}", "value": value, "saturation": saturation})

        forecast_compare = await _build_forecast_compare(session, base_date)

    return {
        "trend": trend,
        "area_distribution": area_distribution,
        "hour_heat": hour_heat,
        "forecast_compare": forecast_compare
    }


async def get_dashboard_stats(dimension: str) -> dict:
    async with SessionLocal() as session:
        today = (datetime.utcnow() + timedelta(hours=8)).date()
        base_date = await _resolve_base_date(session, today)
        if dimension == "week":
            start = base_date - timedelta(days=6)
            end = base_date + timedelta(days=1)
            prev_start = start - timedelta(days=7)
            prev_end = start - timedelta(days=1)
            avg_start = start - timedelta(days=28)
            trend_label = [(start + timedelta(days=offset)).isoformat() for offset in range(7)]

            today_rows = await session.execute(
                select(DailyTraffic.date_id, DailyTraffic.total_visitors)
                .where(DailyTraffic.date_id >= start, DailyTraffic.date_id < end)
            )
            today_map = {row[0].isoformat(): int(row[1] or 0) for row in today_rows}

            prev_rows = await session.execute(
                select(DailyTraffic.date_id, DailyTraffic.total_visitors)
                .where(DailyTraffic.date_id >= prev_start, DailyTraffic.date_id <= prev_end)
            )
            prev_map = {row[0].isoformat(): int(row[1] or 0) for row in prev_rows}

            avg_rows = await session.execute(
                select(DailyTraffic.date_id, DailyTraffic.total_visitors)
                .where(DailyTraffic.date_id >= avg_start, DailyTraffic.date_id < end)
            )
            avg_map = {}
            for row in avg_rows:
                key = row[0].isoformat()[-5:]
                avg_map.setdefault(key, []).append(int(row[1] or 0))

            trend = []
            for label in trend_label:
                key = label[-5:]
                values = avg_map.get(key, [])
                week_avg = int(sum(values) / len(values)) if values else 0
                trend.append(
                    {
                        "label": label,
                        "today": today_map.get(label, 0),
                        "yesterday": prev_map.get(label, 0),
                        "week_avg": week_avg
                    }
                )
            area_range_start = start
        elif dimension == "month":
            start = base_date.replace(day=1)
            end = base_date + timedelta(days=1)
            prev_month_end = start - timedelta(days=1)
            prev_start = prev_month_end.replace(day=1)
            avg_start = start - timedelta(days=90)
            days = (base_date - start).days + 1
            trend_label = [(start + timedelta(days=offset)).isoformat() for offset in range(days)]

            today_rows = await session.execute(
                select(DailyTraffic.date_id, DailyTraffic.total_visitors)
                .where(DailyTraffic.date_id >= start, DailyTraffic.date_id < end)
            )
            today_map = {row[0].isoformat(): int(row[1] or 0) for row in today_rows}

            prev_rows = await session.execute(
                select(DailyTraffic.date_id, DailyTraffic.total_visitors)
                .where(DailyTraffic.date_id >= prev_start, DailyTraffic.date_id <= prev_month_end)
            )
            prev_map = {row[0].isoformat(): int(row[1] or 0) for row in prev_rows}

            avg_rows = await session.execute(
                select(DailyTraffic.date_id, DailyTraffic.total_visitors)
                .where(DailyTraffic.date_id >= avg_start, DailyTraffic.date_id < end)
            )
            avg_map = {}
            for row in avg_rows:
                key = row[0].isoformat()[-2:]
                avg_map.setdefault(key, []).append(int(row[1] or 0))

            trend = []
            for label in trend_label:
                key = label[-2:]
                values = avg_map.get(key, [])
                week_avg = int(sum(values) / len(values)) if values else 0
                trend.append(
                    {
                        "label": label,
                        "today": today_map.get(label, 0),
                        "yesterday": prev_map.get(label, 0),
                        "week_avg": week_avg
                    }
                )
            area_range_start = start
        else:
            yesterday = base_date - timedelta(days=1)
            week_start = base_date - timedelta(days=7)
            today_rows = await session.execute(
                select(func.hour(HourlyAggregation.hour_start), func.sum(HourlyAggregation.people_count))
                .where(
                    func.date(HourlyAggregation.hour_start) == base_date,
                    func.hour(HourlyAggregation.hour_start) >= 9,
                    func.hour(HourlyAggregation.hour_start) <= 18
                )
                .group_by(func.hour(HourlyAggregation.hour_start))
            )
            today_map = {int(row[0]): int(row[1] or 0) for row in today_rows}

            yesterday_rows = await session.execute(
                select(func.hour(HourlyAggregation.hour_start), func.sum(HourlyAggregation.people_count))
                .where(
                    func.date(HourlyAggregation.hour_start) == yesterday,
                    func.hour(HourlyAggregation.hour_start) >= 9,
                    func.hour(HourlyAggregation.hour_start) <= 18
                )
                .group_by(func.hour(HourlyAggregation.hour_start))
            )
            yesterday_map = {int(row[0]): int(row[1] or 0) for row in yesterday_rows}

            hourly_counts = (
                select(
                    func.date(HourlyAggregation.hour_start).label("stat_date"),
                    func.hour(HourlyAggregation.hour_start).label("stat_hour"),
                    func.sum(HourlyAggregation.people_count).label("cnt")
                )
                .where(
                    func.date(HourlyAggregation.hour_start) >= week_start,
                    func.date(HourlyAggregation.hour_start) <= base_date,
                    func.hour(HourlyAggregation.hour_start) >= 9,
                    func.hour(HourlyAggregation.hour_start) <= 18
                )
                .group_by(func.date(HourlyAggregation.hour_start), func.hour(HourlyAggregation.hour_start))
                .subquery()
            )
            week_rows = await session.execute(
                select(hourly_counts.c.stat_hour, func.avg(hourly_counts.c.cnt))
                .group_by(hourly_counts.c.stat_hour)
            )
            week_map = {int(row[0]): int(row[1] or 0) for row in week_rows}

            trend = []
            for hour in HOURS:
                trend.append(
                    {
                        "label": f"{hour:02d}",
                        "today": today_map.get(hour, 0),
                        "yesterday": yesterday_map.get(hour, 0),
                        "week_avg": week_map.get(hour, 0)
                    }
                )
            area_range_start = base_date
            heat_source = "today" if sum(today_map.values()) > 0 else "yesterday"

        entry_rows = await session.execute(select(Entrance).order_by(Entrance.entrance_id))
        entries = entry_rows.scalars().all()
        active_ids = [entry.entrance_id for entry in entries if entry.status != "停用"]
        if not active_ids:
            active_ids = [entry.entrance_id for entry in entries]

        area_rows = await session.execute(
            select(HourlyAggregation.entrance_id, func.sum(HourlyAggregation.people_count))
            .where(
                func.date(HourlyAggregation.hour_start) >= area_range_start,
                func.date(HourlyAggregation.hour_start) <= base_date,
                HourlyAggregation.entrance_id.in_(active_ids)
            )
            .group_by(HourlyAggregation.entrance_id)
        )
        area_map = {int(row[0]): int(row[1] or 0) for row in area_rows}
        area_distribution = [
            {"name": entry.entrance_name, "value": int(area_map.get(entry.entrance_id, 0))}
            for entry in entries
            if entry.entrance_id in active_ids
        ]

        hour_heat = []
        max_value = max((item["today"] for item in trend), default=0)
        if dimension == "day":
            for hour in HOURS:
                value = next((t[heat_source] for t in trend if t["label"] == f"{hour:02d}"), 0)
                max_ref = max((t[heat_source] for t in trend), default=0)
                saturation = int((value / max_ref) * 100) if max_ref else 0
                hour_heat.append({"label": f"{hour:02d}", "value": value, "saturation": saturation})
        else:
            for item in trend:
                saturation = int((item["today"] / max_value) * 100) if max_value else 0
                hour_heat.append({"label": item["label"], "value": item["today"], "saturation": saturation})

    return {
        "trend": trend,
        "area_distribution": area_distribution,
        "hour_heat": hour_heat,
        "forecast_compare": []
    }


async def get_dashboard_cards() -> dict:
    async with SessionLocal() as session:
        today = (datetime.utcnow() + timedelta(hours=8)).date()
        base_date = await _resolve_base_date(session, today)
        tomorrow = base_date + timedelta(days=1)
        week_start = base_date - timedelta(days=6)
        week_end = base_date + timedelta(days=1)

        today_row = await session.execute(select(DailyTraffic).where(DailyTraffic.date_id == base_date))
        today_flow = today_row.scalar_one_or_none()
        today_total = int(today_flow.total_visitors) if today_flow else None

        forecast_row = await session.execute(
            select(Forecast)
            .where(Forecast.target_date == tomorrow)
            .order_by(Forecast.forecast_id.desc())
            .limit(1)
        )
        forecast = forecast_row.scalars().first()
        tomorrow_forecast = int(forecast.predicted_visitors) if forecast else None

        week_rows = await session.execute(
            select(DailyTraffic.total_visitors)
            .where(DailyTraffic.date_id >= week_start, DailyTraffic.date_id < week_end)
        )
        week_counts = [int(row[0] or 0) for row in week_rows]
        week_avg = int(sum(week_counts) / len(week_counts)) if week_counts else None

        best_weather_result = await session.execute(
            select(DailyTraffic.date_id, DailyTraffic.weather)
            .where(
                DailyTraffic.date_id >= base_date,
                DailyTraffic.date_id <= base_date + timedelta(days=6),
                DailyTraffic.weather.in_(["晴", "多云"])
            )
            .order_by(DailyTraffic.date_id)
        )
        best_weather_days = [f"{row[0].isoformat()} {row[1]}" for row in best_weather_result if row[0]]
        if not best_weather_days:
            best_weather_days = ["暂无数据"]

        today_weather = today_flow.weather if today_flow else "--"

        tomorrow_row = await session.execute(select(DailyTraffic.weather).where(DailyTraffic.date_id == tomorrow))
        tomorrow_weather = tomorrow_row.scalar_one_or_none() or "--"

        week_weather_rows = await session.execute(
            select(DailyTraffic.weather, func.count())
            .where(DailyTraffic.date_id >= week_start, DailyTraffic.date_id < week_end)
            .group_by(DailyTraffic.weather)
            .order_by(func.count().desc())
        )
        week_weather_row = week_weather_rows.first()
        week_weather = week_weather_row[0] if week_weather_row else "--"

        hour_rows = await session.execute(
            select(func.hour(HourlyAggregation.hour_start))
            .where(func.date(HourlyAggregation.hour_start) == base_date)
            .order_by(func.hour(HourlyAggregation.hour_start).desc())
            .limit(1)
        )
        current_hour = hour_rows.scalar_one_or_none()
        congestion_map = {}
        if current_hour is not None:
            congestion_rows = await session.execute(
                select(HourlyAggregation.entrance_id, func.sum(HourlyAggregation.people_count))
                .where(
                    func.date(HourlyAggregation.hour_start) == base_date,
                    func.hour(HourlyAggregation.hour_start) == current_hour
                )
                .group_by(HourlyAggregation.entrance_id)
            )
            congestion_map = {int(row[0]): int(row[1] or 0) for row in congestion_rows}

        entry_rows = await session.execute(select(Entrance))
        entries = entry_rows.scalars().all()
        congested_names = []
        for entry in entries:
            if entry.status == "停用":
                continue
            count = congestion_map.get(entry.entrance_id, 0)
            capacity = 1000
            saturation = int((count / capacity) * 100)
            if saturation >= 80:
                congested_names.append(entry.entrance_name)

    return {
        "today_total": today_total,
        "tomorrow_forecast": tomorrow_forecast,
        "week_avg": week_avg,
        "best_weather_days": best_weather_days,
        "congested_areas": congested_names,
        "today_weather": today_weather,
        "tomorrow_weather": tomorrow_weather,
        "week_weather": week_weather,
        "congestion_weather": today_weather
    }

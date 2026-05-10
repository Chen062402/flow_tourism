import asyncio
import sys
from datetime import date, datetime, time, timedelta
from pathlib import Path

import pandas as pd
from sqlalchemy import delete, select, text

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.core.database import SessionLocal
from app.models.daily_traffic import DailyTraffic
from app.models.hourly_aggregation import HourlyAggregation
from app.models.entry_record import EntryRecord
from app.models.entry import Entrance
from app.models.forecast import Forecast
from app.models.holiday_config import HolidayConfig

CSV_PATH = BASE_DIR / "app" / "data" / "hangzhou_tourism_modified.csv"

HOURS = list(range(9, 19))
HOUR_WEIGHTS = [0.06, 0.08, 0.12, 0.14, 0.14, 0.12, 0.10, 0.09, 0.08, 0.07]

DEFAULT_ENTRANCES = [
    {"entrance_name": "东入口", "status": "启用", "device_info": "capacity=9000"},
    {"entrance_name": "西入口", "status": "停用", "device_info": "capacity=7000"},
    {"entrance_name": "南入口", "status": "启用", "device_info": "capacity=6000"}
]

FUTURE_WEATHER = [
    {"date": "2026-03-24", "weather": "多云", "temp_high": 19, "temp_low": 4, "is_holiday": 0},
    {"date": "2026-03-25", "weather": "多云", "temp_high": 14, "temp_low": 4, "is_holiday": 0},
    {"date": "2026-03-26", "weather": "阴", "temp_high": 14, "temp_low": 5, "is_holiday": 0},
    {"date": "2026-03-27", "weather": "晴", "temp_high": 18, "temp_low": 5, "is_holiday": 0},
    {"date": "2026-03-28", "weather": "晴", "temp_high": 18, "temp_low": 5, "is_holiday": 1},
    {"date": "2026-03-29", "weather": "晴", "temp_high": 21, "temp_low": 7, "is_holiday": 1},
    {"date": "2026-03-30", "weather": "阴", "temp_high": 24, "temp_low": 5, "is_holiday": 0},
    {"date": "2026-03-31", "weather": "多云", "temp_high": 14, "temp_low": 4, "is_holiday": 0},
    {"date": "2026-04-01", "weather": "阴", "temp_high": 14, "temp_low": 5, "is_holiday": 0},
    {"date": "2026-04-02", "weather": "晴", "temp_high": 18, "temp_low": 5, "is_holiday": 0},
    {"date": "2026-04-03", "weather": "晴", "temp_high": 18, "temp_low": 5, "is_holiday": 0},
    {"date": "2026-04-04", "weather": "晴", "temp_high": 21, "temp_low": 7, "is_holiday": 1},
    {"date": "2026-04-05", "weather": "阴", "temp_high": 24, "temp_low": 5, "is_holiday": 1},
    {"date": "2026-04-06", "weather": "多云", "temp_high": 14, "temp_low": 4, "is_holiday": 1},
    {"date": "2026-04-07", "weather": "阴", "temp_high": 14, "temp_low": 5, "is_holiday": 0},
    {"date": "2026-04-08", "weather": "晴", "temp_high": 18, "temp_low": 5, "is_holiday": 0},
    {"date": "2026-04-09", "weather": "晴", "temp_high": 18, "temp_low": 5, "is_holiday": 0},
    {"date": "2026-04-10", "weather": "晴", "temp_high": 21, "temp_low": 7, "is_holiday": 0},
    {"date": "2026-04-11", "weather": "阴", "temp_high": 24, "temp_low": 5, "is_holiday": 1},
    {"date": "2026-04-12", "weather": "多云", "temp_high": 14, "temp_low": 4, "is_holiday": 1},
    {"date": "2026-04-13", "weather": "阴", "temp_high": 14, "temp_low": 5, "is_holiday": 0},
    {"date": "2026-04-14", "weather": "晴", "temp_high": 18, "temp_low": 4, "is_holiday": 0},
    {"date": "2026-04-15", "weather": "晴", "temp_high": 18, "temp_low": 5, "is_holiday": 0},
    {"date": "2026-04-16", "weather": "晴", "temp_high": 21, "temp_low": 7, "is_holiday": 0},
    {"date": "2026-04-17", "weather": "阴", "temp_high": 24, "temp_low": 5, "is_holiday": 0},
    {"date": "2026-04-18", "weather": "多云", "temp_high": 14, "temp_low": 4, "is_holiday": 1},
    {"date": "2026-04-19", "weather": "阴", "temp_high": 14, "temp_low": 5, "is_holiday": 1},
    {"date": "2026-04-20", "weather": "晴", "temp_high": 18, "temp_low": 5, "is_holiday": 0},
    {"date": "2026-04-21", "weather": "晴", "temp_high": 18, "temp_low": 5, "is_holiday": 0},
    {"date": "2026-04-22", "weather": "晴", "temp_high": 21, "temp_low": 7, "is_holiday": 0}
]


def parse_temp(value: str) -> float:
    text = str(value or "").replace("℃", "").strip()
    try:
        return float(text)
    except ValueError:
        return 0.0


def parse_holiday(value: str) -> int:
    text = str(value or "").strip()
    return 1 if text.startswith("是") else 0


def distribute_counts(total: int, weights: list[float]) -> list[int]:
    base = [int(total * weight) for weight in weights]
    remainder = total - sum(base)
    order = sorted(range(len(weights)), key=lambda i: weights[i], reverse=True)
    idx = 0
    while remainder > 0 and order:
        base[order[idx % len(order)]] += 1
        remainder -= 1
        idx += 1
    return base


def split_by_capacity(total: int, capacities: list[int]) -> list[int]:
    total_capacity = sum(capacities) or 1
    base = [int(total * cap / total_capacity) for cap in capacities]
    remainder = total - sum(base)
    idx = 0
    while remainder > 0 and base:
        base[idx % len(base)] += 1
        remainder -= 1
        idx += 1
    return base


async def backup_old_tables(session, suffix: str):
    candidates = [
        "check_in_records",
        "flow_history",
        "realtime_flow",
        "scenic_entries",
        "weather_records",
        "weather_holiday",
        "daily_flow",
        "hourly_flow",
        "scenic_area",
        "entrance",
        "forecast_record",
        "weather_forecast",
        "daily_traffic",
        "hourly_aggregation",
        "entry_record",
        "forecast",
        "schedule_suggestion",
        "holiday_config",
        "qrcode"
    ]
    for table in candidates:
        result = await session.execute(
            text("""
                select count(*) from information_schema.tables
                where table_schema = database() and table_name = :name
            """),
            {"name": table}
        )
        if int(result.scalar() or 0) > 0:
            new_name = f"{table}_bak_{suffix}"
            await session.execute(text(f"rename table {table} to {new_name}"))


async def create_new_tables(session):
    statements = [
        """
        create table if not exists entrance (
            entrance_id int not null auto_increment primary key,
            entrance_name varchar(50) not null,
            status varchar(20) default '启用',
            device_info varchar(100) default null,
            qr_code_url text default null,
            qr_code_content text default null,
            qr_code_generated_at datetime default null,
            create_time datetime default current_timestamp,
            update_time datetime default current_timestamp on update current_timestamp
        )
        """,
        """
        create table if not exists entry_record (
            record_id bigint not null auto_increment primary key,
            ticket_number varchar(50) default null,
            visitor_device_id varchar(100) default null,
            entry_time datetime not null,
            entrance_id int not null,
            record_source varchar(20) default null,
            create_time datetime default current_timestamp,
            key idx_ticket_number (ticket_number),
            key idx_visitor_device_id (visitor_device_id),
            key idx_entry_time (entry_time),
            key idx_entrance_id (entrance_id),
            constraint fk_entry_record_entrance foreign key (entrance_id) references entrance (entrance_id)
        )
        """,
        """
        create table if not exists hourly_aggregation (
            id bigint not null auto_increment primary key,
            hour_start datetime not null,
            entrance_id int not null,
            people_count int not null default 0,
            update_time datetime default current_timestamp on update current_timestamp,
            unique key uk_hour_entrance (hour_start, entrance_id),
            key idx_hour_start (hour_start),
            key idx_entrance_id (entrance_id),
            constraint fk_hourly_entrance foreign key (entrance_id) references entrance (entrance_id)
        )
        """,
        """
        create table if not exists holiday_config (
            holiday_id int not null auto_increment primary key,
            holiday_date date not null,
            holiday_name varchar(50) not null,
            holiday_type varchar(20) default '法定节假日',
            is_off_day boolean default true,
            year int generated always as (year(holiday_date)) stored,
            description text default null,
            create_time datetime default current_timestamp,
            update_time datetime default current_timestamp on update current_timestamp,
            unique key uk_holiday_date (holiday_date),
            key idx_year (year)
        )
        """,
        """
        create table if not exists daily_traffic (
            date_id date not null primary key,
            total_visitors int not null,
            weather varchar(20) default null,
            high_temp decimal(5,2) default null,
            low_temp decimal(5,2) default null,
            is_holiday boolean default false,
            day_of_week int not null,
            create_time datetime default current_timestamp,
            update_time datetime default current_timestamp on update current_timestamp,
            key idx_is_holiday (is_holiday),
            key idx_weather (weather)
        )
        """,
        """
        create table if not exists external_weather (
            id bigint not null auto_increment primary key,
            forecast_date date not null,
            weather_main varchar(20) default null,
            weather_desc varchar(50) default null,
            temp_high decimal(5,2) default null,
            temp_low decimal(5,2) default null,
            source varchar(30) default 'openweathermap',
            fetched_at datetime default current_timestamp,
            unique key uk_forecast_date (forecast_date),
            key idx_forecast_date (forecast_date)
        )
        """,
        """
        create table if not exists forecast (
            forecast_id int not null auto_increment primary key,
            target_date date not null,
            predicted_visitors int not null,
            forecast_granularity varchar(10) default 'day',
            model_version varchar(30) default null,
            create_time datetime default current_timestamp,
            unique key uk_target_date (target_date),
            key idx_target_date (target_date)
        )
        """,
        """
        create table if not exists schedule_suggestion (
            suggestion_id int not null auto_increment primary key,
            target_date date not null,
            suggestion_text text not null,
            suggestion_level varchar(10) not null default '中',
            status tinyint not null default 0,
            execute_time datetime default null,
            related_forecast_id int default null,
            create_time datetime default current_timestamp,
            update_time datetime default current_timestamp on update current_timestamp,
            key idx_target_date (target_date),
            key idx_related_forecast (related_forecast_id),
            constraint fk_suggestion_forecast foreign key (related_forecast_id) references forecast (forecast_id) on delete set null
        )
        """
    ]
    for stmt in statements:
        await session.execute(text(stmt))


async def load_csv() -> pd.DataFrame:
    df = pd.read_csv(CSV_PATH)
    df["日期"] = pd.to_datetime(df["日期"], format="mixed", errors="coerce").dt.date
    df = df.dropna(subset=["日期"])
    df["值"] = df["值"].fillna(0).astype(int)
    df["最高气温(℃)"] = df["最高气温(℃)"].apply(parse_temp)
    df["最低气温(℃)"] = df["最低气温(℃)"].apply(parse_temp)
    df["是否为节假日"] = df["是否为节假日"].apply(parse_holiday)
    return df


def _future_weather_map() -> dict:
    mapping = {}
    for item in FUTURE_WEATHER:
        item_date = datetime.fromisoformat(item["date"]).date()
        mapping[item_date] = item
    return mapping


def _estimate_today_total(df: pd.DataFrame, is_holiday: int) -> int:
    history = df.sort_values("日期")["值"].tail(7).tolist()
    base = int(sum(history) / len(history)) if history else 10000
    multiplier = 1.2 if is_holiday else 1.0
    return int(base * multiplier)


def _ensure_today_row(df: pd.DataFrame, today: date, weather_map: dict) -> pd.DataFrame:
    if (df["日期"] == today).any():
        return df
    if today not in weather_map:
        return df
    payload = weather_map[today]
    total = _estimate_today_total(df, payload["is_holiday"])
    row = {
        "日期": today,
        "值": total,
        "单位": "人次",
        "天气": payload["weather"],
        "最高气温(℃)": float(payload["temp_high"]),
        "最低气温(℃)": float(payload["temp_low"]),
        "是否为节假日": int(payload["is_holiday"])
    }
    return pd.concat([df, pd.DataFrame([row])], ignore_index=True)


async def seed_defaults(session):
    await session.execute(delete(Entrance))
    session.add_all([Entrance(**payload) for payload in DEFAULT_ENTRANCES])
    await session.flush()


async def seed_holiday_config(session, df: pd.DataFrame, weather_map: dict):
    await session.execute(delete(HolidayConfig))
    items = {}
    for _, row in df.iterrows():
        stat_date = row["日期"]
        items[stat_date] = int(row["是否为节假日"])
    for payload in weather_map.values():
        stat_date = datetime.fromisoformat(payload["date"]).date()
        items.setdefault(stat_date, int(payload["is_holiday"]))
    rows = [
        HolidayConfig(
            holiday_date=stat_date,
            holiday_name="",
            holiday_type="法定节假日",
            is_off_day=bool(value),
            description=None
        )
        for stat_date, value in items.items()
    ]
    if rows:
        session.add_all(rows)


async def build_hourly_aggregations(session, df: pd.DataFrame, today_local: date):
    entrances = (await session.execute(select(Entrance).order_by(Entrance.entrance_id))).scalars().all()
    active_entrances = [entry for entry in entrances if entry.status != "停用"]
    if not active_entrances:
        active_entrances = entrances

    entrance_capacities = []
    entrance_ids = []
    for entry in active_entrances:
        entrance_ids.append(entry.entrance_id)
        capacity = 1000
        if entry.device_info and "capacity=" in entry.device_info:
            try:
                capacity = int(entry.device_info.split("capacity=", 1)[1].split(";", 1)[0])
            except ValueError:
                capacity = 1000
        entrance_capacities.append(capacity)
    cutoff = today_local - timedelta(days=30)

    rows = []
    for _, row in df.iterrows():
        stat_date = row["日期"]
        total = int(row["值"])
        hour_counts = distribute_counts(total, HOUR_WEIGHTS)
        entrance_totals = split_by_capacity(total, entrance_capacities)
        for entrance_id, entrance_total in zip(entrance_ids, entrance_totals):
            per_hour = distribute_counts(entrance_total, HOUR_WEIGHTS)
            for hour, count_value in zip(HOURS, per_hour):
                stat_time = datetime.combine(stat_date, time(hour))
                rows.append(
                    HourlyAggregation(
                        hour_start=stat_time,
                        entrance_id=entrance_id,
                        people_count=int(count_value)
                    )
                )
                if stat_date >= cutoff:
                    session.add(
                        EntryRecord(
                            ticket_number=f"seed-{stat_date:%Y%m%d}-{hour:02d}-{entrance_id}",
                            visitor_device_id="seed",
                            entry_time=stat_time,
                            entrance_id=entrance_id,
                            record_source="设备"
                        )
                    )
    session.add_all(rows)


def calc_forecast_values(series: list[int]) -> int:
    if not series:
        return 0
    return int(sum(series) / len(series))


async def build_forecast_records(session, df: pd.DataFrame, today: date):
    await session.execute(delete(Forecast))
    dates = sorted(df["日期"].unique())
    daily_map = {
        row.date_id: int(row.total_visitors)
        for row in (await session.execute(select(DailyTraffic))).scalars()
    }
    past_days = [d for d in dates if d <= today][-7:]
    history_counts = [daily_map.get(d, 0) for d in past_days]
    forecast_base = calc_forecast_values(history_counts)

    records = []
    for offset in range(-6, 8):
        target_date = today + timedelta(days=offset)
        real_value = int(daily_map.get(target_date, 0)) if target_date <= today else 0
        forecast_value = forecast_base
        if offset <= 0 and real_value > 0:
            forecast_value = real_value
        error_rate = 0.0
        if real_value > 0:
            error_rate = abs(forecast_value - real_value) / real_value
        records.append(
            Forecast(
                target_date=target_date,
                predicted_visitors=int(forecast_value),
                forecast_granularity="day",
                model_version=None
            )
        )
    session.add_all(records)


async def replace_data():
    df = await load_csv()
    today_local = (datetime.utcnow() + timedelta(hours=8)).date()
    weather_map = _future_weather_map()
    df = _ensure_today_row(df, today_local, weather_map)
    suffix = datetime.utcnow().strftime("%Y%m%d%H%M%S")
    async with SessionLocal() as session:
        await backup_old_tables(session, suffix)
        await create_new_tables(session)

        await session.execute(delete(DailyTraffic))
        await session.execute(delete(HourlyAggregation))
        await session.execute(delete(EntryRecord))
        await session.execute(delete(Forecast))
        await session.execute(delete(HolidayConfig))

        daily_rows = []
        existing_dates = set()
        for _, row in df.iterrows():
            stat_date = row["日期"]
            existing_dates.add(stat_date)
            daily_rows.append(
                DailyTraffic(
                    date_id=stat_date,
                    total_visitors=int(row["值"]),
                    weather=str(row["天气"]).strip() or None,
                    high_temp=float(row["最高气温(℃)"]),
                    low_temp=float(row["最低气温(℃)"]),
                    is_holiday=bool(row["是否为节假日"]),
                    day_of_week=stat_date.weekday()
                )
            )
        for offset in range(7):
            stat_date = today_local + timedelta(days=offset)
            if stat_date in existing_dates:
                continue
            payload = weather_map.get(stat_date)
            if not payload:
                continue
            daily_rows.append(
                DailyTraffic(
                    date_id=stat_date,
                    total_visitors=0,
                    weather=payload["weather"],
                    high_temp=float(payload["temp_high"]),
                    low_temp=float(payload["temp_low"]),
                    is_holiday=bool(payload["is_holiday"]),
                    day_of_week=stat_date.weekday()
                )
            )
        session.add_all(daily_rows)
        await session.flush()

        await seed_defaults(session)
        await build_hourly_aggregations(session, df, today_local)
        await build_forecast_records(session, df, today_local)
        await seed_holiday_config(session, df, weather_map)

        await session.commit()


if __name__ == "__main__":
    asyncio.run(replace_data())

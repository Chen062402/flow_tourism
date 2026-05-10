import asyncio
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
from sqlalchemy import text

BASE_DIR = Path(__file__).resolve().parents[1]
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.core.database import SessionLocal

CSV_PATH = BASE_DIR / "app" / "data" / "tourism_modified.csv"


def _parse_date(value) -> str:
    if pd.isna(value):
        return ""
    if isinstance(value, datetime):
        return value.date().isoformat()
    text_value = str(value).strip()
    if not text_value:
        return ""
    try:
        return datetime.fromisoformat(text_value).date().isoformat()
    except ValueError:
        return text_value.split(" ")[0]


def _parse_temp(value) -> float:
    text_value = str(value or "").replace("℃", "").strip()
    try:
        return float(text_value)
    except ValueError:
        return 0.0


def _parse_holiday(value) -> bool:
    if isinstance(value, bool):
        return value
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return False
    text_value = str(value).strip()
    if text_value in ("1", "True", "true", "TRUE"):
        return True
    if text_value in ("0", "False", "false", "FALSE"):
        return False
    return "是" in text_value


def _pick_column(df: pd.DataFrame, candidates: list[str]) -> str:
    for col in candidates:
        if col in df.columns:
            return col
    raise ValueError(f"Missing columns: {candidates}")


async def main() -> None:
    if not CSV_PATH.exists():
        raise FileNotFoundError(f"Missing file: {CSV_PATH}")

    df = pd.read_csv(CSV_PATH)

    csv_date_col = _pick_column(df, ["日期"])
    csv_value_col = _pick_column(df, ["值"])
    csv_weather_col = _pick_column(df, ["天气"])
    csv_high_col = _pick_column(df, ["最高气温(℃)", "最高气温"])
    csv_low_col = _pick_column(df, ["最低气温(℃)", "最低气温"])
    csv_holiday_col = _pick_column(df, ["是否为节假日"])

    async with SessionLocal() as session:
        column_rows = await session.execute(text("SHOW COLUMNS FROM daily_traffic"))
        columns = {row[0] for row in column_rows.fetchall()}

        date_col = "stat_date"
        total_col = "total_visitor"
        db_high_col = "temp_high"
        db_low_col = "temp_low"
        required_columns = {
            date_col,
            total_col,
            "weather",
            db_high_col,
            db_low_col,
            "is_holiday",
        }
        missing_columns = sorted(required_columns - columns)
        if missing_columns:
            raise ValueError(f"daily_traffic missing columns: {missing_columns}")

        has_unit = "unit" in columns
        if "day_of_week" not in columns:
            await session.execute(
                text("ALTER TABLE daily_traffic ADD COLUMN day_of_week INT NOT NULL DEFAULT 0")
            )
            await session.commit()
            columns.add("day_of_week")
        has_day_of_week = "day_of_week" in columns

        rows = []
        for _, row in df.iterrows():
            date_id = _parse_date(row[csv_date_col])
            if not date_id:
                continue
            if pd.isna(row[csv_value_col]):
                continue
            total_visitors = int(float(row[csv_value_col]))
            weather = str(row[csv_weather_col]).strip()
            high_temp = _parse_temp(row[csv_high_col])
            low_temp = _parse_temp(row[csv_low_col])
            is_holiday = _parse_holiday(row[csv_holiday_col])
            payload = {
                date_col: date_id,
                total_col: total_visitors,
                "weather": weather,
                db_high_col: high_temp,
                db_low_col: low_temp,
                "is_holiday": is_holiday,
            }
            if has_day_of_week:
                payload["day_of_week"] = datetime.fromisoformat(date_id).weekday()
            if has_unit:
                payload["unit"] = "人次"
            rows.append(payload)

        if not rows:
            return

        insert_cols = [date_col, total_col, "weather", db_high_col, db_low_col, "is_holiday"]
        if has_day_of_week:
            insert_cols.append("day_of_week")
        if has_unit:
            insert_cols.append("unit")
        insert_cols_sql = ", ".join(insert_cols)
        values_sql = ", ".join(f":{col}" for col in insert_cols)
        update_cols = [col for col in insert_cols if col != date_col]
        update_sql = ",\n            ".join(
            f"{col} = VALUES({col})" for col in update_cols
        )

        sql = text(
            f"""
            INSERT INTO daily_traffic
                ({insert_cols_sql})
            VALUES
                ({values_sql})
            ON DUPLICATE KEY UPDATE
                {update_sql}
            """
        )
        await session.execute(sql, rows)
        await session.commit()


if __name__ == "__main__":
    asyncio.run(main())

import asyncio
import os
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Optional

import pandas as pd
import pyspark
from pyspark.ml.feature import StringIndexer, VectorAssembler
from pyspark.ml.regression import LinearRegression
from pyspark.sql import SparkSession
from sqlalchemy import select, text

from app.core.config import settings
from app.core.database import SessionLocal, engine
from app.models.daily_traffic import DailyTraffic
from app.models.external_weather import ExternalWeather
from app.models.forecast import Forecast


def _parse_date(value: str) -> Optional[date]:
    try:
        return datetime.fromisoformat(value).date()
    except ValueError:
        return None


async def _load_training_data() -> pd.DataFrame:
    '''
    从daily_traffic表加载训练数据并进行预处理
    Returns:清洗后的Pandas DataFrame，包含7个字段
    '''
    async with SessionLocal() as session:
        rows = await session.execute(
            select(
                DailyTraffic.date_id,   #日期
                DailyTraffic.weather,   #天气描述
                DailyTraffic.high_temp, #最高气温
                DailyTraffic.low_temp,  #最低气温
                DailyTraffic.is_holiday, #是否节假日
                DailyTraffic.day_of_week, #星期几
                DailyTraffic.total_visitors, #总客流（标签值）
            )
        )
        data = rows.all()

    #转换为Pandas DataFrame
    df = pd.DataFrame(
        data,
        columns=[
            "date_id",
            "weather",
            "high_temp",
            "low_temp",
            "is_holiday",
            "day_of_week",
            "total_visitors",
        ],
    )
    if df.empty:
        return df
    #数据清洗：缺失值处理
    df["high_temp"] = pd.to_numeric(df["high_temp"], errors="coerce")
    df["low_temp"] = pd.to_numeric(df["low_temp"], errors="coerce")
    df["high_temp"] = df["high_temp"].fillna(df["high_temp"].mean())    #用平均值填充缺失的最高气温
    df["low_temp"] = df["low_temp"].fillna(df["low_temp"].mean())
    df["is_holiday"] = df["is_holiday"].fillna(0).astype(int)
    df["day_of_week"] = df["day_of_week"].fillna(0).astype(int)
    df["total_visitors"] = df["total_visitors"].fillna(0).astype(int)
    df["weather"] = df["weather"].fillna("")    #将缺失的天气描述填充为空字符串
    df["month"] = pd.to_datetime(df["date_id"]).dt.month.astype(int)
    df["day_of_month"] = pd.to_datetime(df["date_id"]).dt.day.astype(int)
    df = df.sort_values("date_id").reset_index(drop=True)
    return df


async def _load_external_weather(start_date: date, days: int) -> dict[date, dict]:
    async with SessionLocal() as session:
        await session.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS external_weather (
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
                """
            )
        )
        end_date = start_date + timedelta(days=days - 1)
        rows = await session.execute(
            select(ExternalWeather).where(
                ExternalWeather.forecast_date >= start_date,
                ExternalWeather.forecast_date <= end_date
            )
        )
        items = {}
        for row in rows.scalars():
            items[row.forecast_date] = {
                "weather": row.weather_main or row.weather_desc or "",
                "high_temp": float(row.temp_high) if row.temp_high is not None else None,
                "low_temp": float(row.temp_low) if row.temp_low is not None else None
            }
        return items


async def _load_holiday_dates(start_date: date, days: int) -> set[date]:
    async with SessionLocal() as session:
        end_date = start_date + timedelta(days=days - 1)
        rows = await session.execute(
            select(DailyTraffic.date_id, DailyTraffic.is_holiday).where(
                DailyTraffic.date_id >= start_date,
                DailyTraffic.date_id <= end_date
            )
        )
        return {row[0] for row in rows if row[1]}


async def _write_forecast(results: list[dict]) -> None:
    async with SessionLocal() as session:
        for item in results:
            existing = await session.execute(
                select(Forecast).where(Forecast.target_date == item["target_date"])
            )
            row = existing.scalar_one_or_none()
            if row:
                row.predicted_visitors = item["predicted_visitors"]
                row.model_version = "spark_mllib"
            else:
                session.add(
                    Forecast(
                        target_date=item["target_date"],
                        predicted_visitors=item["predicted_visitors"],
                        forecast_granularity="day",
                        model_version="spark_mllib"
                    )
                )
        await session.commit()


def _build_spark_session() -> SparkSession:
    master = settings.spark_master # "local[*]" 本地模式
    builder = SparkSession.builder.appName(settings.spark_app_name)
    if os.name == "nt" and master.startswith("local"): 
        master = "local[1]" 
        builder = (
            builder
            .master(master)
            .config("spark.driver.host", "127.0.0.1")
            .config("spark.driver.bindAddress", "127.0.0.1")
            .config("spark.python.worker.reuse", "false")
        )
    else:
        builder = builder.master(master)

    python_exec = sys.executable
    os.environ.setdefault("PYSPARK_PYTHON", python_exec)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", python_exec)

    return builder.getOrCreate()
async def run_spark_forecast_async(start_date: date, end_date: date):
    '''Spark ML 预测主函数'''
    # 1. 创建SparkSession
    spark = _build_spark_session()
    spark.sparkContext.setLogLevel("ERROR") # 仅显示错误级别日志
     # 2. 加载训练数据
    train_df = await _load_training_data()
    if train_df.empty:
        spark.stop()
        await engine.dispose()
        raise ValueError("daily_traffic has no training data")
    feature_cols = [
        "weather_idx",   # 天气索引（数值型）
        "high_temp",    # 最高气温（数值型）
        "low_temp",   # 最低气温（数值型）
        "is_holiday",   # 是否节假日（0/1）
        "day_of_week",   # 星期几（0-6）
        "month",   # 月份（数值型）
        "day_of_month",   # 月中的天（数值型）
    ]
    best_model_name = "linear"
    # 3. 将Pandas DataFrame转为Spark DataFrame
    spark_df = spark.createDataFrame(train_df.to_dict(orient="records"))
     # 4. StringIndexer：将天气字符串转为数值索引
    indexer = StringIndexer(inputCol="weather", outputCol="weather_idx", handleInvalid="keep")
    indexer_model = indexer.fit(spark_df)
    assembled = indexer_model.transform(spark_df)
      #5. VectorAssembler：将5个特征列组装为单一特征向量，输出特征向量列名
    assembler = VectorAssembler(inputCols=feature_cols, outputCol="features")
    vector_df = assembler.transform(assembled)# 转换：添加features列

        # 6. 训练线性回归模型
        #featuresCol：特征向量列名（由VectorAssembler生成）
        #labelCol：标签列名（预测目标——每日客流量）
    final_estimator = LinearRegression(
        featuresCol="features",     
        labelCol="total_visitors",
        regParam=0.05,
        elasticNetParam=0.2,
    )
    # 在训练数据上拟合模型
    model = final_estimator.fit(vector_df)
    summary = model.summary

    # 7. 生成未来日期列表
    future_dates = []
    cursor = start_date
    while cursor <= end_date:
        future_dates.append(cursor)
        cursor += timedelta(days=1)
    # 8. 加载未来日期的天气数据和节假日信息
    external_weather = await _load_external_weather(start_date, len(future_dates))
    holiday_dates = await _load_holiday_dates(start_date, len(future_dates))
    weather_by_weekday = train_df.groupby("day_of_week")["weather"].agg(lambda x: x.mode().iloc[0]).to_dict()
    avg_high = train_df.groupby("day_of_week")["high_temp"].mean().to_dict()
    avg_low = train_df.groupby("day_of_week")["low_temp"].mean().to_dict()
    # 9. 构建未来日期的特征DataFrame
    forecast_rows = []
    for d in future_dates:
        day = d.weekday()
        #优先使用外部天气预报数据，若无则使用历史同星期均值
        weather = external_weather.get(d, {}).get("weather") or weather_by_weekday.get(day, "")
        high_temp = external_weather.get(d, {}).get("high_temp")
        low_temp = external_weather.get(d, {}).get("low_temp")
        if high_temp is None:
            high_temp = float(avg_high.get(day, train_df["high_temp"].mean()))
        if low_temp is None:
            low_temp = float(avg_low.get(day, train_df["low_temp"].mean()))
        #周末或在节假日列表中标记为节假日
        is_holiday = d in holiday_dates or day >= 5
        forecast_rows.append((d.isoformat(), weather, float(high_temp), float(low_temp), int(is_holiday), day))
    #10. 创建未来数据的Spark DataFrame并应用相同的特征转换
    future_df = spark.createDataFrame(
        forecast_rows,
        ["date_id", "weather", "high_temp", "low_temp", "is_holiday", "day_of_week"]
    )
    future_df = (
        future_df
        .withColumn("month", future_df.date_id.substr(6, 2).cast("int"))
        .withColumn("day_of_month", future_df.date_id.substr(9, 2).cast("int"))
    )
    future_indexed = indexer_model.transform(future_df)
    future_vector = assembler.transform(future_indexed)
    # 11. 使用训练好的模型对未来数据进行预测
    predictions = model.transform(future_vector).select("date_id", "prediction").collect()
    # 12. 处理预测结果，构建输出格式，并写入数据库
    series = []
    for row in predictions:
        predicted = max(0, float(row["prediction"]))
        series.append(
            {
                "date": row["date_id"],
                "predicted": int(predicted),
                "lower": int(predicted * 0.9),
                "upper": int(predicted * 1.1)
            }
        )

    results = [
        {
            "target_date": _parse_date(item["date"]),
            "predicted_visitors": int(item["predicted"])
        }
        for item in series
        if _parse_date(item["date"])
    ]
    await _write_forecast(results)

    metrics = [
        {"metric": "SelectedModel", "value": best_model_name},
        {"metric": "LRParams", "value": "reg=0.05,en=0.2"},
        {"metric": "TrainRMSE", "value": f"{float(summary.rootMeanSquaredError):.2f}"},
        {"metric": "TrainMAE", "value": f"{float(summary.meanAbsoluteError):.2f}"},
        {"metric": "TrainR2", "value": f"{float(summary.r2):.4f}"},
    ]

    spark.stop()
    await engine.dispose()
    return series, metrics


def run_spark_forecast(start_date: date, end_date: date):
    if not os.environ.get("SPARK_CONF_DIR"):
        spark_conf_dir = Path(__file__).resolve().parents[2] / "spark-conf"
        os.environ["SPARK_CONF_DIR"] = str(spark_conf_dir)
    spark_home = os.environ.get("SPARK_HOME")
    if spark_home:
        spark_bin = str(Path(spark_home) / "bin")
    else:
        pyspark_home = Path(pyspark.__file__).resolve().parents[1]
        spark_home = str(pyspark_home)
        spark_bin = str(Path(pyspark_home) / "bin")
        os.environ["SPARK_HOME"] = spark_home
    os.environ["PATH"] = f"{spark_bin};{os.environ.get('PATH', '')}"
    return asyncio.run(run_spark_forecast_async(start_date, end_date))

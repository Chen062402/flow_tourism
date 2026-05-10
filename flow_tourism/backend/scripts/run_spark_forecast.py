from datetime import datetime, timedelta
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[1]
os.environ.setdefault("SPARK_CONF_DIR", str(BASE_DIR / "spark-conf"))
if str(BASE_DIR) not in sys.path:
    sys.path.insert(0, str(BASE_DIR))

from app.spark.forecast_job import run_spark_forecast


def main() -> None:
    start_date = (datetime.utcnow() + timedelta(hours=8)).date() + timedelta(days=1)
    end_date = start_date + timedelta(days=9)
    series, metrics = run_spark_forecast(start_date, end_date)
    print("forecast_range", start_date, end_date)
    for item in series:
        print(
            f"{item['date']} predicted={item['predicted']} lower={item['lower']} upper={item['upper']}"
        )
    print("metrics", metrics)


if __name__ == "__main__":
    main()

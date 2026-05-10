-- Weather and holiday placeholders for daily_traffic (2026-01-01 to 2026-03-23).
WITH RECURSIVE dates AS (
  SELECT DATE('2026-01-01') AS stat_date
  UNION ALL
  SELECT DATE_ADD(stat_date, INTERVAL 1 DAY)
  FROM dates
  WHERE stat_date < '2026-03-23'
)
INSERT INTO daily_traffic (
  date_id,
  total_visitors,
  weather,
  high_temp,
  low_temp,
  is_holiday,
  day_of_week
)
SELECT
  stat_date AS date_id,
  0 AS total_visitors,
  CASE
    WHEN MOD(DAYOFYEAR(stat_date), 10) IN (0) THEN '小雨'
    WHEN MOD(DAYOFYEAR(stat_date), 10) IN (1) THEN '阴'
    WHEN MOD(DAYOFYEAR(stat_date), 10) IN (2, 3) THEN '多云'
    ELSE '晴'
  END AS weather,
  NULL AS high_temp,
  NULL AS low_temp,
  CASE
    WHEN stat_date = '2026-01-01'
      OR (stat_date BETWEEN '2026-02-17' AND '2026-02-23')
      OR DAYOFWEEK(stat_date) IN (1, 7)
      THEN 1
    ELSE 0
  END AS is_holiday,
  MOD(DAYOFWEEK(stat_date) + 5, 7) AS day_of_week
FROM dates
ON DUPLICATE KEY UPDATE
  weather = VALUES(weather),
  is_holiday = VALUES(is_holiday),
  day_of_week = VALUES(day_of_week);

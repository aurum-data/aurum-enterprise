-- ==============================================================================
-- Profile C: FinOps Credit Consumption Report & Explicit Warehouse Suspension
-- Run at the end of every demo or benchmark session.
-- ==============================================================================

USE ROLE ACCOUNTADMIN;

-- 1. Credit consumption by warehouse over the last 30 days
SELECT
  WAREHOUSE_NAME,
  ROUND(SUM(CREDITS_USED), 4) AS TOTAL_CREDITS_USED,
  ROUND(SUM(CREDITS_USED_COMPUTE), 4) AS COMPUTE_CREDITS,
  ROUND(SUM(CREDITS_USED_CLOUD_SERVICES), 4) AS CLOUD_SERVICES_CREDITS,
  COUNT(*) AS METERING_INTERVALS
FROM SNOWFLAKE.ACCOUNT_USAGE.WAREHOUSE_METERING_HISTORY
WHERE START_TIME >= DATEADD('day', -30, CURRENT_TIMESTAMP())
GROUP BY WAREHOUSE_NAME
ORDER BY TOTAL_CREDITS_USED DESC;

-- 2. Explicit suspension of all demo warehouses
ALTER WAREHOUSE IF EXISTS MERIDIAN_INGEST_WH SUSPEND;
ALTER WAREHOUSE IF EXISTS MERIDIAN_TRANSFORM_WH SUSPEND;
ALTER WAREHOUSE IF EXISTS MERIDIAN_BI_WH SUSPEND;

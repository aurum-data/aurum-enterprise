-- ==============================================================================
-- Profile C: Snowflake Streams, MERGE, and Tasks (CDC Processing)
-- COST GUARDRAIL: Tasks are created in SUSPENDED state by default.
-- Execute manually via `EXECUTE TASK ...` during live demo; never leave running.
-- ==============================================================================

USE ROLE MERIDIAN_TRANSFORM_ROLE;
USE WAREHOUSE MERIDIAN_TRANSFORM_WH;
USE DATABASE MERIDIAN_DW;

CREATE TABLE IF NOT EXISTS SILVER.ASSETS (
  asset_id STRING,
  facility_id STRING,
  asset_type_id STRING,
  serial_number STRING,
  install_date DATE,
  criticality STRING,
  status STRING,
  operating_hours_total INTEGER,
  updated_at TIMESTAMP_NTZ,
  _is_deleted BOOLEAN DEFAULT FALSE
);

-- Stream tracking incremental inserts into RAW.CDC_EVENTS
CREATE STREAM IF NOT EXISTS RAW.CDC_EVENTS_STREAM
  ON TABLE RAW.CDC_EVENTS
  APPEND_ONLY = TRUE;

-- Manual / On-Demand Task applying idempotent CDC MERGE (rejecting stale out-of-order updates)
CREATE OR REPLACE TASK SILVER.TASK_APPLY_ASSET_CDC
  WAREHOUSE = MERIDIAN_TRANSFORM_WH
  SCHEDULE = 'USING CRON 0 0 1 1 * UTC' -- Intentionally non-recurring; trigger with EXECUTE TASK
  WHEN SYSTEM$STREAM_HAS_DATA('MERIDIAN_DW.RAW.CDC_EVENTS_STREAM')
AS
MERGE INTO MERIDIAN_DW.SILVER.ASSETS AS t
USING (
  SELECT
    payload_json:asset_id::STRING AS asset_id,
    payload_json:facility_id::STRING AS facility_id,
    payload_json:asset_type_id::STRING AS asset_type_id,
    payload_json:serial_number::STRING AS serial_number,
    TRY_TO_DATE(payload_json:install_date::STRING) AS install_date,
    payload_json:criticality::STRING AS criticality,
    payload_json:status::STRING AS status,
    payload_json:operating_hours_total::INTEGER AS operating_hours_total,
    TRY_TO_TIMESTAMP_NTZ(payload_json:updated_at::STRING) AS updated_at,
    op,
    event_ts
  FROM MERIDIAN_DW.RAW.CDC_EVENTS_STREAM
  WHERE entity = 'assets'
  QUALIFY ROW_NUMBER() OVER (PARTITION BY payload_json:asset_id::STRING ORDER BY event_ts DESC, seq_id DESC) = 1
) AS s
ON t.asset_id = s.asset_id
WHEN MATCHED AND s.event_ts >= COALESCE(t.updated_at, '1900-01-01'::TIMESTAMP_NTZ) AND s.op = 'D' THEN
  UPDATE SET t.status = 'DECOMMISSIONED', t.updated_at = s.updated_at, t._is_deleted = TRUE
WHEN MATCHED AND s.event_ts >= COALESCE(t.updated_at, '1900-01-01'::TIMESTAMP_NTZ) AND s.op = 'U' THEN
  UPDATE SET t.status = s.status, t.criticality = s.criticality, t.updated_at = s.updated_at, t._is_deleted = FALSE
WHEN NOT MATCHED AND s.op = 'I' THEN
  INSERT (asset_id, facility_id, asset_type_id, serial_number, install_date, criticality, status, operating_hours_total, updated_at, _is_deleted)
  VALUES (s.asset_id, s.facility_id, s.asset_type_id, s.serial_number, s.install_date, s.criticality, s.status, s.operating_hours_total, s.updated_at, FALSE);

-- Keep task SUSPENDED by default; trigger manually during demo:
-- EXECUTE TASK MERIDIAN_DW.SILVER.TASK_APPLY_ASSET_CDC;
ALTER TASK MERIDIAN_DW.SILVER.TASK_APPLY_ASSET_CDC SUSPEND;

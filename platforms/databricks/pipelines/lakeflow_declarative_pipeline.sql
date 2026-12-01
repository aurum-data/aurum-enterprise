-- ==============================================================================
-- Lakeflow Spark Declarative Pipeline (SDP) — Meridian Sensor & Maintenance Flow
-- Compatible with Databricks Free Edition (limit: 1 active pipeline per type).
-- ==============================================================================

CREATE OR REFRESH STREAMING TABLE bronze_sensor_readings_sdp
COMMENT 'Immutable Bronze sensor telemetry ingested via Auto Loader from UC Volume'
AS SELECT
    *,
    current_timestamp() AS _ingested_at
FROM STREAM read_files(
    '/Volumes/workspace/meridian_raw/landing/sensor_readings.parquet',
    format => 'parquet'
);

CREATE OR REFRESH MATERIALIZED VIEW silver_sensor_readings_sdp (
    CONSTRAINT valid_reading_id EXPECT (reading_id IS NOT NULL) ON VIOLATION DROP ROW,
    CONSTRAINT valid_asset_id EXPECT (asset_id IS NOT NULL) ON VIOLATION DROP ROW,
    CONSTRAINT valid_temperature EXPECT (temperature_c IS NOT NULL) ON VIOLATION DROP ROW
)
COMMENT 'Validated Silver sensor telemetry with declarative data quality expectations'
AS SELECT
    reading_id,
    asset_id,
    try_to_timestamp(reading_timestamp) AS reading_timestamp,
    temperature_c,
    vibration_mm_s,
    pressure_bar,
    rpm,
    anomaly_flag
FROM LIVE.bronze_sensor_readings_sdp
WHERE try_to_timestamp(reading_timestamp) IS NOT NULL;

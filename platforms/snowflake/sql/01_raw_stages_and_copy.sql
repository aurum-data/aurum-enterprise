-- ==============================================================================
-- Profile C: Snowflake Free Trial — Internal Stage & COPY INTO Raw Ingestion
-- Uses Snowflake Internal Stage (zero external AWS/Azure/GCP bucket costs).
-- Upload local files via SnowSQL or Snowsight UI:
--   PUT file://data/raw/parquet/*.parquet @MERIDIAN_DW.RAW.MERIDIAN_RAW_STAGE AUTO_COMPRESS=FALSE;
-- ==============================================================================

USE ROLE MERIDIAN_TRANSFORM_ROLE;
USE WAREHOUSE MERIDIAN_INGEST_WH;
USE DATABASE MERIDIAN_DW;
USE SCHEMA RAW;

CREATE FILE FORMAT IF NOT EXISTS MERIDIAN_PARQUET_FMT
  TYPE = PARQUET
  COMPRESSION = SNAPPY;

CREATE STAGE IF NOT EXISTS MERIDIAN_RAW_STAGE
  FILE_FORMAT = MERIDIAN_PARQUET_FMT
  COMMENT = 'Internal stage for uploading Meridian synthetic Parquet datasets';

-- Create raw tables using INFER_SCHEMA or explicit VARIANT + ingestion metadata
-- Example explicit DDL for core entities (repeat pattern for all 20 entities):
CREATE OR REPLACE TABLE RAW.FACILITIES (
  facility_id STRING, facility_name STRING, region STRING, country STRING,
  timezone STRING, capacity_tier STRING, downtime_cost_per_hour_usd FLOAT,
  operational_risk_factor FLOAT,
  _ingested_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP(),
  _source_file STRING
);

COPY INTO RAW.FACILITIES (
  facility_id, facility_name, region, country, timezone, capacity_tier,
  downtime_cost_per_hour_usd, operational_risk_factor, _source_file
)
FROM (
  SELECT $1:facility_id::STRING, $1:facility_name::STRING, $1:region::STRING,
         $1:country::STRING, $1:timezone::STRING, $1:capacity_tier::STRING,
         $1:downtime_cost_per_hour_usd::FLOAT, $1:operational_risk_factor::FLOAT,
         METADATA$FILENAME
  FROM @MERIDIAN_RAW_STAGE/facilities.parquet
)
FILE_FORMAT = (FORMAT_NAME = MERIDIAN_PARQUET_FMT)
ON_ERROR = 'CONTINUE';

CREATE OR REPLACE TABLE RAW.CDC_EVENTS (
  seq_id INTEGER,
  entity STRING,
  op STRING,
  record_key STRING,
  event_ts TIMESTAMP_NTZ,
  payload_json VARIANT,
  _ingested_at TIMESTAMP_NTZ DEFAULT CURRENT_TIMESTAMP()
);

COPY INTO RAW.CDC_EVENTS (seq_id, entity, op, record_key, event_ts, payload_json)
FROM (
  SELECT $1:seq_id::INTEGER, $1:entity::STRING, $1:op::STRING,
         $1:record_key::STRING, TRY_TO_TIMESTAMP_NTZ($1:event_ts::STRING),
         PARSE_JSON($1:payload_json::STRING)
  FROM @MERIDIAN_RAW_STAGE/cdc_events.parquet
)
FILE_FORMAT = (FORMAT_NAME = MERIDIAN_PARQUET_FMT);

-- Explicitly suspend ingest warehouse immediately after load
ALTER WAREHOUSE MERIDIAN_INGEST_WH SUSPEND;

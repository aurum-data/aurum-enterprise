-- ==============================================================================
-- Profile C: Snowflake Dynamic Tables & Parity KPI Export
-- Note: For full dimensional modeling, run `dbt build --target snowflake_trial`.
-- This Dynamic Table demonstrates native declarative refresh (suspended after demo).
-- ==============================================================================

USE ROLE MERIDIAN_TRANSFORM_ROLE;
USE WAREHOUSE MERIDIAN_TRANSFORM_WH;
USE DATABASE MERIDIAN_DW;

CREATE OR REPLACE DYNAMIC TABLE MARTS.DT_FACILITY_RELIABILITY_LIVE
  TARGET_LAG = '1 day' -- Conservative lag to avoid continuous trial credit burn
  WAREHOUSE = MERIDIAN_TRANSFORM_WH
AS
SELECT
  facility_id,
  facility_name,
  region,
  active_asset_count,
  failure_count,
  total_downtime_hours,
  total_maintenance_cost_usd,
  planned_maintenance_pct,
  supplier_otif_pct,
  incident_count,
  total_units_produced,
  avg_oee_pct
FROM MERIDIAN_DW.MARTS.MART_EXECUTIVE_KPI_SUMMARY;

-- Canonical Parity Export JSON (copy result into data/exchange/snowflake_kpi_export.json)
SELECT OBJECT_CONSTRUCT(
  'platform', 'profile_c_snowflake_free_trial',
  'kpis', OBJECT_CONSTRUCT(
    'total_facilities', COUNT(DISTINCT facility_id),
    'total_active_assets', SUM(active_asset_count),
    'total_failures', SUM(failure_count),
    'total_downtime_hours', ROUND(SUM(total_downtime_hours), 2),
    'total_maintenance_cost_usd', ROUND(SUM(total_maintenance_cost_usd), 2),
    'planned_maintenance_pct', ROUND(AVG(planned_maintenance_pct), 2),
    'supplier_otif_pct', ROUND(AVG(supplier_otif_pct), 2),
    'total_incidents', SUM(incident_count),
    'total_units_produced', SUM(total_units_produced),
    'avg_oee_pct', ROUND(AVG(avg_oee_pct), 2)
  )
) AS PARITY_KPI_JSON
FROM MERIDIAN_DW.MARTS.MART_EXECUTIVE_KPI_SUMMARY;

-- Suspend dynamic table after demonstration to guarantee zero idle refresh credits
ALTER DYNAMIC TABLE MERIDIAN_DW.MARTS.DT_FACILITY_RELIABILITY_LIVE SUSPEND;

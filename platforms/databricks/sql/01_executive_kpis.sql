-- Databricks SQL Dashboard Queries (Run on Free Edition 2X-Small Serverless SQL Warehouse)

-- 1. Executive Plant Reliability Scorecard
SELECT
    facility_name,
    region,
    active_asset_count,
    failure_count,
    total_downtime_hours,
    total_maintenance_cost_usd,
    planned_maintenance_pct,
    supplier_otif_pct,
    avg_oee_pct
FROM workspace.meridian_gold.mart_executive_kpi_summary
ORDER BY total_downtime_hours DESC;

-- 2. Quarantine Data Quality Audit Summary
SELECT 'maintenance_work_orders' AS table_name, COUNT(*) AS quarantined_rows
FROM workspace.meridian_quarantine.maintenance_work_orders
UNION ALL
SELECT 'sensor_readings' AS table_name, COUNT(*) AS quarantined_rows
FROM workspace.meridian_quarantine.sensor_readings;

# Databricks notebook source
# MAGIC %md
# MAGIC # 03 — Gold Layer Dimensional Model, Executive KPIs & ML Features
# MAGIC Produces business metrics strictly aligned with Profile A (DuckDB/dbt) and Profile C (Snowflake).

# COMMAND ----------
dbutils.widgets.text("catalog", "workspace", "Unity Catalog Name")
CATALOG = dbutils.widgets.get("catalog")

spark.sql(f"""
CREATE OR REPLACE TABLE {CATALOG}.meridian_gold.mart_executive_kpi_summary AS
WITH fac_assets AS (
    SELECT facility_id, COUNT(*) AS active_asset_count
    FROM {CATALOG}.meridian_silver.assets
    WHERE NOT COALESCE(_is_deleted, false)
    GROUP BY facility_id
),
fac_failures AS (
    SELECT facility_id, COUNT(*) AS failure_count,
           ROUND(SUM(downtime_hours), 2) AS total_downtime_hours,
           ROUND(SUM(estimated_lost_production_usd), 2) AS total_lost_production_usd
    FROM {CATALOG}.meridian_silver.equipment_failures
    GROUP BY facility_id
),
fac_maint AS (
    SELECT facility_id, COUNT(*) AS work_order_count,
           ROUND(SUM(total_cost_usd), 2) AS total_maintenance_cost_usd,
           ROUND(100.0 * SUM(CASE WHEN work_order_type = 'PLANNED' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS planned_maintenance_pct
    FROM {CATALOG}.meridian_silver.maintenance_work_orders
    GROUP BY facility_id
),
fac_proc AS (
    SELECT po.facility_id,
           ROUND(100.0 * SUM(CASE WHEN d.is_on_time_in_full THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS supplier_otif_pct
    FROM {CATALOG}.meridian_silver.purchase_orders po
    LEFT JOIN {CATALOG}.meridian_silver.supplier_deliveries d ON po.purchase_order_id = d.purchase_order_id
    GROUP BY po.facility_id
),
fac_inc AS (
    SELECT facility_id, COUNT(*) AS incident_count
    FROM {CATALOG}.meridian_silver.operational_incidents
    GROUP BY facility_id
),
fac_prod AS (
    SELECT facility_id, SUM(units_produced) AS total_units_produced,
           ROUND(AVG(oee_pct), 2) AS avg_oee_pct
    FROM {CATALOG}.meridian_silver.production_output
    GROUP BY facility_id
)
SELECT
    f.facility_id, f.facility_name, f.region, f.country, f.capacity_tier,
    COALESCE(a.active_asset_count, 0) AS active_asset_count,
    COALESCE(fl.failure_count, 0) AS failure_count,
    COALESCE(fl.total_downtime_hours, 0.0) AS total_downtime_hours,
    COALESCE(fl.total_lost_production_usd, 0.0) AS total_lost_production_usd,
    COALESCE(m.work_order_count, 0) AS work_order_count,
    COALESCE(m.total_maintenance_cost_usd, 0.0) AS total_maintenance_cost_usd,
    COALESCE(m.planned_maintenance_pct, 0.0) AS planned_maintenance_pct,
    COALESCE(pr.supplier_otif_pct, 0.0) AS supplier_otif_pct,
    COALESCE(inc.incident_count, 0) AS incident_count,
    COALESCE(pd.total_units_produced, 0) AS total_units_produced,
    COALESCE(pd.avg_oee_pct, 0.0) AS avg_oee_pct
FROM {CATALOG}.meridian_silver.facilities f
LEFT JOIN fac_assets a ON f.facility_id = a.facility_id
LEFT JOIN fac_failures fl ON f.facility_id = fl.facility_id
LEFT JOIN fac_maint m ON f.facility_id = m.facility_id
LEFT JOIN fac_proc pr ON f.facility_id = pr.facility_id
LEFT JOIN fac_inc inc ON f.facility_id = inc.facility_id
LEFT JOIN fac_prod pd ON f.facility_id = pd.facility_id
""")

display(spark.table(f"{CATALOG}.meridian_gold.mart_executive_kpi_summary"))

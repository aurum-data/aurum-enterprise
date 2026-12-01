# Databricks notebook source
# MAGIC %md
# MAGIC # 04 — Export Canonical KPI JSON for Cross-Platform Parity Verification
# MAGIC Copy the printed JSON output into `data/exchange/databricks_kpi_export.json` and run:
# MAGIC `meridian parity data/exchange/databricks_kpi_export.json`

# COMMAND ----------
import json

dbutils.widgets.text("catalog", "workspace", "Unity Catalog Name")
CATALOG = dbutils.widgets.get("catalog")

row = spark.sql(f"""
SELECT
    COUNT(DISTINCT facility_id) AS total_facilities,
    SUM(active_asset_count) AS total_active_assets,
    SUM(failure_count) AS total_failures,
    ROUND(SUM(total_downtime_hours), 2) AS total_downtime_hours,
    ROUND(SUM(total_maintenance_cost_usd), 2) AS total_maintenance_cost_usd,
    ROUND(AVG(planned_maintenance_pct), 2) AS planned_maintenance_pct,
    ROUND(AVG(supplier_otif_pct), 2) AS supplier_otif_pct,
    SUM(incident_count) AS total_incidents,
    SUM(total_units_produced) AS total_units_produced,
    ROUND(AVG(avg_oee_pct), 2) AS avg_oee_pct
FROM {CATALOG}.meridian_gold.mart_executive_kpi_summary
""").collect()[0]

payload = {
    "platform": "profile_b_databricks_free_edition",
    "kpis": {k: float(row[k]) for k in row.asDict().keys()},
}
print(json.dumps(payload, indent=2))

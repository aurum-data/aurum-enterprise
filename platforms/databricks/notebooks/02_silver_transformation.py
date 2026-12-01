# Databricks notebook source
# MAGIC %md
# MAGIC # 02 — Silver Layer Cleansing, CDC MERGE & Quarantine (Serverless)
# MAGIC Enforces schema contracts, deduplicates records, applies CDC events (`I`/`U`/`D`) to `assets`,
# MAGIC and routes invalid maintenance & sensor records to `meridian_quarantine`.

# COMMAND ----------
from pyspark.sql import functions as F
from pyspark.sql.window import Window

dbutils.widgets.text("catalog", "workspace", "Unity Catalog Name")
CATALOG = dbutils.widgets.get("catalog")

# 1. Deduplicate reference & transactional tables into Silver
SIMPLE_PKS = {
    "facilities": "facility_id",
    "equipment_types": "asset_type_id",
    "failure_modes": "failure_mode_id",
    "suppliers": "supplier_id",
    "spare_parts": "part_id",
    "personnel": "personnel_id",
    "personnel_qualifications": "qualification_id",
    "training_records": "training_id",
    "asset_operating_histories": "history_id",
    "equipment_failures": "failure_id",
    "inventory_transactions": "inventory_txn_id",
    "purchase_orders": "purchase_order_id",
    "supplier_deliveries": "delivery_id",
    "operational_incidents": "incident_id",
    "production_output": "production_id",
    "operating_expenses": "expense_id",
    "financial_transactions": "financial_txn_id",
}

for tbl, pk in SIMPLE_PKS.items():
    df = spark.table(f"{CATALOG}.meridian_bronze.{tbl}").filter(F.col(pk).isNotNull()).dropDuplicates([pk])
    df.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{CATALOG}.meridian_silver.{tbl}")

# 2. Assets + CDC MERGE (rejecting stale out-of-order updates)
assets_base = (
    spark.table(f"{CATALOG}.meridian_bronze.assets")
    .filter(F.col("asset_id").isNotNull())
    .dropDuplicates(["asset_id"])
    .withColumn("_is_deleted", F.lit(False))
)
assets_base.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{CATALOG}.meridian_silver.assets")

cdc_schema = "asset_id STRING, facility_id STRING, asset_type_id STRING, serial_number STRING, install_date STRING, criticality STRING, status STRING, operating_hours_total LONG, updated_at STRING"
cdc_parsed = (
    spark.table(f"{CATALOG}.meridian_bronze.cdc_events")
    .filter(F.col("entity") == "assets")
    .withColumn("p", F.from_json(F.col("payload_json"), cdc_schema))
    .select("seq_id", "op", "event_ts", "p.*")
)
# Keep latest event_ts per asset_id (protects against out-of-order stale events)
w = Window.partitionBy("asset_id").orderBy(F.col("event_ts").desc(), F.col("seq_id").desc())
cdc_latest = cdc_parsed.withColumn("_rn", F.row_number().over(w)).filter(F.col("_rn") == 1).drop("_rn")
cdc_latest.createOrReplaceTempView("v_cdc_assets_latest")

spark.sql(f"""
MERGE INTO {CATALOG}.meridian_silver.assets AS t
USING v_cdc_assets_latest AS s
ON t.asset_id = s.asset_id
WHEN MATCHED AND s.event_ts >= t.updated_at AND s.op = 'D' THEN
  UPDATE SET t.status = 'DECOMMISSIONED', t.updated_at = s.updated_at, t._is_deleted = true
WHEN MATCHED AND s.event_ts >= t.updated_at AND s.op = 'U' THEN
  UPDATE SET t.status = s.status, t.criticality = s.criticality, t.updated_at = s.updated_at, t._is_deleted = false
WHEN NOT MATCHED AND s.op = 'I' THEN
  INSERT (asset_id, facility_id, asset_type_id, serial_number, install_date, criticality, status, operating_hours_total, updated_at, _is_deleted)
  VALUES (s.asset_id, s.facility_id, s.asset_type_id, s.serial_number, s.install_date, s.criticality, s.status, s.operating_hours_total, s.updated_at, false)
""")

# 3. Maintenance Work Orders — Validation + Quarantine
valid_assets = spark.table(f"{CATALOG}.meridian_silver.assets").select("asset_id").distinct()
wo_raw = spark.table(f"{CATALOG}.meridian_bronze.maintenance_work_orders").alias("w")
wo_checked = (
    wo_raw.join(valid_assets.alias("a"), F.col("w.asset_id") == F.col("a.asset_id"), "left")
    .withColumn("_parsed_ts", F.try_to_timestamp(F.col("w.opened_timestamp")))
    .withColumn(
        "_is_valid",
        F.col("w.work_order_id").isNotNull()
        & F.col("a.asset_id").isNotNull()
        & F.col("w.work_order_type").isin("REACTIVE", "PLANNED", "PREDICTIVE", "INSPECTION")
        & F.col("_parsed_ts").isNotNull()
        & (F.col("w.downtime_hours") >= 0),
    )
)

wo_valid = wo_checked.filter(F.col("_is_valid")).select("w.*").dropDuplicates(["work_order_id"])
wo_quar = wo_checked.filter(~F.col("_is_valid")).select("w.*").withColumn("_quarantined_at", F.current_timestamp())

wo_valid.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{CATALOG}.meridian_silver.maintenance_work_orders")
wo_quar.write.format("delta").mode("overwrite").option("overwriteSchema", "true").saveAsTable(f"{CATALOG}.meridian_quarantine.maintenance_work_orders")

# 4. Sensor Readings — Controlled schema enforcement + Quarantine
snr_raw = spark.table(f"{CATALOG}.meridian_bronze.sensor_readings").select(
    "reading_id", "asset_id", "reading_timestamp", "temperature_c", "vibration_mm_s", "pressure_bar", "rpm", "anomaly_flag"
).alias("s")
snr_checked = (
    snr_raw.join(valid_assets.alias("a"), F.col("s.asset_id") == F.col("a.asset_id"), "left")
    .withColumn("_parsed_ts", F.try_to_timestamp(F.col("s.reading_timestamp")))
    .withColumn(
        "_is_valid",
        F.col("s.reading_id").isNotNull()
        & F.col("a.asset_id").isNotNull()
        & F.col("_parsed_ts").isNotNull()
        & F.col("s.temperature_c").isNotNull(),
    )
)
snr_checked.filter(F.col("_is_valid")).select("s.*").dropDuplicates(["reading_id"]).write.format("delta").mode("overwrite").saveAsTable(f"{CATALOG}.meridian_silver.sensor_readings")
snr_checked.filter(~F.col("_is_valid")).select("s.*").withColumn("_quarantined_at", F.current_timestamp()).write.format("delta").mode("overwrite").saveAsTable(f"{CATALOG}.meridian_quarantine.sensor_readings")

print(f"[SILVER] Completed cleansing & quarantine. Quarantined work orders: {wo_quar.count()}")

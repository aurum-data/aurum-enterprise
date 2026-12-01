# Databricks notebook source
# MAGIC %md
# MAGIC # 01 — Bronze Layer Ingestion (Databricks Free Edition Serverless)
# MAGIC Reads uploaded Meridian synthetic Parquet files from Unity Catalog Volume
# MAGIC `/Volumes/<catalog>/meridian_raw/landing/` and writes immutable Bronze Delta tables.
# MAGIC
# MAGIC **Serverless-Safe:** Uses Spark Connect DataFrame APIs only (no RDDs, no `.cache()`, no DBFS).

# COMMAND ----------
import uuid
from pyspark.sql import functions as F

dbutils.widgets.text("catalog", "workspace", "Unity Catalog Name")
CATALOG = dbutils.widgets.get("catalog")
VOLUME_PATH = f"/Volumes/{CATALOG}/meridian_raw/landing"
BATCH_ID = f"dbx-batch-{uuid.uuid4().hex[:10]}"

ENTITIES = [
    "facilities",
    "equipment_types",
    "failure_modes",
    "assets",
    "suppliers",
    "spare_parts",
    "personnel",
    "personnel_qualifications",
    "training_records",
    "asset_operating_histories",
    "equipment_failures",
    "sensor_readings",
    "inventory_transactions",
    "purchase_orders",
    "supplier_deliveries",
    "maintenance_work_orders",
    "operational_incidents",
    "production_output",
    "operating_expenses",
    "financial_transactions",
    "cdc_events",
]

for entity in ENTITIES:
    src_path = f"{VOLUME_PATH}/{entity}.parquet"
    df = (
        spark.read.parquet(src_path)
        .withColumn("_ingested_at", F.current_timestamp())
        .withColumn("_batch_id", F.lit(BATCH_ID))
        .withColumn("_source_system", F.lit("meridian_uc_volume"))
        .withColumn("_source_file", F.lit(f"{entity}.parquet"))
    )
    target_table = f"{CATALOG}.meridian_bronze.{entity}"
    (
        df.write.format("delta")
        .mode("overwrite")
        .option("mergeSchema", "true")
        .saveAsTable(target_table)
    )
    print(f"[BRONZE] Loaded {target_table}: {df.count():,} rows")

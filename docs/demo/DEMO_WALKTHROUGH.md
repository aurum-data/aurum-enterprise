# Master Demo Walkthrough — Enterprise Data Platform Accelerator

This guide provides a structured, **45-minute end-to-end demonstration** designed for CTOs, Chief Data Architects, Consulting Practice Leaders, and Senior Data Engineers. It showcases the exact same synthetic **Meridian Industrial Systems** enterprise data running across **Profile A (Local Open-Source)**, **Profile B (Databricks Free Edition)**, and **Profile C (Snowflake Free Trial)**, culminating in automated **Cross-Platform KPI Parity Verification**.

---

## Demo Agenda & Timing

| Segment | Duration | Audience Focus | What You Show |
|---|---|---|---|
| **1. Business Context & Strategy** | 5 min | CTO / Executives | Meridian pain points, ROI outcomes, Proposal 01–04 decision matrix |
| **2. Profile A: Local End-to-End Pipeline** | 12 min | Data Architects / Engineers | Synthetic data + fault injection, Bronze/Silver/Quarantine/Gold, CDC `MERGE`, dbt build, Streamlit BI |
| **3. Open Formats & Interoperability** | 5 min | Chief Data Architect | Local Delta Lake time travel + schema evolution, SHA-256 Parquet exchange vs. Iceberg REST |
| **4. Profile B: Databricks Free Edition** | 10 min | Lakehouse Evaluators | Unity Catalog Volumes, Serverless Spark Connect Medallion, Lakeflow SDP, 2XS SQL Warehouse |
| **5. Profile C: Snowflake Free Trial** | 10 min | Warehouse & FinOps Evaluators | XS Warehouses + Resource Monitor, Internal Stage + `COPY INTO`, Streams/Tasks, Dynamic Masking, dbt/Snowpark |
| **6. Cross-Platform Parity & Governance** | 3 min | All Stakeholders | `meridian parity` reconciling Local vs. Databricks vs. Snowflake (`<= 0.01%`), Honest Validation Matrix |

---

## Pre-Demo Preparation (5 Minutes Before Presenting)

```powershell
# 1. Activate the Python 3.12 virtual environment
.\.venv\Scripts\Activate.ps1

# 2. (Optional) Start simulated local PostgreSQL ERP container
docker compose up -d

# 3. Verify automated tests are green
pytest -v
```

---

## Segment 1: Business Context & Proposal Framing (5 Min)

1. Open [meridian_client_background.md](../business/meridian_client_background.md) and walk through Meridian's 6 fragmented legacy systems and \$18M–\$26M annual downtime/maintenance opportunity.
2. Open [system_architecture.md](../architecture/system_architecture.md) and emphasize:
   - **Vendor-neutral business definitions** shared across Databricks and Snowflake.
   - **Alternative architectures first** (ADR-001); hybrid only when justified.
   - **AI/ML as a downstream consumer** (`mart_ml_failure_features`), not isolated notebook experiments.
3. Point to the four tailored consulting proposals in `docs/proposals/` depending on the audience (Executive, Databricks, Snowflake, Hybrid).

---

## Segment 2: Profile A — Live Local Platform Execution (12 Min)

### Step 2.1 — Generate Synthetic Data & Run End-to-End Medallion + dbt Pipeline
```powershell
meridian run --scale small --seed 42
```
**Talking Points while it runs (~10–15 seconds):**
- Generates **20 related enterprise entities** (5 facilities, 250 assets, 25,000 sensor readings, work orders, failures, procurement, personnel, financials, production) plus a **synthetic CDC feed** (`I`/`U`/`D` + stale out-of-order event).
- Injects **controlled data quality faults** (duplicates, missing PKs, invalid timestamps, negative downtime, broken asset FKs, unexpected enums, schema drift column).
- **Bronze Layer (`data/bronze/`):** Immutable Delta Lake tables with `_ingested_at`, `_batch_id`, `_source_system`, `_source_file`.
- **Silver Layer (`data/silver/` & `data/quarantine/`):**
  - Applies CDC `MERGE` to `assets` (inserts `AST-99901`, updates active assets, soft-deletes a decommissioned asset, and **rejects the stale out-of-order update**).
  - Routes bad maintenance work orders and bad sensor readings to `quarantine` tables instead of silently dropping them.
- **Gold Layer (DuckDB + dbt Core):** Builds 7 conformed dimensions (including PII-masked `dim_personnel` and SCD Type 2 snapshot `snap_dim_asset_scd2`), 8 enterprise fact tables (with incremental `fact_sensor_reading`), 4 business marts, and runs all generic + custom singular dbt tests.

### Step 2.2 — Launch the Simulated REST/CDC Source API (Optional Live Call)
```powershell
# In a second terminal:
meridian serve-api
# Visit http://127.0.0.1:8000/docs (FastAPI Swagger UI)
# Call GET /api/v1/health and GET /api/v1/cdc/events?after_seq=0
```

### Step 2.3 — Launch the Executive & Asset Reliability Dashboard
```powershell
streamlit run src/meridian/dashboard/app.py
```
**Talking Points:**
- Walk through the Executive KPI strip (Active Assets, Failures, Downtime, Planned Maintenance %, Avg Plant OEE).
- Show **Facility Downtime vs. Maintenance Spend**, **Supplier OTIF % by Tier**, and the **Top Risk Assets (`mart_ml_failure_features`)** tab proving how governed Gold data feeds downstream predictive maintenance.

---

## Segment 3: Open Data Formats & Interoperability (5 Min)

```powershell
meridian interop
```
**Talking Points:**
- Shows **Delta Lake ACID Time Travel & Schema Evolution** locally: Version 0 has 2 rows (3 columns); Version 1 appends a new row with an evolved `risk_tier` column; both versions are queried deterministically.
- Exports `data/exchange/parquet_bundle/` with `exchange_manifest.json` (SHA-256 checksums) and `data/exchange/local_kpi_baseline.json`.
- **Architectural Honesty:** Explicitly note that exchanging Parquet files is *not* equivalent to transactional Iceberg REST catalog federation—open [interoperability.md](../architecture/interoperability.md) and [unity_catalog_snowflake_iceberg_rest.sql](../../platforms/enterprise_reference/interoperability/unity_catalog_snowflake_iceberg_rest.sql) to show the Profile D enterprise blueprint.

---

## Segment 4: Profile B — Databricks Free Edition Walkthrough (10 Min)

Follow [databricks_free_edition_guide.md](./databricks_free_edition_guide.md):
1. Show Unity Catalog schemas (`meridian_raw`, `meridian_bronze`, `meridian_silver`, `meridian_quarantine`, `meridian_gold`) and Managed Volume `/Volumes/workspace/meridian_raw/landing`.
2. Run notebooks `01_bronze_ingestion.py` -> `02_silver_transformation.py` -> `03_gold_dimensional_marts.py` on **Serverless Compute** (highlighting Spark Connect compatibility and zero classic cluster overhead).
3. Show `lakeflow_declarative_pipeline.sql` (declarative data quality `EXPECT` constraints) and `01_executive_kpis.sql` on the 2X-Small Serverless SQL Warehouse.
4. Run `04_parity_export.py` and save the printed JSON as `data/exchange/databricks_kpi_export.json`.

---

## Segment 5: Profile C — Snowflake Free Trial Walkthrough (10 Min)

Follow [snowflake_free_trial_guide.md](./snowflake_free_trial_guide.md):
1. Show FinOps-first setup (`00_setup_warehouses_and_monitors.sql`): `XSMALL` warehouses, `AUTO_SUSPEND = 60`, `MERIDIAN_TRIAL_MONITOR` (15-credit cap), and least-privilege RBAC roles.
2. Show Internal Stage `@MERIDIAN_RAW_STAGE` + `COPY INTO` (`01_raw_stages_and_copy.sql`) — zero external cloud storage costs.
3. Show `02_streams_and_tasks_cdc.sql` (Streams + `MERGE INTO` + `SUSPENDED` Task triggered on-demand via `EXECUTE TASK`).
4. Show `04_governance_masking_and_tags.sql` (Dynamic Data Masking on `PERSONNEL.full_name` and `email`).
5. Run `dbt build --target snowflake_trial` (or `03_dynamic_tables_and_marts.sql`) and save the `PARITY_KPI_JSON` output as `data/exchange/snowflake_kpi_export.json`.
6. Finish with `05_cost_reporting_and_suspend.sql` to display exact trial credits consumed and explicitly suspend all warehouses.

---

## Segment 6: Cross-Platform KPI Parity Verification (3 Min)

```powershell
# Reconcile Databricks Free Edition against Local DuckDB baseline
meridian parity data/exchange/databricks_kpi_export.json

# Reconcile Snowflake Free Trial against Local DuckDB baseline
meridian parity data/exchange/snowflake_kpi_export.json
```
**Closing Message:**
- Every canonical executive metric (`total_facilities`, `total_active_assets`, `total_failures`, `total_downtime_hours`, `total_maintenance_cost_usd`, `planned_maintenance_pct`, `supplier_otif_pct`, `total_incidents`, `total_units_produced`, `avg_oee_pct`) reconciles within `<= 0.01%` across all three environments.
- Close by reviewing [validation_status.md](../validation_status.md) to reinforce transparency on what is locally tested vs. cloud-validated vs. enterprise reference design.

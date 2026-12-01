# Profile C: Snowflake Free Trial Deployment & FinOps Guide

> **Cost & Authorization Guardrail:** Do **not** activate your 30-day Snowflake Free Trial until you have validated Profile A locally. Do **not** add a credit card, upgrade the account, or provision paid external cloud buckets without explicit authorization.

## 1. FinOps-First Defaults

Every Snowflake script in `platforms/snowflake/` enforces strict trial credit protection:
- **X-Small (`XSMALL`)** warehouses only.
- **`AUTO_SUSPEND = 60`** seconds and **`INITIALLY_SUSPENDED = TRUE`**.
- **Resource Monitor (`MERIDIAN_TRIAL_MONITOR`)** capping consumption at **15 credits** (well within the ~400-credit trial).
- **Internal Stages (`@MERIDIAN_RAW_STAGE`)** so zero AWS S3 / Azure Blob / GCS storage costs are incurred.
- **Tasks & Dynamic Tables** created or placed in **`SUSPENDED`** state immediately after demo execution.

## 2. Step-by-Step Setup & Deployment

### Step 1 — Create Free Trial Account
1. Sign up at [Snowflake Free Trial](https://signup.snowflake.com/).
2. Select **Enterprise Edition** (needed to demonstrate Dynamic Data Masking and Dynamic Tables; still free within trial credits) and choose a nearby cloud region.
3. Log in to **Snowsight** using your initial `ACCOUNTADMIN` user.

### Step 2 — Provision Warehouses, Resource Monitor, RBAC & Schemas
1. Open a Snowsight SQL Worksheet and execute [00_setup_warehouses_and_monitors.sql](../../platforms/snowflake/sql/00_setup_warehouses_and_monitors.sql).
2. Grant `MERIDIAN_TRANSFORM_ROLE` and `MERIDIAN_ANALYST_ROLE` to your user:
   ```sql
   GRANT ROLE MERIDIAN_TRANSFORM_ROLE TO USER <YOUR_USERNAME>;
   GRANT ROLE MERIDIAN_ANALYST_ROLE TO USER <YOUR_USERNAME>;
   ```

### Step 3 — Upload Synthetic Parquet Data to Internal Stage
1. Generate `small` (or `smoke`) datasets locally:
   ```powershell
   meridian generate --scale small --seed 42
   ```
2. Upload `data/raw/parquet/*.parquet` to `@MERIDIAN_DW.RAW.MERIDIAN_RAW_STAGE`:
   - **Option A (Snowsight UI):** Navigate to **Data -> Databases -> MERIDIAN_DW -> RAW -> Stages -> MERIDIAN_RAW_STAGE** -> **+ Files** -> select all `.parquet` files.
   - **Option B (SnowSQL CLI):**
     ```sql
     PUT file://data/raw/parquet/*.parquet @MERIDIAN_DW.RAW.MERIDIAN_RAW_STAGE AUTO_COMPRESS=FALSE;
     ```
3. Run [01_raw_stages_and_copy.sql](../../platforms/snowflake/sql/01_raw_stages_and_copy.sql) and [02_streams_and_tasks_cdc.sql](../../platforms/snowflake/sql/02_streams_and_tasks_cdc.sql).
4. Trigger the CDC task once on demand:
   ```sql
   EXECUTE TASK MERIDIAN_DW.SILVER.TASK_APPLY_ASSET_CDC;
   ```

### Step 4 — Deploy dbt Core Against Snowflake Trial
1. Install the Snowflake dbt adapter in your venv (only when ready for Profile C):
   ```powershell
   uv pip install --python .venv\Scripts\python.exe dbt-snowflake
   ```
2. Copy `dbt_project/profiles.yml.example` to `dbt_project/profiles.yml` and populate `.env` with `SNOWFLAKE_ACCOUNT`, `SNOWFLAKE_USER`, `SNOWFLAKE_PASSWORD`.
3. Execute dbt:
   ```powershell
   dbt build --project-dir dbt_project --profiles-dir dbt_project --target snowflake_trial
   ```

### Step 5 — Governance Masking, Dynamic Tables & Optional Snowpark Scoring
1. Run [04_governance_masking_and_tags.sql](../../platforms/snowflake/sql/04_governance_masking_and_tags.sql) to demonstrate Dynamic Data Masking on employee PII.
2. Run [03_dynamic_tables_and_marts.sql](../../platforms/snowflake/sql/03_dynamic_tables_and_marts.sql) and copy the `PARITY_KPI_JSON` result to `data/exchange/snowflake_kpi_export.json`.
3. *(Optional)* Run `python platforms/snowflake/snowpark/asset_failure_risk_scoring.py` to score high-risk assets in-place via Snowpark Python.

### Step 6 — Verify Parity & Suspend All Warehouses (Evidence Capture)
1. Reconcile against Profile A Local DuckDB:
   ```powershell
   meridian parity data/exchange/snowflake_kpi_export.json
   ```
2. **Always finish** by running [05_cost_reporting_and_suspend.sql](../../platforms/snowflake/sql/05_cost_reporting_and_suspend.sql) to record exact credits used and explicitly suspend all three warehouses.

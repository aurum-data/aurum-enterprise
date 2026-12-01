# Profile B: Databricks Free Edition Deployment & Demo Guide

> **Usage Policy:** Databricks Free Edition is strictly for personal learning, experimentation, and noncommercial portfolio validation. Do not connect live customer systems or use it for commercial delivery.

## 1. Free Edition Constraints Accounted For

Our Profile B implementation (`platforms/databricks/`) is engineered specifically for current Databricks Free Edition constraints:
- **Serverless-Only Compute:** All notebooks use Spark Connect-compatible Python/SQL APIs only (no RDDs, no `.cache()`, no custom Spark confs, no classic clusters).
- **Mandatory Unity Catalog:** Uses Unity Catalog schemas and Managed Volumes (`/Volumes/workspace/meridian_raw/landing`) instead of legacy DBFS.
- **Quotas:** Uses 1 SQL Warehouse (capped at 2X-Small), <= 4 job tasks (within the 5-task concurrency limit), and 1 Lakeflow Spark Declarative Pipeline.
- **Restricted Outbound Networking:** Synthetic data is generated locally (`small` or `smoke` scale) and uploaded directly into a Unity Catalog Volume.

## 2. Step-by-Step Setup & Deployment

### Step 1 — Generate Small/Smoke Dataset Locally
```powershell
.\.venv\Scripts\Activate.ps1
meridian generate --scale small --seed 42
```
This creates 21 compact Parquet files in `data/raw/parquet/`.

### Step 2 — Sign Up & Create Unity Catalog Objects
1. Sign in to [Databricks Free Edition](https://www.databricks.com/try-databricks).
2. Open **SQL Editor**, select the default **2X-Small Serverless SQL Warehouse**, and run [00_unity_catalog_setup.sql](../../platforms/databricks/sql/00_unity_catalog_setup.sql).
   - Creates schemas: `meridian_raw`, `meridian_bronze`, `meridian_silver`, `meridian_quarantine`, `meridian_gold` inside catalog `workspace`.
   - Creates Managed Volume: `workspace.meridian_raw.landing`.

### Step 3 — Upload Parquet Files to Unity Catalog Volume
1. In the left sidebar, open **Catalog** -> `workspace` -> `meridian_raw` -> **Volumes** -> `landing`.
2. Click **Upload to this volume** and select all `.parquet` files from `data/raw/parquet/`.

### Step 4 — Deploy & Run Notebooks (Manual UI or DAB)
Because Free Edition may restrict automated CLI/OAuth authentication depending on workspace settings, **manual import via Workspace UI** is always supported:
1. Open **Workspace** -> your user folder -> create folder `meridian-accelerator`.
2. Import the 4 notebooks from `platforms/databricks/notebooks/`:
   - `01_bronze_ingestion.py`
   - `02_silver_transformation.py`
   - `03_gold_dimensional_marts.py`
   - `04_parity_export.py`
3. Attach each notebook to **Serverless** compute and run them in order (`01` -> `04`).
4. *(Optional CLI / DAB path if PAT auth is enabled)*:
   ```powershell
   databricks bundle validate -t free_edition
   databricks bundle deploy -t free_edition
   databricks bundle run meridian_medallion_job -t free_edition
   ```

### Step 5 — Optional Lakeflow Spark Declarative Pipeline & SQL Dashboard
1. Open **Jobs & Pipelines** -> **Create ETL Pipeline** -> paste [lakeflow_declarative_pipeline.sql](../../platforms/databricks/pipelines/lakeflow_declarative_pipeline.sql) -> run once (manual trigger, not continuous).
2. Open **SQL Editor** and run [01_executive_kpis.sql](../../platforms/databricks/sql/01_executive_kpis.sql) to inspect plant reliability and quarantine audit counts.

### Step 6 — Capture Parity Evidence
1. Copy the JSON printed by `04_parity_export.py` into `data/exchange/databricks_kpi_export.json`.
2. Run locally:
   ```powershell
   meridian parity data/exchange/databricks_kpi_export.json
   ```

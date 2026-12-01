# Proposal 03: Snowflake Cloud Data Warehouse, dbt Core & FinOps Modernization

**Prepared For:** Chief Data Architect, Corporate Controller & Director of BI — Meridian Industrial Systems  
**Prepared By:** Aurum Enterprise Data Practice  
**Target Platform:** Snowflake Cloud Data Platform + dbt Core + Snowpark Python

---

## 1. Architectural Thesis

For enterprises whose primary bottleneck is **governed SQL analytics, financial auditability, high-concurrency executive BI, and rapid analyst self-service**, **Snowflake paired with dbt Core** delivers the fastest time-to-value with minimal infrastructure operations overhead.

By separating compute (**Virtual Warehouses**) by workload—`INGEST_WH`, `TRANSFORM_WH`, and `BI_WH`—Meridian achieves zero resource contention between nightly ERP loads, dbt transformations, and Monday morning executive dashboards, while enforcing strict per-workload FinOps budgets via **Resource Monitors**.

## 2. Target Technical Architecture

- **Ingestion & CDC:** Internal or cloud-integrated stages with `COPY INTO` into `RAW`, paired with **Snowflake Streams**, idempotent `MERGE INTO`, and **Tasks** for incremental CDC processing.
- **Transformation & Dimensional Modeling:** **dbt Core** (`dbt-snowflake`) owning staging, intermediate, conformed dimensions (`DIM_FACILITY`, `DIM_ASSET`, `DIM_SUPPLIER`, `DIM_PART`, `DIM_PERSONNEL`), SCD Type 2 snapshots (`snap_dim_asset_scd2`), 8 fact tables, and automated data quality tests.
- **Declarative Freshness:** **Snowflake Dynamic Tables** for downstream operational marts where automated incremental refresh is justified.
- **In-Platform ML Scoring:** **Snowpark Python** (`asset_failure_risk_scoring.py`) executes failure-risk scoring directly inside Snowflake without exporting governed data.
- **Governance & Compliance:** Role-Based Access Control (RBAC), Object Tagging (`DATA_CLASSIFICATION`, `DATA_DOMAIN`), and **Dynamic Data Masking** protecting employee PII (`full_name`, `email`) for non-HR roles.
- **FinOps Guardrails:** Right-sized `XSMALL`–`MEDIUM` warehouses, 60-second `AUTO_SUSPEND`, Resource Monitors with automated suspend triggers, and daily metering dashboards (`WAREHOUSE_METERING_HISTORY`).

## 3. 10-Week Implementation Plan

| Phase | Weeks | Key Deliverables | Exit Criteria |
|---|---|---|---|
| **Phase 1** | 1–2 | Account setup, RBAC hierarchy, Warehouses, Resource Monitors, Terraform IaC | Zero over-privileged `ACCOUNTADMIN` usage in pipelines |
| **Phase 2** | 3–5 | Stages, `COPY INTO` raw ingestion, Streams & Tasks CDC pipeline, Quarantine routing | Idempotent replay & CDC out-of-order tests passing |
| **Phase 3** | 6–8 | Full `dbt_project` deployment (`dbt build`), SCD2 snapshots, Dynamic Data Masking | 100% dbt generic & custom singular tests green |
| **Phase 4** | 9–10 | Snowpark failure risk scoring, Snowsight BI dashboards, FinOps metering & handover | Credit consumption within budget; parity verified |

## 4. Live Demonstration Scope (Snowflake Free Trial)

During our live walkthrough (see [snowflake_free_trial_guide.md](../demo/snowflake_free_trial_guide.md)), we run the exact same synthetic Meridian datasets on a **cost-guarded Snowflake Free Trial** (`XSMALL` warehouses, `AUTO_SUSPEND = 60`, `SUSPENDED` tasks by default, Resource Monitor cap of 15 credits) and verify identical KPIs against Profile A Local DuckDB.

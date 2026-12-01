# System Architecture — Enterprise Data Platform Accelerator

## 1. Architectural Philosophy

This accelerator implements **two independent, functionally comparable target architectures**—a **Databricks Lakehouse** and a **Snowflake Cloud Data Warehouse**—plus a **zero-cost Local Development Profile** that executes the entire logical architecture without cloud accounts or paid services.

> **Core Principle:** Treat Databricks and Snowflake as **alternative enterprise architectures first**, not as a mandatory dual-platform deployment. Deploy a hybrid architecture only when an explicit organizational driver exists (e.g., post-merger coexistence, existing BI estate on Snowflake + ML engineering on Databricks). See [ADR-001: Dual-Platform Strategy](./adr_001_dual_platform_strategy.md).

## 2. End-to-End Logical Architecture

```mermaid
flowchart LR
    subgraph Sources["Simulated Meridian Enterprise Sources"]
        PG["PostgreSQL ERP\n(Facilities, Assets, Financials)"]
        API["FastAPI CMMS & SRM\n(Work Orders, Suppliers, CDC Feed)"]
        FILES["Batch & Incremental Files\n(CSV, JSONL, Parquet Telemetry)"]
    end

    subgraph Ingest["Ingestion & Orchestration"]
        ING["Idempotent Ingestion Engine\nWatermarking | Checkpointing\nRetry + Backoff | Dead-Letter"]
    end

    subgraph Platform["Target Data Platform (Profile A / B / C)"]
        B["Bronze / Raw Layer\nImmutable + Ingestion Metadata\nReplayable History"]
        S["Silver / Staging Layer\nValidation | Dedup | CDC MERGE\nQuarantine Tables"]
        G["Gold / Core & Marts\nConformed Dims (SCD1/SCD2)\nFact Tables | KPIs | ML Features"]
    end

    subgraph Consumers["Governed Consumers"]
        BI["Executive & Ops BI\n(Streamlit / Databricks SQL / Snowsight)"]
        ML["Downstream AI / ML\n(Failure Risk Feature Store)"]
        PAR["Cross-Platform Parity\nVerification Engine"]
    end

    PG --> ING
    API --> ING
    FILES --> ING
    ING --> B
    B --> S
    S --> G
    G --> BI
    G --> ML
    G --> PAR
```

## 3. Four Deployment Profiles

| Profile | Target Environment | Compute & Storage | Purpose | Cloud Cost |
|---|---|---|---|---|
| **Profile A** | Local Development | Python, DuckDB, Delta Lake (`deltalake`), Parquet, dbt-duckdb, PostgreSQL (Docker), FastAPI, Streamlit | Full end-to-end development, CI, automated tests, and zero-cost demos | \$0 |
| **Profile B** | Databricks Free Edition | Serverless Notebooks, Unity Catalog Volumes & Managed Delta Tables, Lakeflow Jobs/SDP, 2XS SQL Warehouse | Cloud lakehouse demonstration & portfolio validation | \$0 (Free Edition, noncommercial) |
| **Profile C** | Snowflake Free Trial | X-Small Virtual Warehouses (60s auto-suspend), Internal Stages, Streams, Tasks (suspended by default), Dynamic Tables, dbt-snowflake, Snowpark | Cloud data warehouse demonstration with strict FinOps guardrails | \$0 (30-day / \$400 trial credits) |
| **Profile D** | Enterprise Production Reference | Terraform IaC, PrivateLink/VNet, SSO/SCIM, Service Principals, Multi-Env CI/CD, Iceberg REST Catalog Integration | Production blueprint (reference-only; not deployed in free tiers) | N/A (Reference Design) |

## 4. Platform Component Mapping

| Capability | Profile A (Local) | Profile B (Databricks Free) | Profile C (Snowflake Trial) |
|---|---|---|---|
| **Raw Landing** | Local Parquet / Delta (`data/bronze/`) | Unity Catalog Volumes -> Bronze Delta Tables | Internal Stage (`@MERIDIAN_RAW_STAGE`) -> `RAW` schema (`COPY INTO`) |
| **Cleansing & CDC** | Python + Delta Lake `merge()` + Quarantine | PySpark / Spark SQL `MERGE INTO` + Quarantine Delta | Streams + `MERGE INTO` + Tasks (`SUSPENDED` by default) + Quarantine table |
| **Dimensional Modeling** | dbt Core (`dbt-duckdb`) + DuckDB | PySpark/SQL Notebooks + Lakeflow SDP + dbt-databricks | dbt Core (`dbt-snowflake`) + Dynamic Tables |
| **SCD Type 2** | dbt Snapshots (`snap_dim_asset_scd2`) | Delta `MERGE` / Lakeflow `APPLY CHANGES` | dbt Snapshots / Dynamic Tables |
| **Governance & PII** | Data Contracts + Governance Policy Catalog | Unity Catalog RBAC + Column Tags | Snowflake RBAC + Dynamic Data Masking + Object Tags |
| **BI & Analytics** | Streamlit Executive Dashboard | Databricks SQL (2XS Warehouse) | Snowsight Dashboards + Cost Metering Views |
| **ML Feature Consumer** | `mart_ml_failure_features` (DuckDB/Parquet) | Gold Feature Delta Table | Snowpark Python risk scoring (`asset_failure_risk_scoring.py`) |

## 5. Processing Semantics (Honest Classification)

- **Batch & Microbatch Processing:** All local, Databricks Free, and Snowflake Trial pipelines operate in **batch** or **scheduled microbatch** mode. None are represented as sub-second real-time streaming.
- **CDC Semantics:** Source systems emit an explicit synthetic change-event feed (`op IN ('I', 'U', 'D')`, `event_ts`, `seq_id`). Downstream Silver/Staging layers apply idempotent `MERGE` semantics (handling out-of-order events, duplicates, and soft deletes) equivalent to Debezium/DMS CDC feeds.
- **Local Substitutions:** Profile A uses `deltalake` (Rust delta-rs) and DuckDB in place of distributed Spark clusters and Snowflake virtual warehouses. Business SQL logic in `dbt_project/` is shared across targets while physical storage/compute directives adapt per platform.

# Enterprise Logical & Dimensional Data Model

## 1. Modeling Principles

Meridian's enterprise data model follows Kimball dimensional modeling principles in the Gold / Core Warehouse layer while maintaining immutable raw history in Bronze and cleansed, normalized 3NF-aligned entities in Silver.

- **Surrogate Keys:** Deterministic hash surrogate keys (`*_sk`) generated via reusable dbt macro (`surrogate_key`) so keys remain consistent across DuckDB, Databricks, and Snowflake.
- **Natural Keys:** Preserved (`facility_id`, `asset_id`, `part_id`, `supplier_id`, `personnel_id`) for source traceability and reconciliation.
- **SCD Type 1 & Type 2:**
  - **SCD Type 1:** Reference attributes (`DIM_ASSET_TYPE`, `DIM_PART` descriptions).
  - **SCD Type 2:** Historical state tracking for `DIM_ASSET` (facility transfers, criticality changes, status transitions) implemented via dbt snapshot `snap_dim_asset_scd2` (`dbt_valid_from`, `dbt_valid_to`).
- **Late-Arriving Dimensions:** Unknown member sentinel row (`_sk = 'UNKNOWN'`, natural key `'UNKNOWN'`) prevents fact drops while logging referential violations to quarantine/audit metrics.
- **Explicit Grain:** Every fact table declares an unambiguous grain enforced by automated dbt uniqueness and not-null tests.

## 2. Core Enterprise Dimensional ERD

```mermaid
erDiagram
    DIM_DATE ||--o{ FACT_SENSOR_READING : "reading_date_key"
    DIM_DATE ||--o{ FACT_MAINTENANCE : "opened_date_key"
    DIM_DATE ||--o{ FACT_EQUIPMENT_FAILURE : "failure_date_key"
    DIM_DATE ||--o{ FACT_INVENTORY_TRANSACTION : "txn_date_key"
    DIM_DATE ||--o{ FACT_PROCUREMENT : "order_date_key"
    DIM_DATE ||--o{ FACT_OPERATIONAL_INCIDENT : "incident_date_key"
    DIM_DATE ||--o{ FACT_FINANCIAL_TRANSACTION : "txn_date_key"
    DIM_DATE ||--o{ FACT_PRODUCTION : "production_date_key"

    DIM_FACILITY ||--o{ DIM_ASSET : "hosts"
    DIM_ASSET_TYPE ||--o{ DIM_ASSET : "classifies"
    DIM_FACILITY ||--o{ FACT_PRODUCTION : "produces_at"
    DIM_FACILITY ||--o{ FACT_FINANCIAL_TRANSACTION : "incurs"
    DIM_FACILITY ||--o{ FACT_OPERATIONAL_INCIDENT : "occurs_at"

    DIM_ASSET ||--o{ FACT_SENSOR_READING : "emits"
    DIM_ASSET ||--o{ FACT_MAINTENANCE : "serviced_by"
    DIM_ASSET ||--o{ FACT_EQUIPMENT_FAILURE : "experiences"
    DIM_ASSET ||--o{ FACT_OPERATIONAL_INCIDENT : "involved_in"

    DIM_PERSONNEL ||--o{ FACT_MAINTENANCE : "assigned_technician"
    DIM_PERSONNEL ||--o{ FACT_OPERATIONAL_INCIDENT : "involved_personnel"

    DIM_PART ||--o{ FACT_INVENTORY_TRANSACTION : "moves"
    DIM_PART ||--o{ FACT_PROCUREMENT : "ordered"
    DIM_SUPPLIER ||--o{ FACT_PROCUREMENT : "supplies"
```

## 3. Conformed Dimensions

| Table | Natural Key | SCD Type | Description & Key Attributes |
|---|---|---|---|
| `DIM_DATE` | `date_day` | Static | Calendar date, year, quarter, month, week, season, is_weekend |
| `DIM_FACILITY` | `facility_id` | Type 1 | Plant name, region, country, timezone, capacity_tier, operating_cost_per_hour |
| `DIM_ASSET_TYPE` | `asset_type_id` | Type 1 | Category (CNC, Press, Turbine, Compressor, Packaging), expected_mtbf_hours, criticality_default |
| `DIM_ASSET` | `asset_id` | **Type 2** (`snap_dim_asset_scd2`) + Type 1 current view | Facility assignment, asset_type_id, install_date, criticality, status, operating_hours_total |
| `DIM_SUPPLIER` | `supplier_id` | Type 1 | Supplier name, region, tier, contracted_lead_time_days, quality_rating |
| `DIM_PART` | `part_id` | Type 1 | Part SKU, category, unit_cost, reorder_point, is_critical_spare |
| `DIM_PERSONNEL` | `personnel_id` | Type 1 (PII Governed) | Facility, role, qualification_level, certification_expiry_date, masked PII (`full_name`, `email`) |

## 4. Enterprise Fact Tables

| Table | Grain | Key Measures |
|---|---|---|
| `FACT_SENSOR_READING` | One reading per asset per sensor timestamp | `temperature_c`, `vibration_mm_s`, `pressure_bar`, `rpm`, `anomaly_flag` |
| `FACT_MAINTENANCE` | One maintenance work order | `labor_hours`, `parts_cost`, `total_cost`, `downtime_hours`, `is_planned`, `parts_shortage_delay_hours` |
| `FACT_EQUIPMENT_FAILURE` | One equipment failure event | `downtime_hours`, `estimated_lost_production_cost`, `failure_mode_id`, `severity` |
| `FACT_INVENTORY_TRANSACTION` | One inventory movement event | `quantity_change`, `unit_cost`, `transaction_value`, `is_stockout_event` |
| `FACT_PROCUREMENT` | One purchase order & delivery record | `quantity_ordered`, `unit_price`, `total_order_value`, `promised_lead_days`, `actual_lead_days`, `is_on_time_in_full` |
| `FACT_OPERATIONAL_INCIDENT` | One safety or operational incident | `severity_score`, `lost_hours`, `financial_impact`, `technician_qualified_flag` |
| `FACT_FINANCIAL_TRANSACTION` | One financial ledger posting | `amount_usd`, `category` (Maintenance, Energy, Labor, Procurement, Revenue) |
| `FACT_PRODUCTION` | One daily production record per facility | `units_produced`, `target_units`, `scrap_units`, `oee_pct`, `operating_hours` |

## 5. Business-Facing Data Marts & ML Feature Table

- `MART_EXECUTIVE_KPI_SUMMARY`: Single-row and per-facility executive KPI rollup (total downtime, MTBF, planned maintenance ratio, supplier OTIF %, stockout delay rate, incident count, production OEE, total maintenance spend). Used as the canonical **Cross-Platform Parity Contract**.
- `MART_ASSET_RELIABILITY`: Asset-level reliability, failure frequency, average pre-failure vibration/temperature, and maintenance cost per operating hour.
- `MART_SUPPLY_CHAIN_HEALTH`: Supplier OTIF, lead-time variance, critical part stockout correlation with maintenance repair delays.
- `MART_ML_FAILURE_FEATURES`: Downstream ML-ready feature dataset combining rolling sensor telemetry aggregates, asset age, maintenance recency, and historical failure counts per asset.

## 6. Source-to-Target Lineage

```mermaid
flowchart LR
    RAW["20 Synthetic Source Entities\n(CSV, JSONL, Parquet, PG, API, CDC)"] --> BRONZE["Bronze Layer\n+ _ingested_at, _batch_id, _source_system"]
    BRONZE --> SILVER["Silver Layer\nDedup, Type Cast, Null Policy, CDC MERGE"]
    BRONZE --> QUAR["Quarantine Tables\nInvalid IDs, Bad Timestamps, FK Violations"]
    SILVER --> STG["dbt Staging Views\nstg_*"]
    STG --> INT["dbt Intermediate\nint_*"]
    INT --> CORE["dbt Core Warehouse\ndim_* & fact_* + snap_dim_asset_scd2"]
    CORE --> MARTS["dbt Business Marts\nmart_*"]
```

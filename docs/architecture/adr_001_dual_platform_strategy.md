# ADR-001: Dual-Platform Reference Strategy (Databricks vs. Snowflake vs. Hybrid)

- **Status:** Accepted
- **Date:** 2026-12-01
- **Decision Makers:** Principal Enterprise Data Architect, Data Practice Leadership

## Context

Enterprise clients frequently ask whether to standardize on **Databricks**, **Snowflake**, or **both**. Consulting teams and architects must be able to evaluate both platforms objectively against identical business requirements and data models—without introducing gratuitous multi-platform complexity.

## Decision

1. **Alternative Architectures First:** Implement both Databricks (Lakehouse) and Snowflake (Cloud Data Warehouse) as complete, independent implementations fed by the exact same synthetic Meridian Industrial Systems datasets.
2. **Conformed Business Logic, Native Physical Execution:** Share dimensional definitions, grain, and KPI formulas across both platforms, verified by an automated **Cross-Platform Parity Engine**, while allowing each platform to use its idiomatic physical patterns (Delta Lake + Spark SQL/Lakeflow vs. Virtual Warehouses + Streams/Tasks/Dynamic Tables + dbt).
3. **Hybrid Only With Business Justification:** Document interoperability (Apache Iceberg / Unity Catalog REST / Parquet exchange) as an **optional** enterprise pattern reserved for legitimate triggers:
   - M&A consolidation where acquired entities already run both platforms.
   - Heavy unstructured/telemetry/ML workloads on Databricks coexisting with an entrenched enterprise BI/Finance warehouse on Snowflake.
   - Regulatory or multi-cloud exit-strategy mandates requiring open table formats on customer-owned object storage.

## Trade-Offs Evaluated

| Dimension | Databricks Lakehouse | Snowflake Cloud Data Warehouse | Hybrid (Both) |
|---|---|---|---|
| **Best Fit** | High-volume telemetry, complex Python/Spark engineering, unified Data + AI/ML | SQL-centric enterprise BI, governed financial reporting, rapid analyst self-service | Large multi-division enterprises with distinct ML + BI estates |
| **Operational Overhead** | Low with Serverless; moderate in enterprise VPC/cluster governance | Very low for SQL warehousing; predictable credit-based FinOps | High (dual governance, egress risk, dual skillsets, catalog federation) |
| **Open Table Formats** | Native Delta Lake + UniForm (Iceberg) + Unity Catalog | Native Snowflake tables + Apache Iceberg Tables (REST catalog support) | Requires strict governance over single-writer ownership |
| **Cost Predictability** | DBU + cloud compute; strong for heavy ETL/ML | Credit-per-second virtual warehouses; strong for spiky BI concurrency | Risk of paying twice for storage/compute if poorly governed |

## Consequences

- Every business KPI (`total_downtime_hours`, `mtbf_hours`, `total_maintenance_cost`, `supplier_otif_rate`, `incident_count`, `total_production_units`) must reconcile within a strict tolerance (`<= 0.01%`) across Profile A (Local), Profile B (Databricks), and Profile C (Snowflake).
- Consulting proposals in `docs/proposals/` present clear decision criteria rather than vendor bias.

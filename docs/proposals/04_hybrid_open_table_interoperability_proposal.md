# Proposal 04: Hybrid Open-Table Interoperability & Multi-Platform Governance Strategy

**Prepared For:** Enterprise Architecture Board & CTO — Meridian Industrial Systems  
**Prepared By:** Aurum Enterprise Data Practice  
**Focus:** Apache Iceberg, Delta Lake UniForm, Unity Catalog REST Federation & Vendor Lock-In Mitigation

---

## 1. When Is a Hybrid Architecture Justified?

Our default architectural recommendation is to **standardize on a single primary platform** (Proposal 02 or Proposal 03) to avoid duplicated governance, dual skillsets, and cross-platform data movement costs.

However, a **governed hybrid architecture** is justified when Meridian faces one or more of the following realities:
1. **Post-Acquisition Coexistence:** Acquired industrial subsidiaries already operate Snowflake for Finance/ERP BI while core Reliability Engineering runs Databricks for telemetry and ML.
2. **Exit-Strategy & Lock-In Mitigation:** Board or regulatory mandates require all Tier-1 enterprise data assets to reside in **open table formats** (Apache Iceberg / Delta Lake) on customer-owned object storage.
3. **Best-of-Breed Workload Split:** High-volume PySpark/ML feature engineering on Databricks feeding zero-copy governed SQL BI marts in Snowflake.

## 2. Reference Interoperability Architecture

- **Single Copy of Data on Customer Cloud Storage:** Store Gold analytical tables in Apache Iceberg (or Delta Lake with UniForm Iceberg metadata) on customer-owned S3/ADLS/GCS in a **single cloud region** to eliminate egress charges.
- **Metadata Federation (Not File Copying):** Connect Snowflake to Databricks Unity Catalog via Snowflake's **Iceberg REST `CATALOG INTEGRATION`** and **Catalog-Linked Database** (`platforms/enterprise_reference/interoperability/unity_catalog_snowflake_iceberg_rest.sql`), authenticated via OAuth 2.0 Service Principals.
- **Single-Writer Ownership Rule:** Every shared table has exactly **one owning write engine** (e.g., Databricks writes Gold reliability marts; Snowflake reads zero-copy via Iceberg REST). Simultaneous uncoordinated multi-engine writes are prohibited by policy.

## 3. Honest Distinction: Transactional Open Tables vs. Parquet File Exchange

| Capability | File-Based Parquet Exchange (Free-Tier Demo) | Transactional Iceberg REST / UniForm (Enterprise Profile D) |
|---|---|---|
| **Storage Footprint** | Duplicated across platforms | Single copy on customer object storage |
| **ACID & Snapshot Isolation** | None (file-level overwrite risk) | Full snapshot isolation & time travel |
| **Schema Evolution** | Manual DDL sync required | Field-ID tracked, automatic catalog discovery |
| **Governance** | Re-implemented per platform | Federated metadata & vended credentials |

## 4. Recommended Adoption Path

1. **Immediate (Zero Cloud Cost):** Validate Delta Lake ACID time travel, schema evolution, and SHA-256 Parquet exchange manifests locally (`meridian interop`).
2. **Pilot (6 Weeks in Enterprise Accounts):** Provision a single co-located S3/ADLS bucket, configure Unity Catalog External Access + Snowflake `EXTERNAL VOLUME` + `CATALOG INTEGRATION`, and validate zero-copy read latency on `MART_EXECUTIVE_KPI_SUMMARY`.
3. **Production Rollout:** Enforce single-writer governance, automated snapshot retention/compaction, and SIEM audit logging across both platforms.

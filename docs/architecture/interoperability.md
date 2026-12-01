# Open Data Formats & Cross-Platform Interoperability

## 1. Strategic Context

Modern enterprise data platforms separate **storage** from **compute** using open file formats (**Apache Parquet**) and transactional open table formats (**Delta Lake**, **Apache Iceberg**). Adopting open formats reduces vendor lock-in, enables zero-copy sharing across engines, and provides ACID transactions, schema evolution, table snapshots, and time travel.

## 2. Format Comparison

| Capability | Raw Apache Parquet | Delta Lake | Apache Iceberg |
|---|---|---|---|
| **ACID Transactions** | No (file-level only) | Yes (`_delta_log` JSON/checkpoint) | Yes (snapshot metadata tree) |
| **Time Travel & Snapshots** | Manual folder partitioning | Native (`VERSION AS OF` / `TIMESTAMP AS OF`) | Native (`AT (SNAPSHOT => ...)` / `TIMESTAMP`) |
| **Schema Evolution** | Fragile across files | Native (`mergeSchema`, column mapping) | Native (field-ID based, safe renames) |
| **Primary Ecosystem** | Universal columnar format | Databricks native (+ UniForm Iceberg metadata) | Snowflake, Trino, Spark, Flink, Polaris, Unity Catalog |

> **Important Distinction:** Exchanging raw **Parquet files** between platforms is **not equivalent** to sharing a transactionally managed **Iceberg** or **Delta** table. Raw Parquet exchange lacks concurrent reader/writer isolation, atomic multi-file commits, schema-ID evolution, and catalog-enforced governance.

## 3. Enterprise Interoperability Architecture (Unity Catalog <-> Snowflake Iceberg REST)

```mermaid
flowchart LR
    subgraph Storage["Customer-Owned Cloud Object Storage (S3 / ADLS / GCS)"]
        ICE["Managed Apache Iceberg / Delta UniForm Tables\n(Data Parquet + Iceberg Metadata JSON)"]
    end

    subgraph Databricks["Databricks Enterprise"]
        UC["Unity Catalog\n(Iceberg REST Catalog Endpoint)"]
        DBX_COMP["Databricks Compute\n(Spark / SQL / ML)"]
        DBX_COMP --> UC
        UC --> ICE
    end

    subgraph Snowflake["Snowflake Enterprise"]
        CAT_INT["CATALOG INTEGRATION\n(CATALOG_SOURCE = ICEBERG_REST)"]
        EXT_VOL["EXTERNAL VOLUME\n(IAM Role / Storage Integration)"]
        SF_WH["Snowflake Virtual Warehouse\n(Catalog-Linked DB / Iceberg Tables)"]
        SF_WH --> CAT_INT
        SF_WH --> EXT_VOL
        CAT_INT -. "REST Metadata API (OAuth2)" .-> UC
        EXT_VOL --> ICE
    end
```

### Key Enterprise Requirements (Profile D — Reference Architecture)

1. **Authentication:** OAuth 2.0 client credentials (Databricks Service Principal) configured in Snowflake `CATALOG INTEGRATION` (`OAUTH_CLIENT_ID`, `OAUTH_CLIENT_SECRET`, `OAUTH_TOKEN_URI`).
2. **Storage Requirements:** External cloud object storage bucket (AWS S3, Azure ADLS Gen2, or GCS) accessible by both Unity Catalog External Location and Snowflake `EXTERNAL VOLUME` via least-privilege IAM roles (with STS external ID / vended credentials where supported).
3. **Catalog Integration SQL:** Complete reference SQL is provided in [unity_catalog_snowflake_iceberg_rest.sql](file:///c:/Users/jason/Coding_Projects/AurumData/aurum-enterprise/platforms/enterprise_reference/interoperability/unity_catalog_snowflake_iceberg_rest.sql).
4. **Databricks-Side Setup:** Enable Unity Catalog external data access on the metastore, create a Service Principal with `USE CATALOG`, `USE SCHEMA`, `SELECT` (and `MODIFY` for bidirectional writes), and enable Iceberg/UniForm on target tables.
5. **Security & Governance:** Enforce single-writer ownership per table (avoid simultaneous uncoordinated multi-engine writes), apply network policies / PrivateLink, and rotate Service Principal secrets via enterprise secret managers.
6. **Cost Considerations:** Avoid cross-region or cross-cloud storage placement (keep Databricks, Snowflake, and object storage in the **same cloud provider and region** to eliminate egress fees).
7. **Recovery Procedures:** Use Iceberg snapshot rollback (`CALL system.rollback_to_snapshot(...)`) or Delta `RESTORE TABLE ... TO VERSION AS OF` if a downstream writer commits corrupt metadata; maintain object-storage versioning for disaster recovery.
8. **Known Limitations in Free Environments:**
   - **Databricks Free Edition** restricts outbound networking, does not allow custom enterprise cloud storage buckets / IAM cross-account roles, and lacks full account-level Service Principal federation.
   - **Snowflake Free Trial** requires external cloud storage (billable AWS/Azure/GCP bucket) for Iceberg `EXTERNAL VOLUME`s.
   - Therefore, **we do not activate paid cloud storage** to force live cross-cloud Iceberg federation in free tiers.

## 4. What Is Executed Locally (Profile A Working Demo)

In Profile A (`src/meridian/interoperability/open_format_exchange.py`), we provide a **working, tested local demonstration** of:
1. **Delta Lake ACID Time Travel & Schema Evolution:** Writing version 0 of `gold_asset_reliability`, appending/evolving schema in version 1, and querying version 0 vs. version 1 deterministically.
2. **Explicit File-Based Parquet Exchange:** Exporting curated Gold datasets + a SHA-256 manifest (`exchange_manifest.json`) to `data/exchange/` so they can be uploaded directly into Databricks Free Edition Unity Catalog Volumes or Snowflake Free Trial Internal Stages (`@MERIDIAN_RAW_STAGE`) with zero cloud storage costs.

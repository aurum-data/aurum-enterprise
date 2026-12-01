-- ==============================================================================
-- Profile B: Databricks Free Edition — Unity Catalog Setup
-- Compatible with Serverless Compute & Unity Catalog Managed Volumes/Tables.
-- Note: In Free Edition, default catalog is often `workspace`. Adjust if needed.
-- ==============================================================================

USE CATALOG workspace;

CREATE SCHEMA IF NOT EXISTS meridian_raw     COMMENT 'Raw landing volumes for uploaded Meridian synthetic Parquet files';
CREATE SCHEMA IF NOT EXISTS meridian_bronze  COMMENT 'Immutable Bronze Delta tables with ingestion metadata';
CREATE SCHEMA IF NOT EXISTS meridian_silver  COMMENT 'Cleansed, deduplicated, CDC-merged Silver Delta tables';
CREATE SCHEMA IF NOT EXISTS meridian_quarantine COMMENT 'Quarantined invalid records with failure reasons';
CREATE SCHEMA IF NOT EXISTS meridian_gold    COMMENT 'Curated dimensional model, KPI marts, and ML feature tables';

-- Unity Catalog Managed Volume for uploading local Parquet files (replaces legacy DBFS)
CREATE VOLUME IF NOT EXISTS workspace.meridian_raw.landing
COMMENT 'Upload data/raw/parquet/*.parquet here via Databricks Catalog Explorer UI';

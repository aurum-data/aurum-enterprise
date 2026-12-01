-- ==============================================================================
-- Profile D (Reference Design Only) — Cross-Platform Interoperability
-- Snowflake <-> Databricks Unity Catalog via Apache Iceberg REST Catalog API
--
-- Prerequisites (Enterprise Paid Accounts Only — NOT Free Tiers):
--   1. Customer-owned S3/ADLS/GCS bucket in the SAME region as both platforms.
--   2. Databricks Enterprise Unity Catalog with External Data Access enabled.
--   3. Databricks OAuth2 Service Principal with USE CATALOG / SELECT / MODIFY.
--   4. Snowflake Enterprise/Business Critical account with ACCOUNTADMIN privileges.
-- ==============================================================================

USE ROLE ACCOUNTADMIN;

-- 1. External Volume pointing to the shared cloud object storage bucket
CREATE OR REPLACE EXTERNAL VOLUME MERIDIAN_ICEBERG_EXT_VOL
  STORAGE_LOCATIONS = (
    (
      NAME = 'meridian-shared-s3-us-east-1'
      STORAGE_PROVIDER = 'S3'
      STORAGE_BASE_URL = 's3://<customer-bucket>/meridian/iceberg/'
      STORAGE_AWS_ROLE_ARN = 'arn:aws:iam::<account-id>:role/snowflake-meridian-iceberg-role'
    )
  )
  ALLOW_WRITES = TRUE; -- Set FALSE for read-only federation (recommended default)

-- 2. Catalog Integration targeting Databricks Unity Catalog Iceberg REST Endpoint
CREATE OR REPLACE CATALOG INTEGRATION MERIDIAN_UNITY_ICEBERG_REST_INT
  CATALOG_SOURCE = ICEBERG_REST
  TABLE_FORMAT = ICEBERG
  CATALOG_NAMESPACE = 'meridian_gold'
  REST_CONFIG = (
    CATALOG_URI = 'https://<databricks-workspace-host>/api/2.1/unity-catalog/iceberg-rest'
    CATALOG_NAME = 'meridian_prod'
    ACCESS_DELEGATION_MODE = VENDED_CREDENTIALS
  )
  REST_AUTHENTICATION = (
    TYPE = OAUTH
    OAUTH_TOKEN_URI = 'https://<databricks-workspace-host>/oidc/v1/token'
    OAUTH_CLIENT_ID = '<databricks-service-principal-client-id>'
    OAUTH_CLIENT_SECRET = '<stored-in-secret-manager>'
    OAUTH_ALLOWED_SCOPES = ('all-apis')
  )
  ENABLED = TRUE;

-- 3. Catalog-Linked Database for zero-copy discovery of Unity Catalog Iceberg/UniForm tables
CREATE OR REPLACE DATABASE MERIDIAN_UC_FEDERATED_DB
  LINKED_CATALOG = (
    CATALOG = 'MERIDIAN_UNITY_ICEBERG_REST_INT'
    ALLOWED_NAMESPACES = ('meridian_gold')
  )
  EXTERNAL_VOLUME = 'MERIDIAN_ICEBERG_EXT_VOL';

-- 4. Validation Procedure (Read Check)
-- SELECT * FROM MERIDIAN_UC_FEDERATED_DB.MERIDIAN_GOLD.MART_EXECUTIVE_KPI_SUMMARY LIMIT 10;

-- 5. Recovery Note:
-- Enforce single-writer ownership per table. If metadata corruption occurs,
-- rollback via Iceberg snapshot history on the owning engine before refreshing readers.

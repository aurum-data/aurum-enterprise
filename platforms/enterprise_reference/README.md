# Profile D — Enterprise Production Reference Architecture

> **Status: Production Reference Design Only (Not Deployed in Free Environments)**
> The Terraform templates and SQL scripts in this folder illustrate production-grade enterprise capabilities that exceed Databricks Free Edition and Snowflake Free Trial limits. They are **not** executed against billable cloud infrastructure in this repository.

## Enterprise Capabilities Covered

- **Multi-Environment Isolation:** Dedicated `dev`, `staging`, and `prod` workspaces/databases with GitOps promotion.
- **Enterprise Identity & Access:** SCIM provisioning from Entra ID / Okta, OAuth 2.0 Service Principals, key-pair authentication for CI/CD (zero long-lived passwords).
- **Private Networking:** AWS PrivateLink / Azure Private Link, customer-managed VPC/VNet injection, strict egress policies.
- **Multi-Account Governance:** Unity Catalog Metastore federation, Snowflake Horizon governance, centralized audit logging to SIEM.
- **Disaster Recovery:** Cross-region replication (Snowflake Failover Groups / Delta Deep Clone + S3/ADLS CRR) with documented RPO/RTO targets.
- **Cross-Platform Interoperability:** Bidirectional Apache Iceberg REST Catalog integration between Databricks Unity Catalog and Snowflake (`interoperability/unity_catalog_snowflake_iceberg_rest.sql`).

# Data Governance, Security & Compliance Framework

## 1. Governance Operating Model

Meridian's data platform embeds governance by design rather than as an afterthought. Every dataset is assigned a domain owner, technical steward, data classification tier, retention policy, and formal data contract.

### Domain Ownership & Stewardship

| Data Domain | Business Data Owner | Technical Data Steward | Core Tables |
|---|---|---|---|
| **Asset Reliability & Maintenance** | VP of Plant Operations | Lead Reliability Data Engineer | `DIM_ASSET`, `FACT_SENSOR_READING`, `FACT_MAINTENANCE`, `FACT_EQUIPMENT_FAILURE` |
| **Supply Chain & Procurement** | Director of Global Supply Chain | Senior Supply Chain Analyst | `DIM_SUPPLIER`, `DIM_PART`, `FACT_INVENTORY_TRANSACTION`, `FACT_PROCUREMENT` |
| **Workforce & Safety** | VP of HR & EHS | HRIS Data Steward | `DIM_PERSONNEL`, `FACT_OPERATIONAL_INCIDENT` |
| **Enterprise Finance & Production** | Corporate Controller | Finance BI Steward | `DIM_FACILITY`, `FACT_FINANCIAL_TRANSACTION`, `FACT_PRODUCTION` |

## 2. Data Classification & Retention Policies

| Classification | Definition | Example Columns | Access Control | Retention Policy |
|---|---|---|---|---|
| **Public / Internal** | Non-sensitive reference & aggregated metrics | `DIM_DATE`, `DIM_ASSET_TYPE`, `MART_EXECUTIVE_KPI_SUMMARY` | All authenticated analysts | 7 years (aggregated) |
| **Confidential** | Commercial, financial, supplier pricing, plant OEE | `FACT_FINANCIAL_TRANSACTION.amount_usd`, `FACT_PROCUREMENT.unit_price` | Role-scoped (`FINANCE_ROLE`, `EXEC_ROLE`) | 7 years (SOX) |
| **Restricted — PII** | Personally identifiable employee data | `DIM_PERSONNEL.full_name`, `DIM_PERSONNEL.email`, `employee_ssn_last4` | Masked by default via Dynamic Data Masking / UC column masks; unmasked only for `HR_PII_ROLE` | Active employment + 3 years, then anonymized |

## 3. Personas & Role-Based Access Control (RBAC)

| Persona | Databricks Unity Catalog Role | Snowflake Role | Bronze / Raw | Silver / Staging | Gold / Marts | PII Unmasked | Admin / FinOps |
|---|---|---|---|---|---|---|---|
| **Platform Administrator** | `meridian_platform_admin` | `MERIDIAN_ADMIN_ROLE` | R/W | R/W | R/W | No (separation of duties) | Full |
| **Data Engineer** | `meridian_data_engineer` | `MERIDIAN_TRANSFORM_ROLE` | R/W | R/W | R/W | No (masked) | Compute only |
| **Data Architect** | `meridian_data_architect` | `MERIDIAN_ARCHITECT_ROLE` | Read | Read | Read + DDL Review | No | Metadata only |
| **Data Steward** | `meridian_data_steward` | `MERIDIAN_STEWARD_ROLE` | Read | Read + Quarantine | Read + Tagging | Conditional (HR Steward) | Quality rules |
| **Data Analyst / BI** | `meridian_data_analyst` | `MERIDIAN_ANALYST_ROLE` | None | None | Read (`MART_*`, `DIM_*`, `FACT_*`) | No (masked) | None |
| **ML Engineer** | `meridian_ml_engineer` | `MERIDIAN_ML_ROLE` | None | Read (anonymized) | Read (`MART_ML_*`) | No | Feature store |

## 4. Data Contracts & Quality Enforcement

Data contracts are enforced programmatically at two boundaries:
1. **Bronze -> Silver Boundary (Quarantine Pattern):**
   - Schema validation, non-null primary keys, valid timestamps (no future dates beyond tolerance, no unparseable strings), valid categorical enums, and referential integrity checks.
   - Invalid records are **never silently dropped**; they are routed to `quarantine.*` tables with `_quarantine_reason`, `_batch_id`, and `_ingested_at` for steward triage and replay.
2. **Silver -> Gold Boundary (dbt Model Contracts & Tests):**
   - dbt generic tests (`unique`, `not_null`, `relationships`, `accepted_values`), custom singular tests (`assert_non_negative_downtime`, `assert_parity_kpi_bounds`), and source freshness checks.

## 5. Auditability, Lineage & Change Management

- **Immutable Bronze:** Every ingested record carries `_ingested_at`, `_batch_id`, `_source_system`, and `_source_file` for end-to-end audit traceability.
- **Lineage:** Automatically generated via dbt DAG (`dbt docs generate`), Unity Catalog table/column lineage (Databricks), and Snowflake `ACCESS_HISTORY` / object dependencies.
- **Change Management:** All SQL, Python, dbt, and Terraform changes flow through Git pull requests with automated CI (`pytest` + `dbt build` + `ruff`), preventing ad-hoc manual DDL drift in production.
- **Secret Management:** Zero hardcoded credentials. Local runs use `.env` (gitignored); production Profile D uses AWS Secrets Manager / Azure Key Vault / Databricks Secrets / Snowflake Key-Pair Auth.

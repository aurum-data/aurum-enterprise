# Aurum Enterprise Data Platform Accelerator (`enterprise-data-platform-accelerator`)

An open-source, genuinely functional **Enterprise Data Platform Reference Architecture** built for CTOs, Chief Data Architects, Senior Data Engineers, and Consulting Practice Leaders.

Anchored on a realistic multinational industrial scenario (**Meridian Industrial Systems**, 100% synthetic data), this repository implements **two independent, functionally comparable cloud architectures** (**Databricks Lakehouse** and **Snowflake Cloud Data Warehouse**) alongside a **zero-cost Local Open-Source Development Profile**—all verified by an automated **Cross-Platform KPI Parity Engine**.

---

## Architecture & Deployment Profiles

| Profile | Environment | Key Technologies | Cost | Status |
|---|---|---|---|---|
| **Profile A** | Local Development | Python, Delta Lake (`deltalake`), DuckDB, dbt Core (`dbt-duckdb`), PostgreSQL (Docker), FastAPI, Streamlit | **\$0** | **Implemented & Validated Locally** |
| **Profile B** | Databricks Free Edition | Serverless Spark Connect Notebooks, Unity Catalog Volumes & Delta Tables, Lakeflow SDP, DAB (`databricks.yml`), 2XS SQL Warehouse | **\$0** (Free Edition) | **Cloud-Ready** ([Guide](docs/demo/databricks_free_edition_guide.md)) |
| **Profile C** | Snowflake Free Trial | XS Warehouses (60s auto-suspend), Resource Monitor, Internal Stages, `COPY INTO`, Streams/Tasks, Dynamic Tables, Dynamic Masking, dbt-snowflake, Snowpark | **\$0** (Trial Credits) | **Cloud-Ready** ([Guide](docs/demo/snowflake_free_trial_guide.md)) |
| **Profile D** | Enterprise Production Reference | Terraform IaC, PrivateLink, SCIM/Service Principals, Multi-Env CI/CD, Unity Catalog <-> Snowflake Iceberg REST Federation | Reference Only | **Reference Design** ([Docs](platforms/enterprise_reference/README.md)) |

See [docs/validation_status.md](docs/validation_status.md) for an honest, component-by-component validation matrix.

---

## 60-Second Local Quickstart (Profile A — Zero Cloud Accounts Required)

```powershell
# 1. Create Python 3.12 virtual environment and install dependencies
uv venv --python 3.12 .venv
uv pip install --python .venv\Scripts\python.exe -e ".[dbt,dev]"
.\.venv\Scripts\Activate.ps1

# 2. Run the full end-to-end local platform (Synthetic Gen -> Bronze -> Silver/CDC/Quarantine -> DuckDB -> dbt -> Gold Delta)
meridian run --scale small --seed 42

# 3. Run Delta Lake Time Travel, Schema Evolution & Parquet Exchange Manifest demo
meridian interop

# 4. Run automated test suite
pytest -v

# 5. Launch the Streamlit Executive & Asset Reliability Dashboard
streamlit run src/meridian/dashboard/app.py
```

Or run the one-command Windows script: `.\scripts\run_local.ps1`

---

## Key Documentation & Consulting Deliverables

### Executive & Consulting Proposals (Ready for Client Demonstrations)
- [Proposal 01: Executive Modernization & ROI Business Case](docs/proposals/01_executive_modernization_proposal.md)
- [Proposal 02: Databricks Lakehouse & Predictive Reliability Proposal](docs/proposals/02_databricks_lakehouse_proposal.md)
- [Proposal 03: Snowflake Cloud Data Warehouse, dbt & FinOps Proposal](docs/proposals/03_snowflake_warehouse_proposal.md)
- [Proposal 04: Hybrid Open-Table Interoperability (Iceberg / Delta) Proposal](docs/proposals/04_hybrid_open_table_interoperability_proposal.md)

### Master Demo Walkthrough & Platform Guides
- [Master 45-Minute Demo Walkthrough](docs/demo/DEMO_WALKTHROUGH.md)
- [Databricks Free Edition Runbook](docs/demo/databricks_free_edition_guide.md)
- [Snowflake Free Trial Cost-Guarded Runbook](docs/demo/snowflake_free_trial_guide.md)

### Architecture, Data Modeling & Governance
- [Meridian Client Background & Business Outcomes](docs/business/meridian_client_background.md)
- [System Architecture & Processing Semantics](docs/architecture/system_architecture.md)
- [ADR-001: Dual-Platform Strategy (Databricks vs. Snowflake vs. Hybrid)](docs/architecture/adr_001_dual_platform_strategy.md)
- [Enterprise Dimensional Data Model & ERDs](docs/architecture/data_model.md)
- [Open Data Formats & Cross-Platform Interoperability](docs/architecture/interoperability.md)
- [Data Governance, Security, RBAC & PII Framework](docs/architecture/governance_and_security.md)

---

## Repository Structure

```text
├── docs/                  # Business background, architecture, ADRs, governance, 4 proposals, demo guides
├── src/meridian/          # Synthetic data generator (20 entities + CDC), ingestion, medallion, interop, parity, API, dashboard
├── dbt_project/           # Multi-target dbt Core project (staging, intermediate, core dims/facts, SCD2 snapshot, marts, tests)
├── platforms/
│   ├── databricks/        # Profile B: Serverless notebooks, UC SQL, Lakeflow SDP, DAB (databricks.yml)
│   ├── snowflake/         # Profile C: FinOps XS warehouses, stages, streams/tasks, dynamic tables, masking, Snowpark
│   └── enterprise_reference/ # Profile D: Terraform IaC & Unity Catalog <-> Snowflake Iceberg REST SQL
├── tests/                 # Automated pytest suite (generator, ingestion, medallion, CDC, parity, API)
└── docker-compose.yml     # Simulated local PostgreSQL ERP source
```

## License

Licensed under the [Apache License 2.0](LICENSE). All data is 100% synthetic.

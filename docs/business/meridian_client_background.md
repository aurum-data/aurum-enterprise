# Client Background: Meridian Industrial Systems

> **Note:** Meridian Industrial Systems is a fictional multinational industrial enterprise created exclusively to anchor this reference architecture. All datasets are 100% synthetic.

## 1. Enterprise Overview

**Meridian Industrial Systems** is a \$3.4B multinational industrial manufacturing and heavy-equipment operations group headquartered in Chicago, Illinois, operating geographically distributed production facilities across North America, Western Europe, and Asia-Pacific.

Meridian's plants operate high-value capital assets—CNC machining centers, hydraulic presses, industrial turbines, automated packaging lines, and high-pressure compressors—whose unplanned downtime costs between **\$4,500 and \$18,000 per hour** depending on facility and product line.

## 2. Existing Technical Landscape (Current State)

Decades of regional acquisitions have left Meridian with a fragmented, siloed data estate:

| Source System | Domain | Current Interface | Pain Points |
|---|---|---|---|
| **Legacy ERP (SAP ECC / Regional PostgreSQL)** | Financials, Purchase Orders, Facilities | Nightly CSV dumps & direct SQL extracts | Schema drift across regions; manual Excel reconciliation |
| **CMMS (Maintenance Management)** | Work Orders, Equipment Failures, Failure Modes | REST API & relational tables | Inconsistent failure codes; late-arriving technician logs |
| **WMS / Inventory Databases** | Spare Parts, Stock Movements | Periodic CSV & JSONL drops | Stockouts discovered only after equipment fails |
| **SCADA / Equipment Telemetry** | Sensor Readings (temp, vibration, pressure, RPM) | High-volume JSONL / Parquet batches | Out-of-order timestamps; duplicate sensor bursts; zero link to CMMS |
| **SRM / Procurement Portal** | Suppliers, Deliveries, Lead Times | Flat files & REST API | Supplier SLA breaches hidden across regional spreadsheets |
| **HRIS / LMS** | Personnel, Training, Qualifications | Weekly CSV exports (contains PII) | Uncontrolled PII copies; unable to correlate technician certification with incident rates |

## 3. Organizational Challenges & Data Maturity

- **Current Data Maturity:** Level 2 (Opportunistic / Siloed) on the CMMI Data Management Maturity scale.
- **No Single Source of Truth:** Finance, Operations, and Supply Chain report conflicting figures for downtime cost, Mean Time Between Failures (MTBF), and On-Time In-Full (OTIF) supplier delivery.
- **Reactive Maintenance:** 62% of maintenance spend is reactive/emergency rather than planned or condition-based, driven by inability to join telemetry degradation with maintenance history.
- **Governance & Audit Risk:** Technician PII (names, emails, employee IDs) circulates in ungoverned CSV files; financial audit trails lack reproducible lineage.
- **High Latency to Insight:** Executive monthly operating reviews require 11 business days of manual spreadsheet assembly.

## 4. Regulatory & Compliance Considerations

- **ISO 55000 (Asset Management):** Requires auditable lifecycle history and risk-based maintenance decisions.
- **OSHA / EU Machinery Safety Directives:** Requires verifiable linkage between personnel qualifications and high-risk equipment operations/incidents.
- **SOX / Financial Controls:** Requires immutable ingestion history, auditable transformations, and point-in-time historical reporting (SCD Type 2).
- **GDPR / CCPA:** Requires classification, masking, and retention policies for employee PII in HR/training datasets.

## 5. Modernization Objectives & Measurable Business Outcomes

| Objective | Target KPI | Baseline (Current) | 12-Month Target | Architectural Enabler |
|---|---|---|---|---|
| **Asset Reliability** | Unplanned Downtime Reduction | 8.4% of scheduled hours | <= 6.2% (-25%+) | Unified Telemetry + CMMS Silver/Gold + ML Failure Risk Features |
| **Maintenance Efficiency** | Planned vs. Reactive Ratio | 38% planned / 62% reactive | 65% planned / 35% reactive | Gold `FACT_MAINTENANCE` + `FACT_EQUIPMENT_FAILURE` |
| **Supply Chain Resilience** | Spare-Part Stockout Repair Delays | 19% of critical work orders | < 8% of critical work orders | Conformed `DIM_PART`, `DIM_SUPPLIER`, `FACT_INVENTORY_TRANSACTION` |
| **Workforce Safety** | Qualification-Linked Incident Rate | Untracked across plants | 100% visibility; -30% incidents | Governed `DIM_PERSONNEL` + `FACT_OPERATIONAL_INCIDENT` |
| **Executive Agility** | Monthly Close & Ops Reporting Cycle | 11 business days | < 24 hours (automated daily) | Automated dbt + Medallion Gold Executive Marts |
| **Governance & Compliance** | PII Exposure & Lineage Coverage | Ad-hoc / manual | 100% tagged, masked, lineage-tracked | Unity Catalog / Snowflake RBAC + Dynamic Masking + Data Contracts |

## 6. Role of AI & Machine Learning

Meridian explicitly treats AI and ML as **downstream consumers** of a governed, high-integrity data platform rather than isolated science experiments. Once Bronze, Silver, and Gold layers enforce schema contracts, referential integrity, and point-in-time correctness, downstream predictive maintenance models consume curated feature tables (`MART_ML_FAILURE_FEATURES`) with reproducible lineage.

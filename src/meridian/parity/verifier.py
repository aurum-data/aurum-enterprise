"""Verifies that Local DuckDB, Databricks Free, and Snowflake Trial produce identical business KPIs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import duckdb

from meridian.config import MeridianSettings, get_settings

CANONICAL_KPIS = [
    "total_facilities",
    "total_active_assets",
    "total_failures",
    "total_downtime_hours",
    "total_maintenance_cost_usd",
    "planned_maintenance_pct",
    "supplier_otif_pct",
    "total_incidents",
    "total_units_produced",
    "avg_oee_pct",
]


def extract_local_kpis(duckdb_path: Path) -> dict[str, float]:
    """Extract canonical enterprise KPIs from local DuckDB mart_executive_kpi_summary."""
    conn = duckdb.connect(str(duckdb_path), read_only=True)
    # Locate mart_executive_kpi_summary across possible dbt schema prefixes
    row = conn.execute(
        """
        SELECT table_schema
        FROM information_schema.tables
        WHERE table_name = 'mart_executive_kpi_summary'
        LIMIT 1
        """
    ).fetchone()
    if not row:
        conn.close()
        raise RuntimeError("mart_executive_kpi_summary not found in DuckDB. Run dbt build first.")
    schema = row[0]

    res = conn.execute(
        f"""
        SELECT
            COUNT(DISTINCT facility_id) AS total_facilities,
            SUM(active_asset_count) AS total_active_assets,
            SUM(failure_count) AS total_failures,
            ROUND(SUM(total_downtime_hours), 2) AS total_downtime_hours,
            ROUND(SUM(total_maintenance_cost_usd), 2) AS total_maintenance_cost_usd,
            ROUND(AVG(planned_maintenance_pct), 2) AS planned_maintenance_pct,
            ROUND(AVG(supplier_otif_pct), 2) AS supplier_otif_pct,
            SUM(incident_count) AS total_incidents,
            SUM(total_units_produced) AS total_units_produced,
            ROUND(AVG(avg_oee_pct), 2) AS avg_oee_pct
        FROM "{schema}".mart_executive_kpi_summary
        """
    ).fetchone()
    conn.close()
    assert res is not None
    return {k: float(v) if v is not None else 0.0 for k, v in zip(CANONICAL_KPIS, res)}


def compare_kpi_snapshots(
    baseline: dict[str, float],
    candidate: dict[str, float],
    *,
    tolerance_pct: float = 0.01,
) -> dict[str, Any]:
    """Compare two platform KPI snapshots within a relative tolerance percentage."""
    checks: dict[str, Any] = {}
    all_passed = True

    for metric in CANONICAL_KPIS:
        b_val = float(baseline.get(metric, 0.0))
        c_val = float(candidate.get(metric, 0.0))
        diff = abs(b_val - c_val)
        rel_pct = (diff / abs(b_val) * 100.0) if b_val != 0 else (0.0 if c_val == 0 else 100.0)
        passed = rel_pct <= tolerance_pct
        if not passed:
            all_passed = False
        checks[metric] = {
            "baseline": b_val,
            "candidate": c_val,
            "abs_diff": round(diff, 4),
            "rel_diff_pct": round(rel_pct, 4),
            "passed": passed,
        }

    return {"passed": all_passed, "tolerance_pct": tolerance_pct, "metrics": checks}


def export_local_kpi_baseline(settings: MeridianSettings | None = None) -> Path:
    """Write local KPI baseline JSON for comparison against Databricks & Snowflake exports."""
    cfg = settings or get_settings()
    cfg.ensure_dirs()
    kpis = extract_local_kpis(cfg.duckdb_path)
    out = cfg.exchange_dir / "local_kpi_baseline.json"
    out.write_text(json.dumps({"platform": "profile_a_local_duckdb", "kpis": kpis}, indent=2), encoding="utf-8")
    return out

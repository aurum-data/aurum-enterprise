"""Tests for Delta Lake time travel, schema evolution, Parquet exchange, and KPI parity verification."""

from __future__ import annotations

from pathlib import Path

from meridian.config import MeridianSettings
from meridian.interoperability.open_format_exchange import (
    export_parquet_exchange_bundle,
    run_delta_time_travel_and_evolution_demo,
)
from meridian.medallion.orchestrator import LocalOrchestrator
from meridian.parity.verifier import compare_kpi_snapshots, extract_local_kpis


def test_delta_time_travel_and_schema_evolution(tmp_path: Path) -> None:
    settings = MeridianSettings(meridian_data_dir=tmp_path / "data")
    res = run_delta_time_travel_and_evolution_demo(settings=settings)
    assert res["time_travel_verified"] is True
    assert res["version_0_rows"] == 2
    assert res["version_1_rows"] == 3
    assert "risk_tier" not in res["version_0_columns"]
    assert "risk_tier" in res["version_1_columns"]


def test_parity_engine_and_parquet_exchange(tmp_path: Path) -> None:
    settings = MeridianSettings(meridian_data_dir=tmp_path / "data")
    orch = LocalOrchestrator(settings=settings, repo_root=Path.cwd())
    res = orch.run_end_to_end(scale="smoke", seed=42, backfill=True, run_dbt=True)
    assert res["dbt"]["returncode"] == 0

    manifest = export_parquet_exchange_bundle(settings=settings)
    assert len(manifest["files"]) >= 4

    local_kpis = extract_local_kpis(settings.duckdb_path)
    # Identical candidate passes
    ok = compare_kpi_snapshots(local_kpis, dict(local_kpis), tolerance_pct=0.01)
    assert ok["passed"] is True

    # Drifted candidate fails
    drifted = dict(local_kpis)
    drifted["total_downtime_hours"] = drifted["total_downtime_hours"] + 500.0
    bad = compare_kpi_snapshots(local_kpis, drifted, tolerance_pct=0.01)
    assert bad["passed"] is False
    assert bad["metrics"]["total_downtime_hours"]["passed"] is False

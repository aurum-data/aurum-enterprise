"""End-to-end tests for ingestion idempotency, CDC merge, quarantine routing, and dbt build."""

from __future__ import annotations

from pathlib import Path

from deltalake import DeltaTable

from meridian.config import MeridianSettings
from meridian.ingestion.pipeline import IngestionPipeline
from meridian.medallion.orchestrator import LocalOrchestrator


def test_end_to_end_medallion_cdc_quarantine_and_dbt(tmp_path: Path) -> None:
    settings = MeridianSettings(meridian_data_dir=tmp_path / "data", meridian_scale="smoke", meridian_seed=42)
    orch = LocalOrchestrator(settings=settings, repo_root=Path.cwd())

    result = orch.run_end_to_end(scale="smoke", seed=42, backfill=True, run_dbt=True)

    # Verify dbt succeeded completely (models, snapshots, tests)
    assert result["dbt"]["returncode"] == 0, result["dbt"]["stdout_tail"] + "\n" + result["dbt"]["stderr_tail"]

    # Verify CDC MERGE semantics: insert AST-99901, soft-delete 1 asset, reject stale out-of-order update
    cdc_stats = result["silver"]["cdc_applied"]
    assert cdc_stats["inserts"] == 1
    assert cdc_stats["soft_deletes"] == 1
    assert cdc_stats["stale_rejected"] == 1

    # Verify quarantine captured injected faults instead of silently dropping them
    assert result["silver"]["quarantine_tables"]["maintenance_work_orders"] >= 2
    assert result["silver"]["quarantine_tables"]["sensor_readings"] >= 2

    # Verify Silver assets table contains the CDC-inserted asset
    silver_assets = DeltaTable(str(settings.silver_dir / "assets")).to_pandas()
    assert "AST-99901" in set(silver_assets["asset_id"])

    # Verify idempotent re-ingestion skips already-watermarked files
    ingestion = IngestionPipeline(settings=settings)
    second_run = ingestion.ingest_batch_files(backfill=False)
    assert all(v["skipped_idempotent"] for v in second_run["tables"].values())

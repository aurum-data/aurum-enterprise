"""Local DAG Orchestrator for Profile A (Generate -> Ingest -> Silver/Quarantine -> DuckDB -> dbt -> Gold Delta)."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path
from typing import Any

from meridian.config import MeridianSettings, get_settings
from meridian.generator.synthetic_data import MeridianDataGenerator
from meridian.ingestion.pipeline import IngestionPipeline
from meridian.medallion.gold import GoldWarehouseLoader
from meridian.medallion.silver import SilverProcessor
from meridian.sources.postgres_loader import load_erp_to_postgres


class LocalOrchestrator:
    """Deterministic local pipeline orchestrator supporting full runs and replay/recovery."""

    def __init__(self, settings: MeridianSettings | None = None, repo_root: Path | None = None) -> None:
        self.settings = settings or get_settings()
        self.repo_root = repo_root or Path.cwd()

    def run_end_to_end(
        self,
        *,
        scale: str | None = None,
        seed: int | None = None,
        backfill: bool = True,
        run_dbt: bool = True,
    ) -> dict[str, Any]:
        """Execute the full Profile A pipeline DAG."""
        self.settings.ensure_dirs()
        target_scale = scale or self.settings.meridian_scale
        target_seed = seed if seed is not None else self.settings.meridian_seed

        # 1. Synthetic data generation
        gen = MeridianDataGenerator(scale=target_scale, seed=target_seed, inject_faults=True)
        gen_summary = gen.export(self.settings.raw_dir, formats=("parquet", "csv", "jsonl"))

        # 2. Load ERP subset into PostgreSQL (or SQLite fallback)
        erp_summary = load_erp_to_postgres(self.settings)

        # 3. Bronze ingestion (batch + incremental + RDBMS extract)
        ingestion = IngestionPipeline(self.settings)
        bronze_summary = ingestion.ingest_batch_files(backfill=backfill)
        rdbms_summary = ingestion.extract_relational_erp()

        # 4. Silver cleansing, CDC MERGE, and Quarantine routing
        silver = SilverProcessor(self.settings)
        silver_summary = silver.run_all()

        # 5. Hydrate DuckDB warehouse
        loader = GoldWarehouseLoader(self.settings)
        duckdb_counts = loader.load_silver_into_duckdb()

        # 6. Run dbt Core build (models, snapshots, tests)
        dbt_result: dict[str, Any] = {"skipped": not run_dbt}
        gold_delta: dict[str, Any] = {}
        if run_dbt:
            dbt_result = self.run_dbt_build()
            if dbt_result["returncode"] == 0:
                gold_delta = loader.export_gold_marts_to_delta()

        return {
            "generation": {"scale": gen_summary["scale"], "seed": gen_summary["seed"], "tables": len(gen_summary["tables"])},
            "erp_source": erp_summary,
            "bronze": bronze_summary,
            "rdbms_extract": rdbms_summary,
            "silver": silver_summary,
            "duckdb_loaded": duckdb_counts,
            "dbt": dbt_result,
            "gold_delta": gold_delta,
        }

    def run_dbt_build(self) -> dict[str, Any]:
        """Run `dbt build` against the local DuckDB target using the repo's dbt_project."""
        dbt_dir = self.repo_root / "dbt_project"
        dbt_exe = Path(sys.executable).parent / ("dbt.exe" if sys.platform == "win32" else "dbt")
        cmd = [
            str(dbt_exe),
            "build",
            "--project-dir",
            str(dbt_dir),
            "--profiles-dir",
            str(dbt_dir),
            "--target",
            "local_duckdb",
        ]
        env_overrides = {"MERIDIAN_DUCKDB_PATH": str(self.settings.duckdb_path.resolve())}
        import os

        env = os.environ.copy()
        env.update(env_overrides)
        proc = subprocess.run(cmd, capture_output=True, text=True, env=env)
        return {
            "command": " ".join(cmd),
            "returncode": proc.returncode,
            "stdout_tail": proc.stdout[-2000:],
            "stderr_tail": proc.stderr[-1000:],
        }

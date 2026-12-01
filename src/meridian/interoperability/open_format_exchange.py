"""Local open-format interoperability demo: Delta Lake Time Travel, Schema Evolution, and Parquet Exchange.

Note: Exchanging raw Parquet files is NOT equivalent to sharing a transactionally managed
Apache Iceberg or Delta Lake table across engines. This module demonstrates:
1. True transactional Delta Lake snapshots, schema evolution, and time travel locally.
2. Explicit file-based Parquet exchange with SHA-256 checksums for zero-cost upload
   into Databricks Free Edition UC Volumes or Snowflake Free Trial Internal Stages.
"""

from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import duckdb
import pandas as pd
import pyarrow as pa
from deltalake import DeltaTable, write_deltalake

from meridian.config import MeridianSettings, get_settings


def run_delta_time_travel_and_evolution_demo(settings: MeridianSettings | None = None) -> dict[str, Any]:
    """Demonstrate Delta Lake ACID versioning, schema evolution, and time travel on a Gold table."""
    cfg = settings or get_settings()
    cfg.ensure_dirs()
    demo_path = cfg.exchange_dir / "delta_time_travel_demo"
    if demo_path.exists():
        import shutil

        shutil.rmtree(demo_path)

    # Version 0: initial asset reliability snapshot
    v0_df = pd.DataFrame(
        [
            {"asset_id": "AST-00001", "failure_count": 2, "downtime_hours": 18.5},
            {"asset_id": "AST-00002", "failure_count": 0, "downtime_hours": 0.0},
        ]
    )
    write_deltalake(str(demo_path), pa.Table.from_pandas(v0_df, preserve_index=False), mode="overwrite")

    # Version 1: schema evolution adding `risk_tier` column via append + mergeSchema
    v1_df = pd.DataFrame(
        [
            {"asset_id": "AST-00003", "failure_count": 4, "downtime_hours": 42.0, "risk_tier": "CRITICAL"},
        ]
    )
    write_deltalake(
        str(demo_path),
        pa.Table.from_pandas(v1_df, preserve_index=False),
        mode="append",
        schema_mode="merge",
    )

    dt_v0 = DeltaTable(str(demo_path), version=0).to_pandas()
    dt_v1 = DeltaTable(str(demo_path), version=1).to_pandas()

    return {
        "table_path": str(demo_path),
        "version_0_rows": len(dt_v0),
        "version_0_columns": list(dt_v0.columns),
        "version_1_rows": len(dt_v1),
        "version_1_columns": list(dt_v1.columns),
        "time_travel_verified": len(dt_v0) == 2 and len(dt_v1) == 3 and "risk_tier" in dt_v1.columns,
    }


def export_parquet_exchange_bundle(settings: MeridianSettings | None = None) -> dict[str, Any]:
    """Export curated Gold tables + SHA-256 manifest for zero-cost cloud upload."""
    cfg = settings or get_settings()
    cfg.ensure_dirs()
    out_dir = cfg.exchange_dir / "parquet_bundle"
    out_dir.mkdir(parents=True, exist_ok=True)

    conn = duckdb.connect(str(cfg.duckdb_path), read_only=True)
    tables = conn.execute(
        """
        SELECT table_schema, table_name
        FROM information_schema.tables
        WHERE table_schema IN ('marts', 'main_marts')
        ORDER BY table_name
        """
    ).fetchall()

    manifest: dict[str, Any] = {
        "bundle_type": "file_based_parquet_exchange",
        "disclaimer": (
            "File-based Parquet exchange is NOT equivalent to a transactionally managed "
            "Iceberg/Delta table. Use Unity Catalog + Snowflake Iceberg REST in Profile D."
        ),
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "files": [],
    }

    for schema_name, table_name in tables:
        df = conn.execute(f'SELECT * FROM "{schema_name}"."{table_name}"').df()
        file_path = out_dir / f"{table_name}.parquet"
        df.to_parquet(file_path, index=False)
        sha256 = hashlib.sha256(file_path.read_bytes()).hexdigest()
        manifest["files"].append(
            {
                "table": table_name,
                "file": file_path.name,
                "rows": len(df),
                "bytes": file_path.stat().st_size,
                "sha256": sha256,
            }
        )

    conn.close()
    manifest_path = out_dir / "exchange_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return manifest

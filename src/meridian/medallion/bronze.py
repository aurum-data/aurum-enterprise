"""Bronze Layer: Immutable raw ingestion into Delta Lake with ingestion metadata."""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa
from deltalake import DeltaTable, write_deltalake


def write_bronze_table(
    *,
    df: pd.DataFrame,
    table_name: str,
    bronze_dir: Path,
    batch_id: str,
    source_system: str,
    source_file: str,
    mode: str = "append",
) -> dict[str, Any]:
    """Write raw dataframe with immutable ingestion metadata to a Delta Lake table."""
    enriched = df.copy()
    enriched["_ingested_at"] = datetime.now(timezone.utc).isoformat()
    enriched["_batch_id"] = batch_id
    enriched["_source_system"] = source_system
    enriched["_source_file"] = source_file

    target_path = bronze_dir / table_name
    target_path.mkdir(parents=True, exist_ok=True)

    arrow_table = pa.Table.from_pandas(enriched, preserve_index=False)
    write_deltalake(
        str(target_path),
        arrow_table,
        mode=mode,
        schema_mode="merge",
    )
    dt = DeltaTable(str(target_path))
    return {
        "table": table_name,
        "path": str(target_path),
        "rows_written": len(enriched),
        "delta_version": dt.version(),
    }


def read_bronze_table(table_name: str, bronze_dir: Path, version: int | None = None) -> pd.DataFrame:
    """Read a Bronze Delta table (optionally at a specific historical version for replay)."""
    target_path = bronze_dir / table_name
    dt = DeltaTable(str(target_path), version=version)
    return dt.to_pandas()

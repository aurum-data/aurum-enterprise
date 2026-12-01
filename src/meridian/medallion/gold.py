"""Gold Layer: Loads Silver Delta tables into DuckDB for dbt Core modeling & Gold Delta export."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import duckdb
import pyarrow as pa
from deltalake import DeltaTable, write_deltalake

from meridian.config import MeridianSettings, get_settings


class GoldWarehouseLoader:
    """Hydrates local DuckDB raw/silver schemas from Silver Delta Lake tables and exports Gold Delta marts."""

    def __init__(self, settings: MeridianSettings | None = None) -> None:
        self.settings = settings or get_settings()
        self.settings.ensure_dirs()

    def load_silver_into_duckdb(self) -> dict[str, int]:
        """Materialize all Silver & Quarantine Delta tables into DuckDB schemas."""
        conn = duckdb.connect(str(self.settings.duckdb_path))
        conn.execute("CREATE SCHEMA IF NOT EXISTS silver;")
        conn.execute("CREATE SCHEMA IF NOT EXISTS quarantine;")
        conn.execute("CREATE SCHEMA IF NOT EXISTS core;")
        conn.execute("CREATE SCHEMA IF NOT EXISTS marts;")

        counts: dict[str, int] = {}
        for delta_dir in sorted(self.settings.silver_dir.iterdir()):
            if not delta_dir.is_dir() or not (delta_dir / "_delta_log").exists():
                continue
            table_name = delta_dir.name
            df = DeltaTable(str(delta_dir)).to_pandas()
            conn.register("_tmp_df", df)
            conn.execute(f"CREATE OR REPLACE TABLE silver.{table_name} AS SELECT * FROM _tmp_df;")
            conn.unregister("_tmp_df")
            counts[f"silver.{table_name}"] = len(df)

        for delta_dir in sorted(self.settings.quarantine_dir.iterdir()):
            if not delta_dir.is_dir() or not (delta_dir / "_delta_log").exists():
                continue
            table_name = delta_dir.name
            df = DeltaTable(str(delta_dir)).to_pandas()
            conn.register("_tmp_df", df)
            conn.execute(f"CREATE OR REPLACE TABLE quarantine.{table_name} AS SELECT * FROM _tmp_df;")
            conn.unregister("_tmp_df")
            counts[f"quarantine.{table_name}"] = len(df)

        conn.close()
        return counts

    def export_gold_marts_to_delta(self) -> dict[str, Any]:
        """Export dbt-built Gold marts from DuckDB back into Delta Lake tables under data/gold/."""
        conn = duckdb.connect(str(self.settings.duckdb_path), read_only=True)
        marts = conn.execute(
            """
            SELECT table_schema, table_name
            FROM information_schema.tables
            WHERE table_schema IN ('marts', 'main_marts', 'core', 'main_core')
              AND table_name LIKE 'mart_%'
            ORDER BY table_name
            """
        ).fetchall()

        exported: dict[str, Any] = {}
        for schema_name, table_name in marts:
            df = conn.execute(f'SELECT * FROM "{schema_name}"."{table_name}"').df()
            target = self.settings.gold_dir / table_name
            target.mkdir(parents=True, exist_ok=True)
            write_deltalake(
                str(target),
                pa.Table.from_pandas(df, preserve_index=False),
                mode="overwrite",
                schema_mode="overwrite",
            )
            exported[table_name] = {"rows": len(df), "path": str(target)}

        conn.close()
        return exported

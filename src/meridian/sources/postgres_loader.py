"""Loads Meridian ERP tables into PostgreSQL (Docker) or a local SQLite fallback."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd
import psycopg2
from psycopg2.extras import execute_values

from meridian.config import MeridianSettings, get_settings

ERP_TABLES = [
    "facilities",
    "equipment_types",
    "failure_modes",
    "assets",
    "financial_transactions",
    "operating_expenses",
]


def load_erp_to_postgres(settings: MeridianSettings | None = None) -> dict[str, Any]:
    """Load core ERP datasets into PostgreSQL if reachable; otherwise fall back to local SQLite."""
    cfg = settings or get_settings()
    parquet_dir = cfg.raw_dir / "parquet"
    if not parquet_dir.exists():
        raise FileNotFoundError(f"Raw parquet directory not found: {parquet_dir}")

    try:
        conn = psycopg2.connect(
            host=cfg.meridian_postgres_host,
            port=cfg.meridian_postgres_port,
            dbname=cfg.meridian_postgres_db,
            user=cfg.meridian_postgres_user,
            password=cfg.meridian_postgres_password,
            connect_timeout=3,
        )
        conn.autocommit = True
        loaded: dict[str, int] = {}
        with conn.cursor() as cur:
            cur.execute("CREATE SCHEMA IF NOT EXISTS erp;")
            for table in ERP_TABLES:
                df = pd.read_parquet(parquet_dir / f"{table}.parquet")
                cols = [f'"{c}" TEXT' for c in df.columns]
                cur.execute(f'DROP TABLE IF EXISTS erp."{table}";')
                cur.execute(f'CREATE TABLE erp."{table}" ({", ".join(cols)});')
                rows = [tuple(None if pd.isna(v) else str(v) for v in row) for row in df.itertuples(index=False, name=None)]
                if rows:
                    execute_values(cur, f'INSERT INTO erp."{table}" VALUES %s', rows)
                loaded[table] = len(rows)
        conn.close()
        return {"backend": "postgresql", "tables": loaded}
    except Exception:
        # Seamless zero-dependency fallback when Docker PostgreSQL is not running
        sqlite_path = cfg.state_dir / "meridian_erp_fallback.sqlite"
        sqlite_path.parent.mkdir(parents=True, exist_ok=True)
        conn_sq = sqlite3.connect(sqlite_path)
        loaded = {}
        for table in ERP_TABLES:
            df = pd.read_parquet(parquet_dir / f"{table}.parquet")
            df.to_sql(table, conn_sq, if_exists="replace", index=False)
            loaded[table] = len(df)
        conn_sq.close()
        return {"backend": "sqlite_fallback", "path": str(sqlite_path), "tables": loaded}

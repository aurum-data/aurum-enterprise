"""Simulated FastAPI enterprise REST API serving CMMS, SRM, Telemetry, and CDC endpoints."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd
from fastapi import FastAPI, HTTPException, Query

from meridian.config import get_settings


def create_app(data_dir: Path | None = None) -> FastAPI:
    settings = get_settings()
    raw_parquet_dir = (data_dir or settings.raw_dir) / "parquet"

    app = FastAPI(
        title="Meridian Simulated Enterprise Source API",
        version="0.1.0",
        description="Simulates Meridian CMMS, SRM, and CDC REST endpoints for Profile A ingestion.",
    )

    def _load_table(name: str) -> pd.DataFrame:
        path = raw_parquet_dir / f"{name}.parquet"
        if not path.exists():
            raise HTTPException(
                status_code=404,
                detail=f"Source dataset '{name}' not found at {path}. Run `meridian generate` first.",
            )
        return pd.read_parquet(path)

    @app.get("/health")
    def health() -> dict[str, Any]:
        available = sorted(p.stem for p in raw_parquet_dir.glob("*.parquet")) if raw_parquet_dir.exists() else []
        return {"status": "ok", "tables_available": len(available), "tables": available}

    @app.get("/api/v1/work-orders")
    def get_work_orders(
        limit: int = Query(100, ge=1, le=5000),
        offset: int = Query(0, ge=0),
        since: str | None = Query(None, description="ISO timestamp watermark filter"),
    ) -> dict[str, Any]:
        df = _load_table("maintenance_work_orders")
        if since:
            df = df[df["opened_timestamp"].astype(str) >= since]
        total = len(df)
        page = df.iloc[offset : offset + limit]
        records = json.loads(page.to_json(orient="records", date_format="iso"))
        return {"total": total, "limit": limit, "offset": offset, "items": records}

    @app.get("/api/v1/suppliers")
    def get_suppliers(limit: int = Query(100, ge=1, le=1000), offset: int = Query(0, ge=0)) -> dict[str, Any]:
        df = _load_table("suppliers")
        page = df.iloc[offset : offset + limit]
        return {
            "total": len(df),
            "limit": limit,
            "offset": offset,
            "items": json.loads(page.to_json(orient="records")),
        }

    @app.get("/api/v1/cdc/events")
    def get_cdc_events(
        after_seq: int = Query(0, ge=0, description="Return CDC events with seq_id > after_seq"),
    ) -> dict[str, Any]:
        df = _load_table("cdc_events")
        filtered = df[df["seq_id"] > after_seq].sort_values("seq_id")
        return {
            "after_seq": after_seq,
            "count": len(filtered),
            "max_seq": int(filtered["seq_id"].max()) if not filtered.empty else after_seq,
            "events": json.loads(filtered.to_json(orient="records")),
        }

    return app


app = create_app()

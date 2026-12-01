"""Tests for the simulated FastAPI CMMS/SRM/CDC enterprise source server."""

from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient

from meridian.generator.synthetic_data import MeridianDataGenerator
from meridian.sources.api_server import create_app


def test_simulated_rest_and_cdc_api(tmp_path: Path) -> None:
    gen = MeridianDataGenerator(scale="smoke", seed=42, inject_faults=True)
    gen.export(tmp_path, formats=("parquet",))

    app = create_app(data_dir=tmp_path)
    client = TestClient(app)

    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["tables_available"] == 21

    wo = client.get("/api/v1/work-orders", params={"limit": 5, "offset": 0})
    assert wo.status_code == 200
    assert len(wo.json()["items"]) == 5

    cdc = client.get("/api/v1/cdc/events", params={"after_seq": 0})
    assert cdc.status_code == 200
    assert cdc.json()["count"] >= 5

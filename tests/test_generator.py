"""Tests for deterministic synthetic data generation, scale profiles, and controlled fault injection."""

from __future__ import annotations

from pathlib import Path

from meridian.generator.synthetic_data import MeridianDataGenerator


def test_deterministic_generation_all_20_entities_plus_cdc() -> None:
    gen1 = MeridianDataGenerator(scale="smoke", seed=42, inject_faults=True)
    gen2 = MeridianDataGenerator(scale="smoke", seed=42, inject_faults=True)

    d1 = gen1.generate_all()
    d2 = gen2.generate_all()

    assert len(d1) == 21  # 20 enterprise entities + cdc_events
    assert len(d1["facilities"]) == 2
    assert len(d1["assets"]) == 25
    assert len(d1["sensor_readings"]) == 1003  # 1,000 valid + 3 injected faults
    assert d1["facilities"].equals(d2["facilities"])
    assert d1["equipment_failures"].equals(d2["equipment_failures"])
    assert "firmware_version_drift" in d1["sensor_readings"].columns


def test_export_all_formats(tmp_path: Path) -> None:
    gen = MeridianDataGenerator(scale="smoke", seed=7, inject_faults=True)
    summary = gen.export(tmp_path, formats=("parquet", "csv", "jsonl"))
    assert summary["scale"] == "smoke"
    assert (tmp_path / "manifest.json").exists()
    assert (tmp_path / "parquet" / "facilities.parquet").exists()
    assert (tmp_path / "csv" / "facilities.csv").exists()
    assert (tmp_path / "jsonl" / "cdc_events.jsonl").exists()

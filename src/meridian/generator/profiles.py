"""Scale profiles for synthetic enterprise data generation."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ScaleProfile:
    name: str
    facilities: int
    assets: int
    sensor_records: int
    days: int
    suppliers: int
    parts: int
    personnel_per_facility: int


SCALE_PROFILES: dict[str, ScaleProfile] = {
    "smoke": ScaleProfile(
        name="smoke",
        facilities=2,
        assets=25,
        sensor_records=1_000,
        days=30,
        suppliers=6,
        parts=20,
        personnel_per_facility=8,
    ),
    "small": ScaleProfile(
        name="small",
        facilities=5,
        assets=250,
        sensor_records=25_000,
        days=90,
        suppliers=15,
        parts=60,
        personnel_per_facility=14,
    ),
    "medium": ScaleProfile(
        name="medium",
        facilities=15,
        assets=2_000,
        sensor_records=500_000,
        days=180,
        suppliers=40,
        parts=150,
        personnel_per_facility=20,
    ),
    "large": ScaleProfile(
        name="large",
        facilities=50,
        assets=10_000,
        sensor_records=5_000_000,
        days=365,
        suppliers=100,
        parts=400,
        personnel_per_facility=25,
    ),
}


def get_scale_profile(
    scale: str,
    *,
    facilities: int | None = None,
    assets: int | None = None,
    sensor_records: int | None = None,
) -> ScaleProfile:
    """Resolve a named profile or build a custom stress-test profile."""
    if scale == "stress":
        return ScaleProfile(
            name="stress",
            facilities=facilities or 10,
            assets=assets or 1_000,
            sensor_records=sensor_records or 100_000,
            days=120,
            suppliers=25,
            parts=100,
            personnel_per_facility=16,
        )
    if scale not in SCALE_PROFILES:
        valid = ", ".join(list(SCALE_PROFILES.keys()) + ["stress"])
        raise ValueError(f"Unknown scale '{scale}'. Choose from: {valid}")
    base = SCALE_PROFILES[scale]
    if facilities or assets or sensor_records:
        return ScaleProfile(
            name=base.name,
            facilities=facilities or base.facilities,
            assets=assets or base.assets,
            sensor_records=sensor_records or base.sensor_records,
            days=base.days,
            suppliers=base.suppliers,
            parts=base.parts,
            personnel_per_facility=base.personnel_per_facility,
        )
    return base

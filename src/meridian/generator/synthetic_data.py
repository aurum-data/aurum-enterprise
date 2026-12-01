"""Deterministic synthetic data generator for all 20 Meridian Industrial Systems entities.

Includes:
- Realistic relational integrity across all 20 entities.
- Statistical & temporal relationships:
  * Equipment degradation (rising temp/vibration) preceding failures.
  * Higher operating tempo -> higher failure probability.
  * Spare-part stockouts -> longer maintenance repair delays.
  * Supplier delivery delays correlated with supplier tier.
  * Personnel qualification levels inversely correlated with operational incident risk.
  * Seasonal production patterns and facility-specific operating characteristics.
- Controlled, reproducible data quality faults (duplicates, nulls, invalid IDs,
  late-arriving/out-of-order events, invalid timestamps, schema drift column,
  referential integrity violations, conflicting updates, unexpected enum values).
- Synthetic CDC change-event feed (Inserts, Updates, Deletes) for incremental demos.
"""

from __future__ import annotations

import json
import math
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from meridian.generator.profiles import ScaleProfile, get_scale_profile

FACILITY_TEMPLATES = [
    ("Chicago Heavy Machining", "North America", "USA", "America/Chicago", "Tier-1", 14500.0, 1.15),
    ("Stuttgart Precision Plant", "Europe", "Germany", "Europe/Berlin", "Tier-1", 16200.0, 0.85),
    ("Monterrey Assembly Hub", "North America", "Mexico", "America/Monterrey", "Tier-2", 9400.0, 1.05),
    ("Osaka Automated Works", "APAC", "Japan", "Asia/Tokyo", "Tier-1", 15800.0, 0.80),
    ("Houston Turbine Forge", "North America", "USA", "America/Chicago", "Tier-1", 17500.0, 1.25),
    ("Lyon Industrial Systems", "Europe", "France", "Europe/Paris", "Tier-2", 12100.0, 0.95),
    ("Pune Component Center", "APAC", "India", "Asia/Kolkata", "Tier-2", 7800.0, 1.10),
    ("Toronto Hydraulic Works", "North America", "Canada", "America/Toronto", "Tier-2", 11900.0, 0.92),
]

ASSET_TYPE_DEFS = [
    ("AT-001", "CNC Machining Center", "Precision", 1200, "HIGH", 68.0, 3.2, 6.0, 3200),
    ("AT-002", "Hydraulic Press 500T", "Forming", 950, "CRITICAL", 74.0, 4.5, 180.0, 450),
    ("AT-003", "Industrial Gas Turbine", "Power", 1600, "CRITICAL", 420.0, 5.1, 14.5, 7200),
    ("AT-004", "High-Pressure Compressor", "Utilities", 1100, "HIGH", 82.0, 3.8, 42.0, 1800),
    ("AT-005", "Automated Packaging Line", "Finishing", 1500, "MEDIUM", 45.0, 2.1, 4.0, 900),
]

FAILURE_MODE_DEFS = [
    ("FM-001", "Bearing Wear", "Mechanical", "HIGH", 14.0),
    ("FM-002", "Thermal Overload", "Thermal", "CRITICAL", 22.0),
    ("FM-003", "Hydraulic Seal Leak", "Hydraulic", "HIGH", 10.5),
    ("FM-004", "Sensor Calibration Drift", "Electrical", "LOW", 4.0),
    ("FM-005", "Gearbox Fatigue", "Mechanical", "CRITICAL", 28.0),
    ("FM-006", "Power Supply Fault", "Electrical", "MEDIUM", 8.0),
]

PART_CATEGORIES = ["Bearings", "Seals", "Sensors", "Valves", "Motors", "Filters", "Actuators"]


class MeridianDataGenerator:
    """Generates deterministic synthetic Meridian datasets with optional fault injection."""

    def __init__(
        self,
        scale: str = "small",
        seed: int = 42,
        inject_faults: bool = True,
        anchor_date: date = date(2026, 6, 1),
        facilities: int | None = None,
        assets: int | None = None,
        sensor_records: int | None = None,
    ) -> None:
        self.profile: ScaleProfile = get_scale_profile(
            scale,
            facilities=facilities,
            assets=assets,
            sensor_records=sensor_records,
        )
        self.seed = seed
        self.inject_faults = inject_faults
        self.anchor_date = anchor_date
        self.rng = np.random.default_rng(seed)

    def generate_all(self) -> dict[str, pd.DataFrame]:
        """Generate all 20 Meridian enterprise entities plus the synthetic CDC feed."""
        datasets: dict[str, pd.DataFrame] = {}

        # 1. Industrial facilities
        facilities = self._gen_facilities()
        datasets["facilities"] = facilities

        # 2. Equipment types
        equipment_types = self._gen_equipment_types()
        datasets["equipment_types"] = equipment_types

        # 3. Failure modes
        failure_modes = self._gen_failure_modes()
        datasets["failure_modes"] = failure_modes

        # 4. Equipment and assets
        assets = self._gen_assets(facilities, equipment_types)
        datasets["assets"] = assets

        # 5. Suppliers
        suppliers = self._gen_suppliers()
        datasets["suppliers"] = suppliers

        # 6. Spare parts
        spare_parts = self._gen_spare_parts(suppliers)
        datasets["spare_parts"] = spare_parts

        # 7. Personnel (contains synthetic PII for governance & masking demos)
        personnel = self._gen_personnel(facilities)
        datasets["personnel"] = personnel

        # 8. Personnel qualifications
        qualifications = self._gen_personnel_qualifications(personnel)
        datasets["personnel_qualifications"] = qualifications

        # 9. Training records
        training_records = self._gen_training_records(personnel)
        datasets["training_records"] = training_records

        # 10. Asset operating histories (operating tempo drives failure risk)
        operating_histories = self._gen_asset_operating_histories(assets, facilities)
        datasets["asset_operating_histories"] = operating_histories

        # 11. Equipment failures (driven by operating tempo & facility risk factor)
        failures = self._gen_equipment_failures(assets, facilities, failure_modes, operating_histories)
        datasets["equipment_failures"] = failures

        # 12. Equipment sensor readings (degradation signature before failure)
        sensor_readings = self._gen_sensor_readings(assets, equipment_types, failures)
        datasets["sensor_readings"] = sensor_readings

        # 13. Inventory transactions (stockouts drive repair delays)
        inventory_txns = self._gen_inventory_transactions(facilities, spare_parts)
        datasets["inventory_transactions"] = inventory_txns

        # 14. Purchase orders
        purchase_orders = self._gen_purchase_orders(facilities, suppliers, spare_parts)
        datasets["purchase_orders"] = purchase_orders

        # 15. Supplier deliveries (lead-time delays correlated with supplier tier)
        supplier_deliveries = self._gen_supplier_deliveries(purchase_orders, suppliers)
        datasets["supplier_deliveries"] = supplier_deliveries

        # 16. Maintenance work orders (linked to failures & stockout delays)
        maintenance_orders = self._gen_maintenance_work_orders(
            assets, failures, personnel, inventory_txns
        )
        datasets["maintenance_work_orders"] = maintenance_orders

        # 17. Operational incidents (linked to personnel qualification levels)
        incidents = self._gen_operational_incidents(facilities, assets, personnel)
        datasets["operational_incidents"] = incidents

        # 18. Production output (seasonal + facility characteristics - downtime impact)
        production = self._gen_production_output(facilities, failures)
        datasets["production_output"] = production

        # 19. Operating expenses
        operating_expenses = self._gen_operating_expenses(facilities, maintenance_orders)
        datasets["operating_expenses"] = operating_expenses

        # 20. Financial transactions
        financial_txns = self._gen_financial_transactions(
            facilities, maintenance_orders, purchase_orders, production
        )
        datasets["financial_transactions"] = financial_txns

        # Synthetic CDC change-event feed (Inserts, Updates, Deletes) for assets & work orders
        datasets["cdc_events"] = self._gen_cdc_events(assets, maintenance_orders)

        if self.inject_faults:
            datasets = self._inject_controlled_faults(datasets)

        return datasets

    def export(
        self,
        output_dir: Path,
        formats: tuple[str, ...] = ("parquet", "csv", "jsonl"),
    ) -> dict[str, Any]:
        """Generate and export all datasets in requested formats; return generation summary."""
        output_dir.mkdir(parents=True, exist_ok=True)
        datasets = self.generate_all()
        summary: dict[str, Any] = {
            "scale": self.profile.name,
            "seed": self.seed,
            "inject_faults": self.inject_faults,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "tables": {},
        }

        for fmt in formats:
            (output_dir / fmt).mkdir(parents=True, exist_ok=True)

        for name, df in datasets.items():
            summary["tables"][name] = {"rows": int(len(df)), "columns": list(df.columns)}
            if "parquet" in formats:
                df.to_parquet(output_dir / "parquet" / f"{name}.parquet", index=False)
            if "csv" in formats:
                df.to_csv(output_dir / "csv" / f"{name}.csv", index=False)
            if "jsonl" in formats:
                # Keep JSONL lightweight for very large sensor tables if needed
                df.to_json(output_dir / "jsonl" / f"{name}.jsonl", orient="records", lines=True, date_format="iso")

        (output_dir / "manifest.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
        return summary

    # ------------------------------------------------------------------
    # Entity Generators
    # ------------------------------------------------------------------

    def _gen_facilities(self) -> pd.DataFrame:
        rows = []
        for i in range(self.profile.facilities):
            tpl = FACILITY_TEMPLATES[i % len(FACILITY_TEMPLATES)]
            suffix = "" if i < len(FACILITY_TEMPLATES) else f" #{(i // len(FACILITY_TEMPLATES)) + 1}"
            rows.append(
                {
                    "facility_id": f"FAC-{i + 1:03d}",
                    "facility_name": f"{tpl[0]}{suffix}",
                    "region": tpl[1],
                    "country": tpl[2],
                    "timezone": tpl[3],
                    "capacity_tier": tpl[4],
                    "downtime_cost_per_hour_usd": round(tpl[5] * float(self.rng.uniform(0.95, 1.05)), 2),
                    "operational_risk_factor": round(tpl[6], 3),
                }
            )
        return pd.DataFrame(rows)

    def _gen_equipment_types(self) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {
                    "asset_type_id": d[0],
                    "asset_type_name": d[1],
                    "category": d[2],
                    "expected_mtbf_hours": d[3],
                    "default_criticality": d[4],
                    "nominal_temp_c": d[5],
                    "nominal_vibration_mm_s": d[6],
                    "nominal_pressure_bar": d[7],
                    "nominal_rpm": d[8],
                }
                for d in ASSET_TYPE_DEFS
            ]
        )

    def _gen_failure_modes(self) -> pd.DataFrame:
        return pd.DataFrame(
            [
                {
                    "failure_mode_id": d[0],
                    "failure_mode_name": d[1],
                    "subsystem": d[2],
                    "default_severity": d[3],
                    "avg_repair_hours": d[4],
                }
                for d in FAILURE_MODE_DEFS
            ]
        )

    def _gen_assets(self, facilities: pd.DataFrame, equipment_types: pd.DataFrame) -> pd.DataFrame:
        fac_ids = facilities["facility_id"].tolist()
        type_ids = equipment_types["asset_type_id"].tolist()
        crit_map = dict(zip(equipment_types["asset_type_id"], equipment_types["default_criticality"]))
        rows = []
        for i in range(self.profile.assets):
            fac_id = fac_ids[i % len(fac_ids)]
            at_id = type_ids[int(self.rng.integers(0, len(type_ids)))]
            age_days = int(self.rng.integers(180, 3650))
            install_dt = self.anchor_date - timedelta(days=age_days)
            rows.append(
                {
                    "asset_id": f"AST-{i + 1:05d}",
                    "facility_id": fac_id,
                    "asset_type_id": at_id,
                    "serial_number": f"SN-{100000 + i}",
                    "install_date": install_dt.isoformat(),
                    "criticality": crit_map[at_id],
                    "status": str(self.rng.choice(["ACTIVE", "ACTIVE", "ACTIVE", "MAINTENANCE", "STANDBY"])),
                    "operating_hours_total": int(age_days * float(self.rng.uniform(10.0, 18.0))),
                    "updated_at": datetime.combine(self.anchor_date, datetime.min.time(), tzinfo=timezone.utc).isoformat(),
                }
            )
        return pd.DataFrame(rows)

    def _gen_suppliers(self) -> pd.DataFrame:
        regions = ["North America", "Europe", "APAC"]
        tiers = ["STRATEGIC", "PREFERRED", "STANDARD"]
        rows = []
        for i in range(self.profile.suppliers):
            tier = tiers[i % len(tiers)]
            lead_days = 5 if tier == "STRATEGIC" else (10 if tier == "PREFERRED" else 16)
            rating = round(float(self.rng.uniform(4.2, 4.9) if tier == "STRATEGIC" else self.rng.uniform(3.1, 4.4)), 2)
            rows.append(
                {
                    "supplier_id": f"SUP-{i + 1:03d}",
                    "supplier_name": f"Meridian Partner Supply {i + 1:02d} Corp",
                    "region": regions[i % len(regions)],
                    "supplier_tier": tier,
                    "contracted_lead_time_days": lead_days,
                    "quality_rating": rating,
                }
            )
        return pd.DataFrame(rows)

    def _gen_spare_parts(self, suppliers: pd.DataFrame) -> pd.DataFrame:
        sup_ids = suppliers["supplier_id"].tolist()
        rows = []
        for i in range(self.profile.parts):
            cat = PART_CATEGORIES[i % len(PART_CATEGORIES)]
            is_crit = bool(i % 3 == 0)
            rows.append(
                {
                    "part_id": f"PRT-{i + 1:04d}",
                    "part_sku": f"SKU-{cat[:3].upper()}-{i + 1:04d}",
                    "part_name": f"Industrial {cat[:-1]} Assembly {i + 1}",
                    "category": cat,
                    "primary_supplier_id": sup_ids[i % len(sup_ids)],
                    "unit_cost_usd": round(float(self.rng.uniform(45.0, 2800.0)), 2),
                    "reorder_point": int(self.rng.integers(5, 25)),
                    "is_critical_spare": is_crit,
                }
            )
        return pd.DataFrame(rows)

    def _gen_personnel(self, facilities: pd.DataFrame) -> pd.DataFrame:
        first_names = ["Alex", "Jordan", "Priya", "Marcus", "Elena", "Kenji", "Sofia", "Liam", "Nadia", "Carlos"]
        last_names = ["Chen", "Patel", "Vargas", "Schmidt", "Tanaka", "Okafor", "Kowalski", "Brooks", "Silva", "Weber"]
        roles = ["Maintenance Technician", "Reliability Engineer", "Plant Operator", "Safety Inspector"]
        rows = []
        pid = 1
        for fac_id in facilities["facility_id"]:
            for _ in range(self.profile.personnel_per_facility):
                fn = first_names[int(self.rng.integers(0, len(first_names)))]
                ln = last_names[int(self.rng.integers(0, len(last_names)))]
                qual_level = int(self.rng.choice([1, 2, 3, 4], p=[0.15, 0.30, 0.35, 0.20]))
                rows.append(
                    {
                        "personnel_id": f"PER-{pid:05d}",
                        "facility_id": fac_id,
                        "full_name": f"{fn} {ln}",
                        "email": f"{fn.lower()}.{ln.lower()}.{pid}@meridian-industrial.example",
                        "employee_ssn_last4": f"{int(self.rng.integers(1000, 9999))}",
                        "job_role": roles[pid % len(roles)],
                        "qualification_level": qual_level,
                        "hire_date": (self.anchor_date - timedelta(days=int(self.rng.integers(90, 2500)))).isoformat(),
                    }
                )
                pid += 1
        return pd.DataFrame(rows)

    def _gen_personnel_qualifications(self, personnel: pd.DataFrame) -> pd.DataFrame:
        certs = ["ISO-18436 Vibration", "High-Voltage Safety", "Hydraulic Systems L2", "CNC Precision Ops"]
        rows = []
        qid = 1
        for _, p in personnel.iterrows():
            cert = certs[qid % len(certs)]
            issue = self.anchor_date - timedelta(days=int(self.rng.integers(30, 700)))
            expiry = issue + timedelta(days=730)
            rows.append(
                {
                    "qualification_id": f"QUAL-{qid:06d}",
                    "personnel_id": p["personnel_id"],
                    "certification_name": cert,
                    "qualification_level": int(p["qualification_level"]),
                    "issued_date": issue.isoformat(),
                    "expiry_date": expiry.isoformat(),
                    "is_active": expiry >= self.anchor_date,
                }
            )
            qid += 1
        return pd.DataFrame(rows)

    def _gen_training_records(self, personnel: pd.DataFrame) -> pd.DataFrame:
        courses = ["Lockout-Tagout Refresher", "Predictive Diagnostics", "OSHA 30 Industrial", "Lean Maintenance"]
        rows = []
        tid = 1
        for _, p in personnel.iterrows():
            comp_date = self.anchor_date - timedelta(days=int(self.rng.integers(5, 300)))
            rows.append(
                {
                    "training_id": f"TRN-{tid:06d}",
                    "personnel_id": p["personnel_id"],
                    "course_name": courses[tid % len(courses)],
                    "completed_date": comp_date.isoformat(),
                    "score_pct": round(float(self.rng.uniform(72.0, 100.0)), 1),
                    "hours_completed": int(self.rng.choice([4, 8, 16, 24])),
                }
            )
            tid += 1
        return pd.DataFrame(rows)

    def _gen_asset_operating_histories(
        self, assets: pd.DataFrame, facilities: pd.DataFrame
    ) -> pd.DataFrame:
        # Weekly operating tempo per asset over the profile horizon
        weeks = max(4, self.profile.days // 7)
        rows = []
        hid = 1
        sample_assets = assets.head(min(len(assets), 500))
        for _, a in sample_assets.iterrows():
            base_tempo = float(self.rng.uniform(0.55, 0.96))
            for w in range(weeks):
                wk_start = self.anchor_date - timedelta(days=(weeks - w) * 7)
                tempo = min(1.0, max(0.3, base_tempo + float(self.rng.normal(0, 0.08))))
                run_hours = round(tempo * 140.0, 1)
                rows.append(
                    {
                        "history_id": f"OPH-{hid:07d}",
                        "asset_id": a["asset_id"],
                        "facility_id": a["facility_id"],
                        "week_start_date": wk_start.isoformat(),
                        "operating_hours": run_hours,
                        "utilization_pct": round(tempo * 100.0, 2),
                        "load_factor": round(min(1.15, tempo * float(self.rng.uniform(0.9, 1.1))), 3),
                    }
                )
                hid += 1
        return pd.DataFrame(rows)

    def _gen_equipment_failures(
        self,
        assets: pd.DataFrame,
        facilities: pd.DataFrame,
        failure_modes: pd.DataFrame,
        operating_histories: pd.DataFrame,
    ) -> pd.DataFrame:
        fac_risk = dict(zip(facilities["facility_id"], facilities["operational_risk_factor"]))
        fac_cost = dict(zip(facilities["facility_id"], facilities["downtime_cost_per_hour_usd"]))
        avg_util = operating_histories.groupby("asset_id")["utilization_pct"].mean().to_dict()
        fm_list = failure_modes.to_dict("records")

        rows = []
        fid = 1
        for _, a in assets.iterrows():
            util = avg_util.get(a["asset_id"], 75.0)
            risk = fac_risk[a["facility_id"]]
            # Higher operating tempo & higher facility risk => higher expected failures
            lam = max(0.15, (util / 80.0) * risk * (self.profile.days / 90.0) * 0.9)
            n_fail = int(self.rng.poisson(lam))
            for _ in range(min(n_fail, 4)):
                fm = fm_list[int(self.rng.integers(0, len(fm_list)))]
                day_offset = int(self.rng.integers(3, max(4, self.profile.days - 1)))
                fail_dt = datetime.combine(
                    self.anchor_date - timedelta(days=day_offset),
                    datetime.min.time(),
                    tzinfo=timezone.utc,
                ) + timedelta(hours=int(self.rng.integers(0, 24)))
                downtime = round(max(1.5, float(self.rng.normal(fm["avg_repair_hours"], 3.5))), 2)
                rows.append(
                    {
                        "failure_id": f"FAIL-{fid:06d}",
                        "asset_id": a["asset_id"],
                        "facility_id": a["facility_id"],
                        "failure_mode_id": fm["failure_mode_id"],
                        "failure_timestamp": fail_dt.isoformat(),
                        "severity": fm["default_severity"],
                        "downtime_hours": downtime,
                        "estimated_lost_production_usd": round(downtime * fac_cost[a["facility_id"]], 2),
                    }
                )
                fid += 1
        return pd.DataFrame(rows)

    def _gen_sensor_readings(
        self,
        assets: pd.DataFrame,
        equipment_types: pd.DataFrame,
        failures: pd.DataFrame,
    ) -> pd.DataFrame:
        n = self.profile.sensor_records
        type_map = equipment_types.set_index("asset_type_id").to_dict("index")
        asset_ids = assets["asset_id"].to_numpy()
        asset_types = assets["asset_type_id"].to_numpy()

        # Map each asset to its earliest failure timestamp to inject pre-failure degradation
        fail_times: dict[str, datetime] = {}
        if not failures.empty:
            for _, f in failures.iterrows():
                ts = datetime.fromisoformat(f["failure_timestamp"])
                if f["asset_id"] not in fail_times or ts < fail_times[f["asset_id"]]:
                    fail_times[f["asset_id"]] = ts

        idx = self.rng.integers(0, len(asset_ids), size=n)
        chosen_assets = asset_ids[idx]
        chosen_types = asset_types[idx]

        # Generate timestamps across the window
        offsets_sec = self.rng.integers(0, self.profile.days * 86400, size=n)
        base_ts = int(datetime.combine(self.anchor_date, datetime.min.time(), tzinfo=timezone.utc).timestamp())
        reading_epochs = base_ts - offsets_sec

        temps = np.empty(n, dtype=np.float64)
        vibs = np.empty(n, dtype=np.float64)
        press = np.empty(n, dtype=np.float64)
        rpms = np.empty(n, dtype=np.float64)
        anomalies = np.zeros(n, dtype=bool)
        ts_strings = []

        for i in range(n):
            tinfo = type_map[chosen_types[i]]
            dt_obj = datetime.fromtimestamp(int(reading_epochs[i]), tz=timezone.utc)
            ts_strings.append(dt_obj.isoformat())

            degradation = 0.0
            ft = fail_times.get(chosen_assets[i])
            if ft is not None:
                hours_before = (ft - dt_obj).total_seconds() / 3600.0
                if 0.0 <= hours_before <= 72.0:
                    # Progressive degradation in the 72 hours preceding failure
                    degradation = (72.0 - hours_before) / 72.0

            temp = tinfo["nominal_temp_c"] * (1.0 + 0.28 * degradation) + float(self.rng.normal(0, 2.5))
            vib = tinfo["nominal_vibration_mm_s"] * (1.0 + 0.95 * degradation) + float(self.rng.normal(0, 0.35))
            pr = tinfo["nominal_pressure_bar"] * (1.0 - 0.12 * degradation) + float(self.rng.normal(0, 0.4))
            rpm = tinfo["nominal_rpm"] * (1.0 - 0.06 * degradation) + float(self.rng.normal(0, 25.0))

            temps[i] = round(temp, 2)
            vibs[i] = round(max(0.1, vib), 3)
            press[i] = round(max(0.1, pr), 2)
            rpms[i] = round(max(0.0, rpm), 1)
            anomalies[i] = bool(degradation > 0.45 or vib > tinfo["nominal_vibration_mm_s"] * 1.55)

        return pd.DataFrame(
            {
                "reading_id": [f"SNR-{i + 1:08d}" for i in range(n)],
                "asset_id": chosen_assets,
                "reading_timestamp": ts_strings,
                "temperature_c": temps,
                "vibration_mm_s": vibs,
                "pressure_bar": press,
                "rpm": rpms,
                "anomaly_flag": anomalies,
            }
        )

    def _gen_inventory_transactions(
        self, facilities: pd.DataFrame, spare_parts: pd.DataFrame
    ) -> pd.DataFrame:
        fac_ids = facilities["facility_id"].tolist()
        part_rows = spare_parts.to_dict("records")
        rows = []
        tid = 1
        n_txns = max(60, len(fac_ids) * len(part_rows) // 2)
        for _ in range(n_txns):
            fac = fac_ids[int(self.rng.integers(0, len(fac_ids)))]
            part = part_rows[int(self.rng.integers(0, len(part_rows)))]
            txn_type = str(self.rng.choice(["ISSUE", "RECEIPT", "ADJUSTMENT"], p=[0.55, 0.35, 0.10]))
            qty = int(self.rng.integers(1, 15))
            qty_signed = -qty if txn_type == "ISSUE" else qty
            stockout = bool(txn_type == "ISSUE" and part["is_critical_spare"] and self.rng.random() < 0.22)
            txn_dt = self.anchor_date - timedelta(days=int(self.rng.integers(1, self.profile.days)))
            rows.append(
                {
                    "inventory_txn_id": f"INV-{tid:07d}",
                    "facility_id": fac,
                    "part_id": part["part_id"],
                    "transaction_date": txn_dt.isoformat(),
                    "transaction_type": txn_type,
                    "quantity_change": qty_signed,
                    "unit_cost_usd": part["unit_cost_usd"],
                    "is_stockout_event": stockout,
                }
            )
            tid += 1
        return pd.DataFrame(rows)

    def _gen_purchase_orders(
        self, facilities: pd.DataFrame, suppliers: pd.DataFrame, spare_parts: pd.DataFrame
    ) -> pd.DataFrame:
        fac_ids = facilities["facility_id"].tolist()
        sup_map = suppliers.set_index("supplier_id").to_dict("index")
        part_rows = spare_parts.to_dict("records")
        rows = []
        n_pos = max(40, len(fac_ids) * 20)
        for i in range(n_pos):
            fac = fac_ids[i % len(fac_ids)]
            part = part_rows[int(self.rng.integers(0, len(part_rows)))]
            sup_id = part["primary_supplier_id"]
            order_dt = self.anchor_date - timedelta(days=int(self.rng.integers(10, self.profile.days)))
            promised_days = int(sup_map[sup_id]["contracted_lead_time_days"])
            qty = int(self.rng.integers(2, 30))
            rows.append(
                {
                    "purchase_order_id": f"PO-{i + 1:06d}",
                    "facility_id": fac,
                    "supplier_id": sup_id,
                    "part_id": part["part_id"],
                    "order_date": order_dt.isoformat(),
                    "promised_delivery_date": (order_dt + timedelta(days=promised_days)).isoformat(),
                    "quantity_ordered": qty,
                    "unit_price_usd": part["unit_cost_usd"],
                    "total_order_value_usd": round(qty * float(part["unit_cost_usd"]), 2),
                }
            )
        return pd.DataFrame(rows)

    def _gen_supplier_deliveries(
        self, purchase_orders: pd.DataFrame, suppliers: pd.DataFrame
    ) -> pd.DataFrame:
        tier_map = dict(zip(suppliers["supplier_id"], suppliers["supplier_tier"]))
        rows = []
        for idx, po in purchase_orders.iterrows():
            tier = tier_map[po["supplier_id"]]
            delay_prob = 0.08 if tier == "STRATEGIC" else (0.18 if tier == "PREFERRED" else 0.34)
            delay_days = int(self.rng.integers(1, 9)) if self.rng.random() < delay_prob else 0
            promised = date.fromisoformat(po["promised_delivery_date"])
            actual = promised + timedelta(days=delay_days)
            qty_ordered = int(po["quantity_ordered"])
            short_ship = self.rng.random() < (delay_prob * 0.5)
            qty_delivered = max(1, qty_ordered - int(self.rng.integers(1, 3))) if short_ship else qty_ordered
            rows.append(
                {
                    "delivery_id": f"DEL-{idx + 1:06d}",
                    "purchase_order_id": po["purchase_order_id"],
                    "supplier_id": po["supplier_id"],
                    "actual_delivery_date": actual.isoformat(),
                    "quantity_delivered": qty_delivered,
                    "delay_days": delay_days,
                    "is_on_time_in_full": bool(delay_days == 0 and qty_delivered >= qty_ordered),
                }
            )
        return pd.DataFrame(rows)

    def _gen_maintenance_work_orders(
        self,
        assets: pd.DataFrame,
        failures: pd.DataFrame,
        personnel: pd.DataFrame,
        inventory_txns: pd.DataFrame,
    ) -> pd.DataFrame:
        stockout_facs = set(inventory_txns.loc[inventory_txns["is_stockout_event"], "facility_id"].tolist())
        per_by_fac = personnel.groupby("facility_id")["personnel_id"].apply(list).to_dict()
        rows = []
        wid = 1

        # Reactive work orders triggered by equipment failures
        for _, f in failures.iterrows():
            fac = f["facility_id"]
            techs = per_by_fac.get(fac, ["PER-00001"])
            has_shortage = fac in stockout_facs and self.rng.random() < 0.35
            shortage_delay = round(float(self.rng.uniform(4.0, 24.0)), 2) if has_shortage else 0.0
            labor_hrs = round(float(f["downtime_hours"]) * float(self.rng.uniform(0.7, 1.3)), 2)
            parts_cost = round(float(self.rng.uniform(250.0, 4800.0)), 2)
            labor_cost = round(labor_hrs * 115.0, 2)
            rows.append(
                {
                    "work_order_id": f"WO-{wid:06d}",
                    "asset_id": f["asset_id"],
                    "facility_id": fac,
                    "failure_id": f["failure_id"],
                    "assigned_personnel_id": techs[int(self.rng.integers(0, len(techs)))],
                    "work_order_type": "REACTIVE",
                    "opened_timestamp": f["failure_timestamp"],
                    "labor_hours": labor_hrs,
                    "parts_cost_usd": parts_cost,
                    "total_cost_usd": round(parts_cost + labor_cost, 2),
                    "downtime_hours": round(float(f["downtime_hours"]) + shortage_delay, 2),
                    "parts_shortage_delay_hours": shortage_delay,
                    "status": "CLOSED",
                }
            )
            wid += 1

        # Planned preventive maintenance work orders (~45% of total)
        n_planned = max(15, int(len(failures) * 0.85))
        asset_records = assets.to_dict("records")
        for _ in range(n_planned):
            a = asset_records[int(self.rng.integers(0, len(asset_records)))]
            fac = a["facility_id"]
            techs = per_by_fac.get(fac, ["PER-00001"])
            day_off = int(self.rng.integers(1, self.profile.days))
            opened = datetime.combine(self.anchor_date - timedelta(days=day_off), datetime.min.time(), tzinfo=timezone.utc)
            labor_hrs = round(float(self.rng.uniform(2.0, 8.0)), 2)
            parts_cost = round(float(self.rng.uniform(80.0, 900.0)), 2)
            rows.append(
                {
                    "work_order_id": f"WO-{wid:06d}",
                    "asset_id": a["asset_id"],
                    "facility_id": fac,
                    "failure_id": None,
                    "assigned_personnel_id": techs[int(self.rng.integers(0, len(techs)))],
                    "work_order_type": "PLANNED",
                    "opened_timestamp": opened.isoformat(),
                    "labor_hours": labor_hrs,
                    "parts_cost_usd": parts_cost,
                    "total_cost_usd": round(parts_cost + labor_hrs * 95.0, 2),
                    "downtime_hours": round(labor_hrs * 0.5, 2),
                    "parts_shortage_delay_hours": 0.0,
                    "status": "CLOSED",
                }
            )
            wid += 1

        return pd.DataFrame(rows)

    def _gen_operational_incidents(
        self, facilities: pd.DataFrame, assets: pd.DataFrame, personnel: pd.DataFrame
    ) -> pd.DataFrame:
        # Lower qualification level => higher incident probability
        asset_by_fac = assets.groupby("facility_id")["asset_id"].apply(list).to_dict()
        rows = []
        iid = 1
        for _, p in personnel.iterrows():
            q = int(p["qualification_level"])
            prob = 0.42 if q == 1 else (0.24 if q == 2 else (0.10 if q == 3 else 0.04))
            if self.rng.random() < prob:
                fac = p["facility_id"]
                fac_assets = asset_by_fac.get(fac, ["AST-00001"])
                inc_dt = self.anchor_date - timedelta(days=int(self.rng.integers(1, self.profile.days)))
                sev = int(self.rng.choice([1, 2, 3, 4], p=[0.4, 0.35, 0.18, 0.07]))
                rows.append(
                    {
                        "incident_id": f"INC-{iid:06d}",
                        "facility_id": fac,
                        "asset_id": fac_assets[int(self.rng.integers(0, len(fac_assets)))],
                        "personnel_id": p["personnel_id"],
                        "incident_date": inc_dt.isoformat(),
                        "incident_type": str(self.rng.choice(["NEAR_MISS", "SAFETY_STOP", "QUALITY_DEFECT", "SPILL"])),
                        "severity_score": sev,
                        "lost_hours": round(float(sev * self.rng.uniform(1.0, 5.0)), 2),
                        "financial_impact_usd": round(float(sev * self.rng.uniform(800.0, 4500.0)), 2),
                    }
                )
                iid += 1
        return pd.DataFrame(rows)

    def _gen_production_output(
        self, facilities: pd.DataFrame, failures: pd.DataFrame
    ) -> pd.DataFrame:
        fail_downtime = (
            failures.assign(fail_date=failures["failure_timestamp"].str.slice(0, 10))
            .groupby(["facility_id", "fail_date"])["downtime_hours"]
            .sum()
            .to_dict()
            if not failures.empty
            else {}
        )
        rows = []
        pid = 1
        for _, f in facilities.iterrows():
            base_target = 1200 if f["capacity_tier"] == "Tier-1" else 750
            for d in range(self.profile.days):
                prod_dt = self.anchor_date - timedelta(days=self.profile.days - d)
                # Seasonal wave across day-of-year
                day_of_year = prod_dt.timetuple().tm_yday
                seasonal = 1.0 + 0.12 * math.sin(2.0 * math.pi * day_of_year / 365.0)
                target = int(round(base_target * seasonal))
                dt_hrs = float(fail_downtime.get((f["facility_id"], prod_dt.isoformat()), 0.0))
                avail_factor = max(0.55, 1.0 - (dt_hrs / 48.0))
                produced = int(round(target * avail_factor * float(self.rng.uniform(0.92, 1.03))))
                scrap = int(round(produced * float(self.rng.uniform(0.01, 0.045))))
                oee = round(min(98.5, max(45.0, (produced / max(1, target)) * (1.0 - scrap / max(1, produced)) * 100.0)), 2)
                rows.append(
                    {
                        "production_id": f"PRD-{pid:07d}",
                        "facility_id": f["facility_id"],
                        "production_date": prod_dt.isoformat(),
                        "target_units": target,
                        "units_produced": produced,
                        "scrap_units": scrap,
                        "operating_hours": round(max(8.0, 22.0 - min(12.0, dt_hrs)), 2),
                        "oee_pct": oee,
                    }
                )
                pid += 1
        return pd.DataFrame(rows)

    def _gen_operating_expenses(
        self, facilities: pd.DataFrame, maintenance_orders: pd.DataFrame
    ) -> pd.DataFrame:
        categories = ["ENERGY", "DIRECT_LABOR", "UTILITIES", "COMPLIANCE"]
        rows = []
        eid = 1
        months = max(1, self.profile.days // 30)
        for _, f in facilities.iterrows():
            scale = 1.4 if f["capacity_tier"] == "Tier-1" else 0.9
            for m in range(months):
                exp_dt = self.anchor_date - timedelta(days=(months - m) * 30)
                for cat in categories:
                    rows.append(
                        {
                            "expense_id": f"EXP-{eid:06d}",
                            "facility_id": f["facility_id"],
                            "expense_date": exp_dt.isoformat(),
                            "expense_category": cat,
                            "amount_usd": round(float(self.rng.uniform(18000.0, 85000.0)) * scale, 2),
                        }
                    )
                    eid += 1
        return pd.DataFrame(rows)

    def _gen_financial_transactions(
        self,
        facilities: pd.DataFrame,
        maintenance_orders: pd.DataFrame,
        purchase_orders: pd.DataFrame,
        production: pd.DataFrame,
    ) -> pd.DataFrame:
        rows = []
        tid = 1
        # Sample maintenance & procurement postings + weekly revenue postings
        for _, wo in maintenance_orders.head(min(len(maintenance_orders), 300)).iterrows():
            rows.append(
                {
                    "financial_txn_id": f"FIN-{tid:07d}",
                    "facility_id": wo["facility_id"],
                    "transaction_date": str(wo["opened_timestamp"])[:10],
                    "account_category": "MAINTENANCE_COST",
                    "reference_id": wo["work_order_id"],
                    "amount_usd": -abs(float(wo["total_cost_usd"])),
                }
            )
            tid += 1
        for _, po in purchase_orders.head(min(len(purchase_orders), 200)).iterrows():
            rows.append(
                {
                    "financial_txn_id": f"FIN-{tid:07d}",
                    "facility_id": po["facility_id"],
                    "transaction_date": po["order_date"],
                    "account_category": "PROCUREMENT_SPEND",
                    "reference_id": po["purchase_order_id"],
                    "amount_usd": -abs(float(po["total_order_value_usd"])),
                }
            )
            tid += 1
        for _, pr in production.iloc[::7].iterrows():
            rows.append(
                {
                    "financial_txn_id": f"FIN-{tid:07d}",
                    "facility_id": pr["facility_id"],
                    "transaction_date": pr["production_date"],
                    "account_category": "PRODUCTION_REVENUE",
                    "reference_id": pr["production_id"],
                    "amount_usd": round(float(pr["units_produced"]) * 142.5, 2),
                }
            )
            tid += 1
        return pd.DataFrame(rows)

    def _gen_cdc_events(
        self, assets: pd.DataFrame, maintenance_orders: pd.DataFrame
    ) -> pd.DataFrame:
        """Generate synthetic CDC feed (I/U/D) including an out-of-order event and conflicting update."""
        base_ts = datetime.combine(self.anchor_date, datetime.min.time(), tzinfo=timezone.utc)
        sample_assets = assets.head(min(5, len(assets))).to_dict("records")
        events = []
        seq = 1

        # Updates to existing assets (SCD2 triggers: status / criticality / facility transfer)
        for i, a in enumerate(sample_assets[:3]):
            updated = dict(a)
            updated["status"] = "MAINTENANCE" if i == 0 else "ACTIVE"
            updated["criticality"] = "CRITICAL"
            updated["updated_at"] = (base_ts + timedelta(hours=seq)).isoformat()
            events.append(
                {
                    "seq_id": seq,
                    "entity": "assets",
                    "op": "U",
                    "record_key": a["asset_id"],
                    "event_ts": (base_ts + timedelta(hours=seq)).isoformat(),
                    "payload_json": json.dumps(updated),
                }
            )
            seq += 1

        # New asset Insert
        new_asset = dict(sample_assets[0])
        new_asset["asset_id"] = "AST-99901"
        new_asset["serial_number"] = "SN-999901"
        new_asset["status"] = "ACTIVE"
        new_asset["updated_at"] = (base_ts + timedelta(hours=seq)).isoformat()
        events.append(
            {
                "seq_id": seq,
                "entity": "assets",
                "op": "I",
                "record_key": new_asset["asset_id"],
                "event_ts": (base_ts + timedelta(hours=seq)).isoformat(),
                "payload_json": json.dumps(new_asset),
            }
        )
        seq += 1

        # Soft-delete event for a decommissioned asset
        if len(sample_assets) >= 4:
            del_asset = dict(sample_assets[3])
            del_asset["status"] = "DECOMMISSIONED"
            del_asset["updated_at"] = (base_ts + timedelta(hours=seq)).isoformat()
            events.append(
                {
                    "seq_id": seq,
                    "entity": "assets",
                    "op": "D",
                    "record_key": del_asset["asset_id"],
                    "event_ts": (base_ts + timedelta(hours=seq)).isoformat(),
                    "payload_json": json.dumps(del_asset),
                }
            )
            seq += 1

        # Out-of-order / conflicting older update for sample_assets[0] (should NOT overwrite newer seq 1)
        stale_asset = dict(sample_assets[0])
        stale_asset["status"] = "STANDBY"
        stale_asset["updated_at"] = (base_ts - timedelta(hours=2)).isoformat()
        events.append(
            {
                "seq_id": seq,
                "entity": "assets",
                "op": "U",
                "record_key": stale_asset["asset_id"],
                "event_ts": (base_ts - timedelta(hours=2)).isoformat(),
                "payload_json": json.dumps(stale_asset),
            }
        )

        return pd.DataFrame(events)

    # ------------------------------------------------------------------
    # Controlled Data Quality Fault Injection
    # ------------------------------------------------------------------

    def _inject_controlled_faults(self, datasets: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
        """Inject reproducible, documented data quality defects for Silver quarantine validation."""
        # 1. Duplicate records in maintenance_work_orders
        wo = datasets["maintenance_work_orders"].copy()
        if len(wo) >= 3:
            dups = wo.iloc[:2].copy()
            # Conflicting update on duplicate work_order_id
            dups.iloc[1, dups.columns.get_loc("total_cost_usd")] = float(dups.iloc[1]["total_cost_usd"]) + 50.0
            wo = pd.concat([wo, dups], ignore_index=True)

        # 2. Invalid identifier + referential integrity violation + unexpected enum in maintenance_work_orders
        bad_wo = pd.DataFrame(
            [
                {
                    "work_order_id": None,  # Missing primary key
                    "asset_id": "AST-00001",
                    "facility_id": "FAC-001",
                    "failure_id": None,
                    "assigned_personnel_id": "PER-00001",
                    "work_order_type": "REACTIVE",
                    "opened_timestamp": "2026-05-15T10:00:00+00:00",
                    "labor_hours": 4.0,
                    "parts_cost_usd": 120.0,
                    "total_cost_usd": 500.0,
                    "downtime_hours": 3.0,
                    "parts_shortage_delay_hours": 0.0,
                    "status": "CLOSED",
                },
                {
                    "work_order_id": "WO-BAD-FK",
                    "asset_id": "AST-999999-INVALID",  # Referential integrity violation
                    "facility_id": "FAC-999",
                    "failure_id": None,
                    "assigned_personnel_id": "PER-00001",
                    "work_order_type": "UNEXPECTED_MODE",  # Unexpected categorical value
                    "opened_timestamp": "NOT-A-TIMESTAMP",  # Invalid timestamp
                    "labor_hours": -5.0,
                    "parts_cost_usd": 100.0,
                    "total_cost_usd": 100.0,
                    "downtime_hours": -2.0,
                    "parts_shortage_delay_hours": 0.0,
                    "status": "CLOSED",
                },
            ]
        )
        datasets["maintenance_work_orders"] = pd.concat([wo, bad_wo], ignore_index=True)

        # 3. Sensor readings: duplicate burst, invalid timestamp, null asset_id, and schema drift column
        snr = datasets["sensor_readings"].copy()
        snr["firmware_version_drift"] = "v2.4-optional"  # Controlled schema evolution column
        if len(snr) >= 5:
            bad_snr = pd.DataFrame(
                [
                    snr.iloc[0].to_dict(),  # Exact duplicate
                    {
                        "reading_id": "SNR-BAD-TS",
                        "asset_id": snr.iloc[0]["asset_id"],
                        "reading_timestamp": "2099-99-99T00:00:00",  # Invalid timestamp
                        "temperature_c": 70.0,
                        "vibration_mm_s": 3.0,
                        "pressure_bar": 10.0,
                        "rpm": 1200.0,
                        "anomaly_flag": False,
                        "firmware_version_drift": "v2.4-optional",
                    },
                    {
                        "reading_id": "SNR-NULL-AST",
                        "asset_id": None,  # Missing FK
                        "reading_timestamp": "2026-05-10T08:00:00+00:00",
                        "temperature_c": None,  # Missing value
                        "vibration_mm_s": 2.1,
                        "pressure_bar": 9.5,
                        "rpm": 1100.0,
                        "anomaly_flag": False,
                        "firmware_version_drift": "v2.4-optional",
                    },
                ]
            )
            datasets["sensor_readings"] = pd.concat([snr, bad_snr], ignore_index=True)

        return datasets

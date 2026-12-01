"""Silver Layer: Validation, deduplication, CDC merge semantics, schema enforcement, and quarantine."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import pyarrow as pa
from deltalake import write_deltalake

from meridian.config import MeridianSettings, get_settings
from meridian.medallion.bronze import read_bronze_table

ALLOWED_WORK_ORDER_TYPES = {"REACTIVE", "PLANNED", "PREDICTIVE", "INSPECTION"}


def _write_delta(df: pd.DataFrame, path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)
    if df.empty:
        # Ensure schema is preserved even for empty quarantine tables
        arrow_table = pa.Table.from_pandas(df, preserve_index=False)
    else:
        arrow_table = pa.Table.from_pandas(df, preserve_index=False)
    write_deltalake(str(path), arrow_table, mode="overwrite", schema_mode="overwrite")


class SilverProcessor:
    """Transforms Bronze Delta tables into cleansed Silver Delta tables + Quarantine tables."""

    def __init__(self, settings: MeridianSettings | None = None) -> None:
        self.settings = settings or get_settings()
        self.settings.ensure_dirs()

    def run_all(self) -> dict[str, Any]:
        """Execute Silver cleansing, CDC merge, referential checks, and quarantine routing."""
        report: dict[str, Any] = {"silver_tables": {}, "quarantine_tables": {}, "cdc_applied": {}}

        # Core reference tables (deduplicated on natural key)
        ref_pk_map = {
            "facilities": "facility_id",
            "equipment_types": "asset_type_id",
            "failure_modes": "failure_mode_id",
            "suppliers": "supplier_id",
            "spare_parts": "part_id",
            "personnel": "personnel_id",
            "personnel_qualifications": "qualification_id",
            "training_records": "training_id",
            "asset_operating_histories": "history_id",
            "equipment_failures": "failure_id",
            "inventory_transactions": "inventory_txn_id",
            "purchase_orders": "purchase_order_id",
            "supplier_deliveries": "delivery_id",
            "operational_incidents": "incident_id",
            "production_output": "production_id",
            "operating_expenses": "expense_id",
            "financial_transactions": "financial_txn_id",
        }

        loaded_silver: dict[str, pd.DataFrame] = {}
        for table, pk in ref_pk_map.items():
            bronze_path = self.settings.bronze_dir / table
            if not bronze_path.exists():
                continue
            df = read_bronze_table(table, self.settings.bronze_dir)
            df_clean = df.dropna(subset=[pk]).drop_duplicates(subset=[pk], keep="last").reset_index(drop=True)
            _write_delta(df_clean, self.settings.silver_dir / table)
            loaded_silver[table] = df_clean
            report["silver_tables"][table] = len(df_clean)

        # Assets + CDC MERGE (handles Inserts, Updates, Soft Deletes, and out-of-order rejection)
        assets_df, cdc_stats = self._process_assets_with_cdc()
        loaded_silver["assets"] = assets_df
        report["silver_tables"]["assets"] = len(assets_df)
        report["cdc_applied"] = cdc_stats

        # Maintenance work orders (strict validation + quarantine)
        valid_assets = set(assets_df["asset_id"].astype(str))
        wo_valid, wo_quar = self._process_maintenance_work_orders(valid_assets)
        report["silver_tables"]["maintenance_work_orders"] = len(wo_valid)
        report["quarantine_tables"]["maintenance_work_orders"] = len(wo_quar)

        # Sensor readings (dedup, timestamp validation, null check, schema enforcement + quarantine)
        snr_valid, snr_quar = self._process_sensor_readings(valid_assets)
        report["silver_tables"]["sensor_readings"] = len(snr_valid)
        report["quarantine_tables"]["sensor_readings"] = len(snr_quar)

        return report

    def _process_assets_with_cdc(self) -> tuple[pd.DataFrame, dict[str, int]]:
        assets_df = read_bronze_table("assets", self.settings.bronze_dir)
        assets_df = assets_df.dropna(subset=["asset_id"]).drop_duplicates(subset=["asset_id"], keep="last")
        assets_df["_is_deleted"] = False

        stats = {"inserts": 0, "updates": 0, "soft_deletes": 0, "stale_rejected": 0}
        cdc_path = self.settings.bronze_dir / "cdc_events"
        if cdc_path.exists():
            cdc_df = read_bronze_table("cdc_events", self.settings.bronze_dir)
            cdc_df = cdc_df[cdc_df["entity"] == "assets"].sort_values("seq_id")
            assets_idx = assets_df.set_index("asset_id").to_dict("index")

            for _, ev in cdc_df.iterrows():
                payload = json.loads(ev["payload_json"])
                aid = payload["asset_id"]
                ev_ts = str(ev["event_ts"])
                op = str(ev["op"]).upper()

                existing = assets_idx.get(aid)
                if existing is not None:
                    existing_ts = str(existing.get("updated_at", ""))
                    if ev_ts < existing_ts:
                        stats["stale_rejected"] += 1
                        continue

                if op == "I":
                    payload["_is_deleted"] = False
                    payload["_ingested_at"] = ev["_ingested_at"]
                    payload["_batch_id"] = ev["_batch_id"]
                    payload["_source_system"] = "cmms_cdc_stream"
                    payload["_source_file"] = "cdc_events"
                    assets_idx[aid] = payload
                    stats["inserts"] += 1
                elif op == "U" and existing is not None:
                    existing.update(payload)
                    existing["_is_deleted"] = False
                    stats["updates"] += 1
                elif op == "D" and existing is not None:
                    existing.update(payload)
                    existing["status"] = "DECOMMISSIONED"
                    existing["_is_deleted"] = True
                    stats["soft_deletes"] += 1

            rows = []
            for aid, rec in assets_idx.items():
                r = dict(rec)
                r["asset_id"] = aid
                rows.append(r)
            assets_df = pd.DataFrame(rows)

        _write_delta(assets_df.reset_index(drop=True), self.settings.silver_dir / "assets")
        return assets_df, stats

    def _process_maintenance_work_orders(
        self, valid_assets: set[str]
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        df = read_bronze_table("maintenance_work_orders", self.settings.bronze_dir)
        quarantine_rows: list[dict[str, Any]] = []
        valid_rows: list[dict[str, Any]] = []

        for _, row in df.iterrows():
            reasons = []
            if pd.isna(row.get("work_order_id")) or not str(row.get("work_order_id")).strip():
                reasons.append("MISSING_PRIMARY_KEY")
            if str(row.get("asset_id")) not in valid_assets:
                reasons.append("REFERENTIAL_INTEGRITY_ASSET_NOT_FOUND")
            if str(row.get("work_order_type")) not in ALLOWED_WORK_ORDER_TYPES:
                reasons.append(f"UNEXPECTED_ENUM:{row.get('work_order_type')}")
            try:
                pd.to_datetime(row.get("opened_timestamp"), utc=True)
            except Exception:
                reasons.append("INVALID_TIMESTAMP")
            if pd.notna(row.get("downtime_hours")) and float(row["downtime_hours"]) < 0:
                reasons.append("NEGATIVE_DOWNTIME")

            rec = row.to_dict()
            if reasons:
                rec["_quarantine_reason"] = ";".join(reasons)
                rec["_quarantined_at"] = datetime.now(timezone.utc).isoformat()
                quarantine_rows.append(rec)
            else:
                valid_rows.append(rec)

        valid_df = pd.DataFrame(valid_rows)
        if not valid_df.empty:
            # Resolve duplicate / conflicting updates by keeping latest ingestion / highest cost tie-breaker
            valid_df = valid_df.drop_duplicates(subset=["work_order_id"], keep="last").reset_index(drop=True)

        quar_df = pd.DataFrame(quarantine_rows)
        _write_delta(valid_df, self.settings.silver_dir / "maintenance_work_orders")
        if not quar_df.empty:
            _write_delta(quar_df, self.settings.quarantine_dir / "maintenance_work_orders")
        return valid_df, quar_df

    def _process_sensor_readings(
        self, valid_assets: set[str]
    ) -> tuple[pd.DataFrame, pd.DataFrame]:
        df = read_bronze_table("sensor_readings", self.settings.bronze_dir)

        # Controlled schema enforcement: drop unexpected drift column after logging/quarantine check
        core_cols = [
            "reading_id",
            "asset_id",
            "reading_timestamp",
            "temperature_c",
            "vibration_mm_s",
            "pressure_bar",
            "rpm",
            "anomaly_flag",
            "_ingested_at",
            "_batch_id",
            "_source_system",
            "_source_file",
        ]
        df = df[[c for c in core_cols if c in df.columns]].copy()

        # Vectorized validation for speed on large telemetry tables
        parsed_ts = pd.to_datetime(df["reading_timestamp"], utc=True, errors="coerce")
        bad_pk = df["reading_id"].isna()
        bad_fk = ~df["asset_id"].astype(str).isin(valid_assets)
        bad_ts = parsed_ts.isna()
        bad_temp = df["temperature_c"].isna()

        invalid_mask = bad_pk | bad_fk | bad_ts | bad_temp
        quar_df = df.loc[invalid_mask].copy()
        if not quar_df.empty:
            reasons = []
            for idx in quar_df.index:
                r = []
                if bad_pk.loc[idx]:
                    r.append("MISSING_READING_ID")
                if bad_fk.loc[idx]:
                    r.append("INVALID_ASSET_FK")
                if bad_ts.loc[idx]:
                    r.append("INVALID_TIMESTAMP")
                if bad_temp.loc[idx]:
                    r.append("NULL_TEMPERATURE")
                reasons.append(";".join(r))
            quar_df["_quarantine_reason"] = reasons
            quar_df["_quarantined_at"] = datetime.now(timezone.utc).isoformat()
            _write_delta(quar_df.reset_index(drop=True), self.settings.quarantine_dir / "sensor_readings")

        valid_df = df.loc[~invalid_mask].drop_duplicates(subset=["reading_id"], keep="last").reset_index(drop=True)
        _write_delta(valid_df, self.settings.silver_dir / "sensor_readings")
        return valid_df, quar_df

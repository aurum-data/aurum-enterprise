"""Persistent JSON watermark and checkpoint store for idempotent incremental ingestion."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


class WatermarkStore:
    """Stores per-source high-water marks and run checkpoints on disk."""

    def __init__(self, state_file: Path) -> None:
        self.state_file = state_file
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        if not self.state_file.exists():
            self._write({})

    def _read(self) -> dict[str, Any]:
        return json.loads(self.state_file.read_text(encoding="utf-8"))

    def _write(self, data: dict[str, Any]) -> None:
        self.state_file.write_text(json.dumps(data, indent=2), encoding="utf-8")

    def get(self, source_name: str, default: Any = None) -> Any:
        data = self._read()
        entry = data.get(source_name)
        return entry["watermark"] if entry else default

    def update(self, source_name: str, watermark: Any, batch_id: str, rows: int) -> None:
        data = self._read()
        data[source_name] = {
            "watermark": watermark,
            "last_batch_id": batch_id,
            "last_row_count": rows,
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }
        self._write(data)

    def reset(self, source_name: str | None = None) -> None:
        """Reset one or all watermarks to support historical backfill and replay."""
        if source_name is None:
            self._write({})
        else:
            data = self._read()
            data.pop(source_name, None)
            self._write(data)

    def snapshot(self) -> dict[str, Any]:
        return self._read()

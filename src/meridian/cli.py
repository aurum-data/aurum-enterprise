"""Unified CLI for the Meridian Enterprise Data Platform Accelerator."""

from __future__ import annotations

import json
from pathlib import Path

import typer
from rich.console import Console
from rich.table import Table

from meridian.config import get_settings
from meridian.generator.synthetic_data import MeridianDataGenerator
from meridian.interoperability.open_format_exchange import (
    export_parquet_exchange_bundle,
    run_delta_time_travel_and_evolution_demo,
)
from meridian.medallion.orchestrator import LocalOrchestrator
from meridian.parity.verifier import compare_kpi_snapshots, export_local_kpi_baseline

app = typer.Typer(help="Meridian Enterprise Data Platform Accelerator CLI")
console = Console()


@app.command()
def generate(
    scale: str = typer.Option("small", help="Dataset scale: smoke, small, medium, large, stress"),
    seed: int = typer.Option(42, help="Deterministic random seed"),
    output_dir: Path | None = typer.Option(None, help="Output directory (defaults to MERIDIAN_DATA_DIR/raw)"),
) -> None:
    """Generate deterministic synthetic Meridian enterprise datasets."""
    settings = get_settings()
    target = output_dir or settings.raw_dir
    gen = MeridianDataGenerator(scale=scale, seed=seed, inject_faults=True)
    summary = gen.export(target)
    table = Table(title=f"Generated Meridian Synthetic Data (scale={scale}, seed={seed})")
    table.add_column("Entity")
    table.add_column("Rows", justify="right")
    for name, info in summary["tables"].items():
        table.add_row(name, f"{info['rows']:,}")
    console.print(table)


@app.command()
def run(
    scale: str = typer.Option("small", help="Dataset scale: smoke, small, medium, large, stress"),
    seed: int = typer.Option(42, help="Deterministic random seed"),
    skip_dbt: bool = typer.Option(False, help="Skip dbt build step"),
) -> None:
    """Run the full Profile A local pipeline end-to-end."""
    orch = LocalOrchestrator()
    result = orch.run_end_to_end(scale=scale, seed=seed, backfill=True, run_dbt=not skip_dbt)
    console.print_json(data=result)
    if not skip_dbt and result["dbt"]["returncode"] != 0:
        raise typer.Exit(code=1)


@app.command()
def interop() -> None:
    """Run local Delta Lake time travel / schema evolution demo and export Parquet exchange bundle."""
    tt = run_delta_time_travel_and_evolution_demo()
    bundle = export_parquet_exchange_bundle()
    baseline = export_local_kpi_baseline()
    console.print_json(data={"delta_time_travel": tt, "parquet_bundle_files": len(bundle["files"]), "kpi_baseline": str(baseline)})


@app.command()
def parity(
    candidate_json: Path = typer.Argument(..., help="Path to Databricks or Snowflake KPI export JSON"),
    tolerance_pct: float = typer.Option(0.01, help="Allowed relative percentage tolerance"),
) -> None:
    """Verify cross-platform KPI parity against the local DuckDB baseline."""
    baseline_path = export_local_kpi_baseline()
    base_data = json.loads(baseline_path.read_text(encoding="utf-8"))["kpis"]
    cand_raw = json.loads(candidate_json.read_text(encoding="utf-8"))
    cand_data = cand_raw.get("kpis", cand_raw)
    report = compare_kpi_snapshots(base_data, cand_data, tolerance_pct=tolerance_pct)
    console.print_json(data=report)
    if not report["passed"]:
        raise typer.Exit(code=1)


@app.command("serve-api")
def serve_api(host: str = "127.0.0.1", port: int = 8000) -> None:
    """Start the simulated FastAPI CMMS/SRM/CDC source server."""
    import uvicorn

    uvicorn.run("meridian.sources.api_server:app", host=host, port=port, reload=False)


if __name__ == "__main__":
    app()

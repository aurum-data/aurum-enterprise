# One-command local Profile A execution script (Windows PowerShell)
$ErrorActionPreference = "Stop"

Write-Host "=== Meridian Enterprise Data Platform Accelerator (Profile A Local) ===" -ForegroundColor Cyan

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    Write-Host "Creating Python 3.12 virtual environment with uv..." -ForegroundColor Yellow
    uv venv --python 3.12 .venv
    uv pip install --python .venv\Scripts\python.exe -e ".[dbt,dev]"
}

Write-Host "`n[1/3] Running End-to-End Medallion + dbt Pipeline (scale=small, seed=42)..." -ForegroundColor Green
.\.venv\Scripts\meridian.exe run --scale small --seed 42

Write-Host "`n[2/3] Running Open-Format Interoperability & KPI Baseline Export..." -ForegroundColor Green
.\.venv\Scripts\meridian.exe interop

Write-Host "`n[3/3] Running Automated Test Suite (pytest)..." -ForegroundColor Green
.\.venv\Scripts\pytest.exe -v

Write-Host "`nAll local checks passed! Launch dashboard with:" -ForegroundColor Cyan
Write-Host "  .\.venv\Scripts\streamlit.exe run src\meridian\dashboard\app.py" -ForegroundColor White

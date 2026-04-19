$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot

Write-Host ""
Write-Host "========================================================================"
Write-Host " Operations Agentic AI - PowerShell launcher"
Write-Host "========================================================================"
Write-Host ""

$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) {
    Write-Host "[ERROR] Python was not found on PATH. Install Python 3.9+ and re-run." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "[1/2] Running demo (main.py)..."
python main.py
if ($LASTEXITCODE -ne 0) {
    Write-Host "[ERROR] main.py exited with an error." -ForegroundColor Red
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host ""
Write-Host "[2/2] Opening dashboard and diagrams..."
Start-Process "dashboard.html"
Start-Process "diagrams.html"

Write-Host ""
Write-Host "Done."
Read-Host "Press Enter to exit"

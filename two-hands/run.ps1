# Run two-hands Hand Mouse (Windows)
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path .venv\Scripts\python.exe)) {
    Write-Host "Virtual env missing. Run .\install.ps1 first."
    exit 1
}

& .\.venv\Scripts\python.exe app.py

# Build Windows EXE for two-hands app
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path .venv\Scripts\python.exe)) {
    Write-Host "Virtual env missing. Run .\install.ps1 first."
    exit 1
}

.\.venv\Scripts\Activate.ps1
pip install -r requirements-build.txt

python -m PyInstaller `
  --noconfirm --clean --windowed `
  --collect-all mediapipe --collect-all cv2 `
  --hidden-import arabic_reshaper --hidden-import bidi `
  --name HandMouseTwoHands `
  app.py

Write-Host "EXE: dist\HandMouseTwoHands\HandMouseTwoHands.exe"

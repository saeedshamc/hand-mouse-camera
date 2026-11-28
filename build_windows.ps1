# Build Windows EXE for both one-hand and two-hand apps
# Usage: .\build_windows.ps1

$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "==> Installing build dependencies..."
python -m pip install --upgrade pip
pip install -r requirements-build.txt

$common = @(
    "--noconfirm",
    "--clean",
    "--windowed",
    "--collect-all", "mediapipe",
    "--collect-all", "cv2",
    "--hidden-import", "arabic_reshaper",
    "--hidden-import", "bidi"
)

Write-Host "==> Building HandMouse (one hand)..."
python -m PyInstaller @common --name HandMouse app.py

Write-Host "==> Building HandMouseTwoHands..."
python -m PyInstaller @common --name HandMouseTwoHands app_two_hands.py

Write-Host ""
Write-Host "Done."
Write-Host "EXE files:"
Write-Host "  dist\HandMouse\HandMouse.exe"
Write-Host "  dist\HandMouseTwoHands\HandMouseTwoHands.exe"

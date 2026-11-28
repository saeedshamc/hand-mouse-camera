#!/usr/bin/env bash
# Build Linux binaries for both one-hand and two-hand apps
# Usage: bash build_linux.sh

set -euo pipefail
cd "$(dirname "$0")"

echo "==> Installing build dependencies..."
python3 -m pip install --upgrade pip
pip3 install -r requirements-build.txt

COMMON=(
  --noconfirm
  --clean
  --windowed
  --collect-all mediapipe
  --collect-all cv2
  --hidden-import arabic_reshaper
  --hidden-import bidi
)

echo "==> Building HandMouse (one hand)..."
python3 -m PyInstaller "${COMMON[@]}" --name HandMouse app.py

echo "==> Building HandMouseTwoHands..."
python3 -m PyInstaller "${COMMON[@]}" --name HandMouseTwoHands app_two_hands.py

echo ""
echo "Done."
echo "Binaries:"
echo "  dist/HandMouse/HandMouse"
echo "  dist/HandMouseTwoHands/HandMouseTwoHands"
echo ""
echo "Note: On Linux, run under a desktop session (X11 recommended for pyautogui)."

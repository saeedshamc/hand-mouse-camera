#!/usr/bin/env bash
# Build Linux binary for two-hands app
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
  echo "Virtual env missing. Run ./install.sh first."
  exit 1
fi

source .venv/bin/activate
pip install -r requirements-build.txt

python -m PyInstaller \
  --noconfirm --clean --windowed \
  --collect-all mediapipe --collect-all cv2 \
  --hidden-import arabic_reshaper --hidden-import bidi \
  --name HandMouseTwoHands \
  app.py

echo "Binary: dist/HandMouseTwoHands/HandMouseTwoHands"

#!/usr/bin/env bash
# Run two-hands Hand Mouse (Linux)
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -x .venv/bin/python ]; then
  echo "Virtual env missing. Run ./install.sh first."
  exit 1
fi

.venv/bin/python app.py

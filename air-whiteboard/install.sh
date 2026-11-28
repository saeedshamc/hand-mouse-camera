#!/usr/bin/env bash
# Install dependencies for air-whiteboard (Linux)
set -euo pipefail
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  python3 -m venv .venv
fi

source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
echo "Done. Run with: ./run.sh"

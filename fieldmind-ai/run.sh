#!/usr/bin/env bash
# FieldMind AI — one-command local run (macOS / Linux / Git-Bash)
set -euo pipefail
cd "$(dirname "$0")"

PY=".venv/bin/python"
[ -f "$PY" ] || PY=".venv/Scripts/python.exe"   # Windows venv layout under Git-Bash

if [ ! -d ".venv" ]; then
  echo "Creating virtual environment..."
  python -m venv .venv
  [ -f ".venv/bin/python" ] && PY=".venv/bin/python" || PY=".venv/Scripts/python.exe"
  "$PY" -m pip install --upgrade pip
  "$PY" -m pip install -r requirements.txt
fi

echo "Starting FieldMind AI on http://localhost:8000/app/"
"$PY" -m uvicorn app.main:app --reload --port 8000

#!/usr/bin/env bash
set -euo pipefail

# Launch the Music Analyzer Pro GUI with proper environment on macOS/Linux

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PROJ_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
cd "$PROJ_DIR"

# Activate venv if present
if [[ -d "venv" ]]; then
  # shellcheck disable=SC1091
  source "venv/bin/activate"
fi

# Ensure GUI mode (not CI/offscreen)
unset CI || true
unset QT_QPA_PLATFORM || true

# Logs in project folder
export LOG_DIR="$PROJ_DIR/.logs"
mkdir -p "$LOG_DIR"

# PYTHONPATH for src
export PYTHONPATH="$PROJ_DIR/src"

exec python src/main.py


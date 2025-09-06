#!/usr/bin/env bash
set -euo pipefail

# Launch the Tidal-style Player GUI

SCRIPT_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
PROJ_DIR=$(cd "$SCRIPT_DIR/.." && pwd)
cd "$PROJ_DIR"

if [[ -d "venv" ]]; then
  # shellcheck disable=SC1091
  source "venv/bin/activate"
fi

unset CI || true
unset QT_QPA_PLATFORM || true

export LOG_DIR="$PROJ_DIR/.logs"
mkdir -p "$LOG_DIR"

export PYTHONPATH="$PROJ_DIR/src"

exec python src/music_player.py


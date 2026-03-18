#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "${ROOT_DIR}"

if [ ! -x "${ROOT_DIR}/.venv/bin/pytest" ]; then
  echo "Local virtualenv missing. Create it first and install requirements-dev.txt." >&2
  exit 1
fi

export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1
export RUN_LIVE_OLLAMA=1
export OLLAMA_BASE_URL="${OLLAMA_BASE_URL:-http://127.0.0.1:11434/v1}"

"${ROOT_DIR}/.venv/bin/pytest" -p no:cacheprovider tests/test_ollama_live.py -s

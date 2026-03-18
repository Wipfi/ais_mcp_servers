#!/usr/bin/env bash
set -euo pipefail

wait_for_http() {
  local url="$1"
  local label="$2"
  local attempts="${3:-120}"
  local sleep_sec="${4:-1}"

  for _ in $(seq 1 "${attempts}"); do
    if curl -sf "${url}" >/dev/null 2>&1; then
      return 0
    fi
    sleep "${sleep_sec}"
  done

  echo "Timed out waiting for ${label} at ${url}" >&2
  return 1
}

bridge_base="${MCP_BRIDGE_URL%/}"
wait_for_http "${bridge_base}/health" "mcp_bridge"

if [ "${LLM_PROVIDER:-scripted}" = "ollama" ]; then
  ollama_base="${OLLAMA_BASE_URL:-http://ollama:11434/v1}"
  native_base="${ollama_base%/}"
  native_base="${native_base%/v1}"
  wait_for_http "${native_base}/api/tags" "ollama"

  if [ -n "${OLLAMA_MODEL:-}" ]; then
    found_model=0
    for _ in $(seq 1 180); do
      if curl -sf "${native_base}/api/tags" | grep -F "\"name\":\"${OLLAMA_MODEL}\"" >/dev/null 2>&1; then
        found_model=1
        break
      fi
      sleep 2
    done
    if [ "${found_model}" -ne 1 ]; then
      echo "Timed out waiting for Ollama model ${OLLAMA_MODEL} at ${native_base}" >&2
      exit 1
    fi
  fi
fi

exec "$@"

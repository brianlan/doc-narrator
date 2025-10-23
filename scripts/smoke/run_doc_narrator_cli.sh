#!/usr/bin/env bash
set -euo pipefail

# Smoke test for Doc Narrator CLI. This script runs validate and a short run
# using the provided configuration file. It is intended for CI environments to
# catch obvious wiring issues before running heavier benchmarks.


CONFIG_PATH=${1:-config/narration.yaml}

if [[ -n "${CLI:-}" ]]; then
  # shellcheck disable=SC2206
  CLI_CMD=(${CLI})
else
  CLI_CMD=(python -m cli.main)
fi

echo "[smoke] Using config: ${CONFIG_PATH}" >&2


"${CLI_CMD[@]}" narrate validate --config "${CONFIG_PATH}"


"${CLI_CMD[@]}" narrate run --config "${CONFIG_PATH}"

echo "[smoke] Completed" >&2

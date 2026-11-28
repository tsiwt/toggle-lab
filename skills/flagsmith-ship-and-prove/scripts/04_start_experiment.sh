#!/usr/bin/env bash
# Starts a previously-created experiment. Starting it LOCKS the flag and
# turns on live traffic allocation — always confirm with the user first.
#
# Usage: ./04_start_experiment.sh <environment-key> <experiment-id> [--yes]
set -euo pipefail

ENVIRONMENT_KEY="${1:-}"
EXPERIMENT_ID="${2:-}"
AUTO_YES="${3:-}"

if [[ -z "$ENVIRONMENT_KEY" || -z "$EXPERIMENT_ID" ]]; then
  echo "Usage: $0 <environment-key> <experiment-id> [--yes]" >&2
  exit 2
fi

if [[ "$AUTO_YES" != "--yes" ]]; then
  read -r -p "Start experiment $EXPERIMENT_ID now? This locks the flag. [y/N] " REPLY
  if [[ ! "$REPLY" =~ ^[Yy]$ ]]; then
    echo "Aborted — nothing was started."
    exit 0
  fi
fi

flagsmith api "api/v1/environments/${ENVIRONMENT_KEY}/experiments/${EXPERIMENT_ID}/start/" --method POST --json >/dev/null

STATUS="$(flagsmith api "api/v1/environments/${ENVIRONMENT_KEY}/experiments/${EXPERIMENT_ID}/" --json --jq '.status')"
echo "Experiment $EXPERIMENT_ID status: $STATUS"
if [[ "$STATUS" != '"running"' && "$STATUS" != "running" ]]; then
  echo "Warning: expected status 'running', got $STATUS. Check the dashboard." >&2
fi

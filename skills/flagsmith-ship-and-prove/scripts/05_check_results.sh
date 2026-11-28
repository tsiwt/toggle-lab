#!/usr/bin/env bash
# Refreshes and prints an experiment's results in plain language.
# Results can only be refreshed once every 5 minutes — if you just refreshed,
# this script still reads the latest cached results.
#
# Usage: ./05_check_results.sh <environment-key> <experiment-id>
set -euo pipefail

ENVIRONMENT_KEY="${1:-}"
EXPERIMENT_ID="${2:-}"
if [[ -z "$ENVIRONMENT_KEY" || -z "$EXPERIMENT_ID" ]]; then
  echo "Usage: $0 <environment-key> <experiment-id>" >&2
  exit 2
fi

echo "Refreshing results (ignored if refreshed in the last 5 minutes)..."
flagsmith api "environments/${ENVIRONMENT_KEY}/experiments/${EXPERIMENT_ID}/results/refresh/" --method POST --json >/dev/null || true

RESULTS="$(flagsmith api "environments/${ENVIRONMENT_KEY}/experiments/${EXPERIMENT_ID}/results/" --json)"

echo "$RESULTS" | jq -r '
  "Exposures so far:",
  (.variants[]? | "  \(.key // "control"): \(.exposures // 0) exposures, \(.conversions // 0) conversions"),
  "",
  "Win probabilities:",
  (.variants[]? | "  \(.key // "control"): \((.win_probability // 0) * 100 | round)%")
' 2>/dev/null || {
  echo "Could not parse the expected result shape — printing raw results instead:"
  echo "$RESULTS" | jq .
}

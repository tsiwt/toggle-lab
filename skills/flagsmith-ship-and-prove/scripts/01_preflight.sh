#!/usr/bin/env bash
# Checks the Flagsmith CLI is ready and the target environment has a
# connected warehouse (experiments can't run without one).
#
# Usage: ./01_preflight.sh <environment-key>
set -euo pipefail

ENVIRONMENT_KEY="${1:-}"
if [[ -z "$ENVIRONMENT_KEY" ]]; then
  echo "Usage: $0 <environment-key>" >&2
  exit 2
fi

if ! command -v flagsmith >/dev/null 2>&1; then
  echo "The Flagsmith CLI is not installed. Install it with:" >&2
  echo "  curl -fsSL https://get.flagsmith.com | sh" >&2
  echo "or:  brew install Flagsmith/tap/flagsmith" >&2
  exit 1
fi

VERSION="$(flagsmith --version)"
echo "flagsmith CLI version: $VERSION"

echo "Checking auth / project access..."
flagsmith project list --json >/dev/null

echo "Checking that environment '$ENVIRONMENT_KEY' has a connected warehouse..."
WAREHOUSES="$(flagsmith api "api/v1/environments/${ENVIRONMENT_KEY}/warehouse-connections/" --json)"
COUNT="$(echo "$WAREHOUSES" | jq 'length')"
if [[ "$COUNT" -eq 0 ]]; then
  echo "No warehouse connected for this environment. Experiments cannot run yet." >&2
  echo "Connect one from the dashboard (Flagsmith Cloud) or see the self-hosted" >&2
  echo "Flagsmith-database setup in ../../../docs/HANDOFF_FOR_LOCAL_AGENT.md." >&2
  exit 1
fi

echo "OK: warehouse connected ($COUNT connection(s)). Ready for 02_create_flag.sh."

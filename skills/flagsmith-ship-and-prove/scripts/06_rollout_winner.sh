#!/usr/bin/env bash
# Ships the winning variant to 100% of the environment by updating the
# flag's live default value, via the experimental Updating Flags admin
# endpoint. This is a production change — always confirm with the user
# first and read back the before/after state.
#
# Unlike the other scripts here, this one calls the API directly with curl
# instead of `flagsmith api`, because the Updating Flags endpoint lives
# under /api/__future__/ rather than the CLI's usual /api/v1/ path.
#
# Requires two environment variables (NOT read from the CLI's keychain,
# since a shell script can't reach that):
#   FLAGSMITH_API_URL   e.g. https://api.flagsmith.com  (no /api/v1 suffix)
#   FLAGSMITH_API_KEY   a Master API Key for your organisation
#
# Usage: ./06_rollout_winner.sh <environment-key> <feature-id> <winning-value> [value-type] [--yes]
set -euo pipefail

ENVIRONMENT_KEY="${1:-}"
FEATURE_ID="${2:-}"
WINNING_VALUE="${3:-}"
VALUE_TYPE="${4:-string}"
AUTO_YES="${5:-}"

if [[ -z "$ENVIRONMENT_KEY" || -z "$FEATURE_ID" || -z "$WINNING_VALUE" ]]; then
  echo "Usage: $0 <environment-key> <feature-id> <winning-value> [value-type] [--yes]" >&2
  exit 2
fi

if [[ -z "${FLAGSMITH_API_URL:-}" || -z "${FLAGSMITH_API_KEY:-}" ]]; then
  echo "Set FLAGSMITH_API_URL (e.g. https://api.flagsmith.com) and FLAGSMITH_API_KEY" >&2
  echo "(a Master API Key) before running this script." >&2
  exit 1
fi

FUTURE_URL="${FLAGSMITH_API_URL%/}/api/__future__/environments/${ENVIRONMENT_KEY}/features/${FEATURE_ID}/"

echo "Current state of feature $FEATURE_ID in environment $ENVIRONMENT_KEY:"
BEFORE="$(curl -sf -H "Authorization: Api-Key ${FLAGSMITH_API_KEY}" "$FUTURE_URL")"
echo "$BEFORE" | jq .

if [[ "$AUTO_YES" != "--yes" ]]; then
  read -r -p "Set the live value to '$WINNING_VALUE' for 100% of users now? [y/N] " REPLY
  if [[ ! "$REPLY" =~ ^[Yy]$ ]]; then
    echo "Aborted — nothing was changed."
    exit 0
  fi
fi

PAYLOAD="$(jq -n --arg value "$WINNING_VALUE" --arg type "$VALUE_TYPE" \
  '{environment_default: {value: {type: $type, value: $value}}}')"

AFTER="$(curl -sf -X PATCH \
  -H "Authorization: Api-Key ${FLAGSMITH_API_KEY}" \
  -H "Content-Type: application/json" \
  -d "$PAYLOAD" \
  "$FUTURE_URL")"

echo
echo "Rolled out. New state:"
echo "$AFTER" | jq .
echo
echo "To roll back, re-run this script with the previous value:"
echo "$BEFORE" | jq -r '"  ./06_rollout_winner.sh '"$ENVIRONMENT_KEY $FEATURE_ID"' \(.environment_default.value.value) --yes"'

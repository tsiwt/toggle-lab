#!/usr/bin/env bash
# Creates a multivariate flag and its variants.
#
# Usage: ./02_create_flag.sh <flag-name> <control-value> <variant-key:value> [<variant-key:value> ...]
#
# Example:
#   ./02_create_flag.sh signup_form_variant short_form long_form:long_form
set -euo pipefail

if [[ $# -lt 3 ]]; then
  echo "Usage: $0 <flag-name> <control-value> <variant-key:value> [...]" >&2
  exit 2
fi

FLAG_NAME="$1"
CONTROL_VALUE="$2"
shift 2

echo "Creating flag '$FLAG_NAME' with control value '$CONTROL_VALUE'..."
flagsmith feature create "$FLAG_NAME" --value "$CONTROL_VALUE" --enabled

for spec in "$@"; do
  KEY="${spec%%:*}"
  VALUE="${spec#*:}"
  if [[ -z "$KEY" || -z "$VALUE" || "$KEY" == "$spec" ]]; then
    echo "Variant spec must be key:value, got '$spec'" >&2
    exit 2
  fi
  echo "Adding variant '$KEY' -> '$VALUE' (weight 0 — the experiment sets the real split)..."
  flagsmith feature variant add "$FLAG_NAME" --value "$VALUE" --key "$KEY" --weight 0
done

echo
echo "Flag + variants created. Current state:"
flagsmith feature get "$FLAG_NAME" --json \
  --jq '{id: .id, value: .value, variants: [.multivariate_options[] | {key, id, value}]}'

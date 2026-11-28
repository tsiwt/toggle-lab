#!/usr/bin/env bash
# Creates the metric and the experiment for a flag whose variants already
# exist (run 02_create_flag.sh first). Does NOT start the experiment.
#
# Usage:
#   ./03_create_metric_and_experiment.sh <environment-key> <flag-name> <metric-name> \
#       <event-name> "<hypothesis>" <control-value> <variant-key:percentage> [...]
#
# Example:
#   ./03_create_metric_and_experiment.sh abc123 signup_form_variant "Signup completed" \
#       signup_completed "A 3-field form converts more than our 6-field form." short_form long_form:50
set -euo pipefail

if [[ $# -lt 7 ]]; then
  echo "Usage: $0 <environment-key> <flag-name> <metric-name> <event-name> <hypothesis> <control-value> <variant-key:percentage> [...]" >&2
  exit 2
fi

ENVIRONMENT_KEY="$1"; FLAG_NAME="$2"; METRIC_NAME="$3"; EVENT_NAME="$4"; HYPOTHESIS="$5"; CONTROL_VALUE="$6"
shift 6

echo "Looking up '$FLAG_NAME' feature id and variant ids..."
FEATURE_JSON="$(flagsmith feature get "$FLAG_NAME" --json)"
FEATURE_ID="$(echo "$FEATURE_JSON" | jq '.id')"

echo "Creating metric '$METRIC_NAME' (event: $EVENT_NAME)..."
METRIC_PAYLOAD="$(jq -n --arg name "$METRIC_NAME" --arg event "$EVENT_NAME" \
  '{name: $name, aggregation: "occurrence", direction: "up", definition: {version: 1, event: $event}}')"
METRIC_RESPONSE="$(echo "$METRIC_PAYLOAD" | flagsmith api "api/v1/environments/${ENVIRONMENT_KEY}/experiment-metrics/" --input - --json)"
METRIC_ID="$(echo "$METRIC_RESPONSE" | jq '.id')"
echo "metric_id=$METRIC_ID"

echo "Building variant allocations..."
ALLOCATIONS="[]"
for spec in "$@"; do
  KEY="${spec%%:*}"
  PCT="${spec#*:}"
  if [[ -z "$KEY" || -z "$PCT" || "$KEY" == "$spec" ]]; then
    echo "Variant spec must be key:percentage, got '$spec'" >&2
    exit 2
  fi
  VARIANT_ID="$(echo "$FEATURE_JSON" | jq --arg key "$KEY" '.variants[] | select(.key == $key) | .id')"
  if [[ -z "$VARIANT_ID" ]]; then
    echo "No variant with key '$KEY' found on flag '$FLAG_NAME'. Run 02_create_flag.sh first." >&2
    exit 1
  fi
  ALLOCATIONS="$(echo "$ALLOCATIONS" | jq --argjson id "$VARIANT_ID" --argjson pct "$PCT" \
    '. + [{multivariate_feature_option: $id, percentage_allocation: $pct}]')"
done

TOTAL_PCT="$(echo "$ALLOCATIONS" | jq '[.[].percentage_allocation] | add')"
if awk -v t="$TOTAL_PCT" 'BEGIN { exit !(t >= 100) }'; then
  echo "Variant allocations sum to $TOTAL_PCT%, leaving no room for the control value. Aborting." >&2
  exit 1
fi

echo "Creating experiment on feature id $FEATURE_ID..."
EXPERIMENT_PAYLOAD="$(jq -n \
  --argjson feature "$FEATURE_ID" \
  --arg name "${FLAG_NAME}: ${HYPOTHESIS:0:60}" \
  --arg hypothesis "$HYPOTHESIS" \
  --argjson metric "$METRIC_ID" \
  --arg control_value "$CONTROL_VALUE" \
  --argjson allocations "$ALLOCATIONS" \
  '{
    feature: $feature,
    name: $name,
    hypothesis: $hypothesis,
    metrics: [{metric: $metric, expected_direction: "increase"}],
    experiment_rollout: {
      enabled: true,
      rollout_percentage: 100,
      feature_state_value: {type: "string", value: $control_value},
      multivariate_feature_state_values: $allocations
    }
  }')"

EXPERIMENT_RESPONSE="$(echo "$EXPERIMENT_PAYLOAD" | flagsmith api "api/v1/environments/${ENVIRONMENT_KEY}/experiments/" --input - --json)"
EXPERIMENT_ID="$(echo "$EXPERIMENT_RESPONSE" | jq '.id')"

echo
echo "Created (not started):"
echo "  feature_id=$FEATURE_ID metric_id=$METRIC_ID experiment_id=$EXPERIMENT_ID"
echo
echo "Show this summary to the user and get an explicit yes before running:"
echo "  ./04_start_experiment.sh $ENVIRONMENT_KEY $EXPERIMENT_ID"

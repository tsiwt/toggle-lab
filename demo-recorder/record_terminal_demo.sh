#!/usr/bin/env bash
# record_terminal_demo.sh — runs the CLI side of the Toggle Lab pipeline
# (create flag → create metric & experiment → start → generate traffic →
# check results) with narration printed before each step, paced with
# short pauses so it's watchable, and logs exactly when each narration
# line happened relative to the script's own start.
#
# STATUS: written, and its narration-logging format has been exercised by
# tests/test_stitch_logic.py (which parses a sample log in this same
# format). The actual Flagsmith/CLI commands have NOT been run from this
# script in a live environment — only the shape of the commands has been
# checked against skills/flagsmith-ship-and-prove's own scripts.
#
# This script does NOT capture video itself — screen recording is OS-level
# and this repo has no way to drive your specific desktop from here. Start
# your own screen recorder (OBS, Windows Game Bar: Win+Alt+R, macOS
# Cmd+Shift+5, or any other) BEFORE running this script, then stop it when
# this script prints "DONE".
#
# Usage:
#   # Dry run (no real Flagsmith calls — just prints what each step would
#   # do, with the same pacing). Good for rehearsing before the real take:
#   ./record_terminal_demo.sh
#
#   # Real run, against a live project:
#   export FLAGSMITH_API_KEY=<master api key>
#   export FLAGSMITH_API_URL=https://api.flagsmith.com/api/v1/
#   export FLAGSMITH_ENVIRONMENT_KEY=<environment key>
#   export FLAGSMITH_BASE_URL=http://localhost:3000   # the running app
#   ./record_terminal_demo.sh
#
# Output: demo-recorder/output/narration_log.tsv — one line per narration
# beat, "<elapsed_seconds>\t<text>", timed against THIS run, for
# stitch_video.py to burn in as captions synced to your actual recording.
set -uo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
OUTPUT_DIR="$SCRIPT_DIR/output"
LOG_FILE="$OUTPUT_DIR/narration_log.tsv"
PACE_SECONDS="${DEMO_PACE_SECONDS:-2}"

mkdir -p "$OUTPUT_DIR"
: > "$LOG_FILE"

DRY_RUN=true
if [[ -n "${FLAGSMITH_API_KEY:-}" && -n "${FLAGSMITH_ENVIRONMENT_KEY:-}" ]]; then
  DRY_RUN=false
fi

say() {
  local text="$1"
  printf '%s\n' ">>> $text"
  printf '%s\t%s\n' "$SECONDS" "$text" >> "$LOG_FILE"
  sleep "$PACE_SECONDS"
}

run_or_dry() {
  local description="$1"
  shift
  if $DRY_RUN; then
    printf '    [dry-run] would run: %s\n' "$*"
  else
    "$@"
  fi
}

echo "=== Toggle Lab terminal demo ==="
if $DRY_RUN; then
  echo "(DRY RUN — set FLAGSMITH_API_KEY and FLAGSMITH_ENVIRONMENT_KEY for a real run)"
fi
echo "Start your screen recorder now if you haven't already."
sleep "$PACE_SECONDS"

say "Our signup form has six fields. Let's test a three-field version against it."

say "First, create the multivariate flag with its two variants."
run_or_dry "create flag" \
  "$REPO_ROOT/skills/flagsmith-ship-and-prove/scripts/02_create_flag.sh" \
  signup_form_variant short_form long_form:long_form

say "Now the metric and the experiment — a 50/50 split, not started yet."
run_or_dry "create metric and experiment" \
  "$REPO_ROOT/skills/flagsmith-ship-and-prove/scripts/03_create_metric_and_experiment.sh" \
  "${FLAGSMITH_ENVIRONMENT_KEY:-<environment-key>}" signup_form_variant \
  "Signup completed" signup_completed \
  "A 3-field signup form converts more visitors than our 6-field form." \
  short_form long_form:50

say "Starting the experiment. This locks the flag and turns on live traffic allocation."
run_or_dry "start experiment" \
  "$REPO_ROOT/skills/flagsmith-ship-and-prove/scripts/04_start_experiment.sh" \
  "${FLAGSMITH_ENVIRONMENT_KEY:-<environment-key>}" "${DEMO_EXPERIMENT_ID:-<experiment-id>}" --yes

say "Now some traffic — a few hundred simulated visits, since four days isn't enough for real ones."
run_or_dry "simulate traffic" \
  python3 "$REPO_ROOT/traffic-simulator/simulate_traffic.py" \
  --base-url "${FLAGSMITH_BASE_URL:-http://localhost:3000}" --num-users 400 --seed 7

say "And the results — which version is actually winning."
run_or_dry "check results" \
  "$REPO_ROOT/skills/flagsmith-ship-and-prove/scripts/05_check_results.sh" \
  "${FLAGSMITH_ENVIRONMENT_KEY:-<environment-key>}" "${DEMO_EXPERIMENT_ID:-<experiment-id>}"

say "That's the whole loop: flag, experiment, result, all through the Flagsmith CLI, with a human approving every step that changes something live."

echo ""
echo "DONE. Narration log written to: $LOG_FILE"
echo "Stop your screen recorder now, then run stitch_video.py."

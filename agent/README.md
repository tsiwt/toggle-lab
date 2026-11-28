# Flagsmith experiment agent (Track 02)

A small, reusable Python CLI — not a one-off prompt — that takes a Flagsmith
Experimentation test from an idea to a running experiment, and later ships
the winner. Every step that changes something in Flagsmith (creating the
experiment's flag/metric/experiment, starting it, rolling out the winner)
requires an explicit confirmation, so a human is always the one who pulls
the trigger — matching Track 02's judging note, "a human approves changes."

## Why this is a tool and not just a prompt

Flagsmith's own docs ship a prompt for Claude Code that does something
similar interactively. This agent packages the same idea as a standalone,
scriptable tool: it writes a plan file you can diff/review/commit, it is not
tied to any one coding agent, and it can be dropped into a CI job once you
trust it (e.g. `apply --yes` after a plan has been reviewed in a PR).

## Install

```bash
pip install -r requirements.txt
```

## Credentials

```bash
export FLAGSMITH_API_KEY=<a Master API Key for your organisation>
export FLAGSMITH_API_URL=https://api.flagsmith.com/api/v1/   # or your self-hosted URL
```

See the repo-root `README.md` (Setup section) for how to create a project and
key, including the self-hosted/Docker path.

## Usage

```bash
# 1. Plan — no network calls, just validates input and writes a plan file.
python flagsmith_experiment_agent.py plan \
  --flag signup_form_variant \
  --control-value short_form \
  --variant long_form:long_form \
  --metric-name "Signup completed" \
  --event signup_completed \
  --hypothesis "A 3-field signup form converts more visitors than our 6-field form." \
  --environment-key <your environment key>

# 2. Review .flagsmith-experiment-plan.json, then apply it.
python flagsmith_experiment_agent.py apply        # asks to confirm
python flagsmith_experiment_agent.py apply --yes  # skips the prompt

# 3. Start the experiment once the app is wired to the flag (see ../app).
python flagsmith_experiment_agent.py start --environment-key <key> --experiment-id <id>

# 4. Check results once traffic has flowed (see ../traffic-simulator).
python flagsmith_experiment_agent.py status --environment-key <key> --experiment-id <id>

# 5. Ship the winner to everyone.
python flagsmith_experiment_agent.py rollout \
  --environment-key <key> --feature-id <id> --winning-value short_form
```

## Tests

```bash
pytest
```

`tests/test_payloads.py` covers every pure payload-building function
(`build_metric_payload`, `build_experiment_payload`, `build_rollout_payload`,
`even_split`) with no network and no Flagsmith account required.

The `plan → apply → start` flow was run against a live Flagsmith Cloud
project; it created the `signup_form_variant` flag, the `Signup completed`
metric and experiment 1641, and started it. `status` reads the experiment's
results. `rollout` only works once the experiment has ended (the flag is
locked while it runs).

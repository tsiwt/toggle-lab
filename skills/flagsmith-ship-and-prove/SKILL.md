---
name: flagsmith-ship-and-prove
description: Runs a complete Flagsmith Experimentation workflow with the Flagsmith CLI — create a multivariate flag and its variants, create a metric and an experiment, start it, check results once traffic has flowed, and roll the winner out to everyone. Use when the user wants to set up an A/B test on Flagsmith, check how an experiment is doing, or ship the winning variant, and wants it done through the CLI rather than by hand in the dashboard.
license: MIT
compatibility: Requires the Flagsmith CLI v2+, a Flagsmith project with experimentation enabled (Cloud or self-hosted), and the `jq` command. Network access to the Flagsmith API.
metadata:
  author: toggle-lab
  version: "1.0"
  hackathon: wemakedevs-toggle-wars-2026
  track: "04-flagsmith-agent-skills"
---

# Flagsmith: ship and prove

Take a single hypothesis through the whole lifecycle of a Flagsmith
Experimentation test: flag → metric → experiment → results → rollout. This
is one job with six steps, not six unrelated commands — run them in order,
and stop to ask for confirmation at every step that changes something a
real user would see.

Built for the idea "Prove it works: set up an experiment and roll the
winner out to everyone" from Track 04 of the Toggle Wars hackathon.

## Before you start

1. Confirm the CLI is installed and authenticated:
   ```
   flagsmith --version      # must report v2 or later
   flagsmith project list
   ```
   If it isn't, install it (`curl -fsSL https://get.flagsmith.com | sh` or
   `brew install Flagsmith/tap/flagsmith`) and authenticate
   (`flagsmith login` for Cloud, or load a `flagsmith.env` for a self-hosted
   instance — see `references/api-payloads.md`).
2. Ask the user for: the project, the environment, the flag name, the
   control value, one or more variant values, the metric's event name, and
   the hypothesis. Don't guess these — a wrong event name means an
   experiment that silently never counts a single conversion.
3. Bind the repo/working directory to the right project and environment:
   ```
   flagsmith init --project <project> --environment <environment key>
   ```
4. Check the environment has a connected warehouse — experiments can't run
   without one:
   ```
   flagsmith api "api/v1/environments/<environment key>/warehouse-connections/" --json
   ```
   If the list is empty, stop and tell the user to connect one (Flagsmith
   Cloud: a managed warehouse from the dashboard; self-hosted: the
   Flagsmith-database option — see `references/api-payloads.md`).

## Step 1 — Create the flag and its variants

```
./scripts/02_create_flag.sh <flag-name> <control-value> <variant-key>:<variant-value> [<variant-key>:<variant-value> ...]
```

This runs `flagsmith feature create` then `flagsmith feature variant add`
for each variant, with `--weight 0` (the real split comes from the
experiment, not the flag). **Every variant needs a key** — one created
without a key records no exposures and silently ruins the experiment.
Verify afterwards with `flagsmith feature get <flag-name> --json`.

## Step 2 — Create the metric and the experiment

```
./scripts/03_create_metric_and_experiment.sh <environment-key> <flag-name> <metric-name> <event-name> "<hypothesis>" <control-value> <variant-key>:<percentage> [...]
```

This calls `flagsmith api` twice — once for the metric
(`experiment-metrics/`), once for the experiment (`experiments/`) — using
the exact JSON shapes in `references/api-payloads.md`. The script prints
the created `metric_id` and `experiment_id`; record both. The experiment is
**not started yet**.

## Step 3 — Show the plan, get a human decision

Before going further, summarise what Step 1–2 just created (the flag, its
variants, the metric's event name, the split) and **stop and ask the user
to confirm** before starting the experiment. Starting it locks the flag and
turns on live traffic allocation — that's the one irreversible-feeling step
in this whole workflow, so it gets its own explicit yes.

## Step 4 — Start the experiment

```
./scripts/04_start_experiment.sh <environment-key> <experiment-id>
```

Only run this after the user has said yes. Confirms the resulting status is
`running`.

## Step 5 — Check results

Once the app has real (or simulated) traffic flowing — see the companion
`traffic-simulator/` in this repo for how to generate it — results take a
minute or two to appear and can only be refreshed once every 5 minutes:

```
./scripts/05_check_results.sh <environment-key> <experiment-id>
```

Read back the win probability for each variant and summarise it in plain
language ("variant B has an 82% chance of beating control"), not just the
raw JSON.

## Step 6 — Ship the winner

Once the user picks a winner (never pick it for them — show the numbers and
ask), roll it out to the whole environment:

```
./scripts/06_rollout_winner.sh <environment-key> <feature-id> <winning-value>
```

This is a production change: it uses the (experimental) Updating Flags
admin endpoint to set the flag's live default value for 100% of users. The
script prints the flag's state before and after the change so there is a
plain rollback path — to revert, re-run the previous value through the same
script.

## Safety rules (read this before running anything)

- Never run Step 4 (start) or Step 6 (rollout) without an explicit "yes" from
  the user in this conversation. Everything up to Step 3 is safe to redo or
  throw away; these two are not.
- Keep CLI output small: pipe through `--json --jq` to the two or three
  fields actually needed (see `references/token-budget.md`), and record the
  byte/token count of a representative run for the submission's demo.
- If any script's `flagsmith` or `curl` call fails, stop and show the exact
  error — do not retry blindly or guess a workaround (per the official
  Flagsmith coding-agent prompt's own rule).
- Never print or persist the Master API Key / `flagsmith.env` contents.

## Reference files

- `references/api-payloads.md` — exact JSON bodies for every endpoint this
  skill calls, and the local/self-hosted CLI credential setup.
- `references/token-budget.md` — how to keep output small and how to record
  the token count the Track 04 scorecard asks for.

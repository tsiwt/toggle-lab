# API payload reference for flagsmith-ship-and-prove

Every shape below comes from the Flagsmith Experimentation and CLI docs as
of 2026-11-28. The CLI's `flagsmith api <path>` passes these straight
through with the CLI's own stored credentials, so you never need to touch
an API key by hand.

## Metric — `POST environments/<environment key>/experiment-metrics/`

```json
{
  "name": "Signup completed",
  "aggregation": "occurrence",
  "direction": "up",
  "definition": { "version": 1, "event": "signup_completed" }
}
```

`definition.event` must exactly match (case-sensitive) the event name the
app's SDK call sends with `trackEvent(...)`.

## Experiment — `POST environments/<environment key>/experiments/`

```json
{
  "feature": 123,
  "name": "Short vs long signup form",
  "hypothesis": "A 3-field signup form converts more visitors than our 6-field form.",
  "metrics": [{ "metric": 456, "expected_direction": "increase" }],
  "experiment_rollout": {
    "enabled": true,
    "rollout_percentage": 100,
    "feature_state_value": { "type": "string", "value": "short_form" },
    "multivariate_feature_state_values": [
      { "multivariate_feature_option": 789, "percentage_allocation": 50 }
    ]
  }
}
```

- `feature` is the flag's numeric id (`flagsmith feature get <flag> --json`).
- `multivariate_feature_option` ids come from the same `feature get` call,
  under each variant's `id`.
- The percentages in `multivariate_feature_state_values` must sum to less
  than 100 — whatever's left over goes to the control value.

## Start — `POST environments/<environment key>/experiments/<id>/start/`

No body. Check the response's `status` is `"running"`.

## Results — refresh then read

```
POST environments/<environment key>/experiments/<id>/results/refresh/   (no body; once every 5 minutes)
GET  environments/<environment key>/experiments/<id>/results/
```

## Rollout (ship the winner) — experimental Updating Flags endpoint

This one is **not** under `environments/<key>/...` like the others — it's
under the `__future__` API version, and needs the feature's numeric id:

```
PATCH https://api.flagsmith.com/api/__future__/environments/<environment key>/features/<feature id>/
Authorization: Api-Key <master api key>
Content-Type: application/json

{ "environment_default": { "value": { "type": "string", "value": "short_form" } } }
```

The CLI's `flagsmith api` passthrough targets the normal `/api/v1/` host —
for this one endpoint, scripts in this skill call it directly with `curl`
and the CLI's own stored credentials (see `scripts/06_rollout_winner.sh`).
Flags cannot be updated this way while change requests are enabled on the
environment; if the PATCH is rejected for that reason, make the change
through the dashboard's change-request flow instead.

## Local/self-hosted CLI credentials

For a Docker-based local instance (see the repo-root `docs/HANDOFF_FOR_LOCAL_AGENT.md`
for the full setup), the CLI reads static credentials from a file rather
than `flagsmith login`:

```bash
echo 'export FLAGSMITH_API_URL=http://localhost:8000' >> flagsmith.env
echo 'export FLAGSMITH_API_KEY_localhost_8000=<master api key>' >> flagsmith.env
chmod 600 flagsmith.env
source flagsmith.env
flagsmith auth status
```

Never commit `flagsmith.env` — it's already in the repo's `.gitignore`.

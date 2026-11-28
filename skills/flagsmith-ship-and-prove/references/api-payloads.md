# API payload reference for flagsmith-ship-and-prove

Every shape below comes from the Flagsmith Experimentation and CLI docs as
of 2026-11-28, with corrections applied after running this skill's scripts
against a live Flagsmith Cloud project (see the repo-root
`docs/HANDOFF_FOR_LOCAL_AGENT.md` "Fixes made during the live run" section).
The CLI's `flagsmith api <path>` passes these straight
through with the CLI's own stored credentials, so you never need to touch
an API key by hand. On the CLI version used for that live run (v2.0.0),
`flagsmith api` passthrough paths need an explicit `api/v1/` prefix — every
path below already includes it; don't drop it when copying these.

## Metric — `POST api/v1/environments/<environment key>/experiment-metrics/`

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

## Experiment — `POST api/v1/environments/<environment key>/experiments/`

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
  under each entry's `id` in the response's `variants` array (NOT
  `multivariate_options` — that was this project's original guess at the
  field name; the live CLI response uses `variants`).
- The percentages in `multivariate_feature_state_values` must sum to less
  than 100 — whatever's left over goes to the control value.

## Start — `POST api/v1/environments/<environment key>/experiments/<id>/start/`

No body. Check the response's `status` is `"running"`.

## Results — refresh then read

```
POST api/v1/environments/<environment key>/experiments/<id>/results/refresh/   (no body; once every 5 minutes)
GET  api/v1/environments/<environment key>/experiments/<id>/results/
```

The GET response is nested deeper than you'd guess from the endpoint name.
`05_check_results.sh` reads it as:

```
.results.payload.metrics[0].variants        # {<variant key>: {n: <exposures>, sum: <conversions>}, ...}
.results.payload.metrics[0].inference       # {<variant key>: {chance_to_win: 0..1, lift: -1..+inf}, ...}
```

This shape was observed from one live run against Flagsmith Cloud and is
not (yet) cross-checked against Flagsmith's own API reference — if
`05_check_results.sh`'s jq query fails to parse a response, it falls back
to printing the raw JSON; paste that raw shape back into this file so the
next run doesn't have to rediscover it.

## Rollout (ship the winner) — experimental Updating Flags endpoint

This one is **not** under `environments/<key>/...` like the others — it's
under the `__future__` API version, and needs the feature's numeric id:

```
PATCH https://api.flagsmith.com/api/__future__/environments/<environment key>/features/<feature id>/
Authorization: Api-Key <master api key>
Content-Type: application/json

{ "environment_default": { "value": { "type": "string", "value": "short_form" } } }
```

The CLI's `flagsmith api` passthrough targets the normal `/api/v1/` path —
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

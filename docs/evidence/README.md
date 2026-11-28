# Evidence of the live run

The review of the previous package (see `REVIEW_FIXES_APPLIED.md`) correctly
noted that the live-run numbers were **asserted in prose but not backed by
any raw output**. This folder closes that gap: it contains the raw API
responses and a redacted terminal transcript captured from the live
Flagsmith Cloud project during this run.

None of these files contain a secret. The Development environment key and
the Master API key are **not** in this folder — the transcript's command
lines are redacted (`<DEV_ENV_KEY_REDACTED>`), and the JSON is Flagsmith's
own API response, which never echoes credentials.

## What each file shows

| File | What it proves |
|---|---|
| `warehouse_connections.json` | The Development environment has the managed Flagsmith warehouse connected (`status: created`), and — the key point — the **Flagsmith server itself** counted events: `total_events_received` and `last_event_received_at`. That number is produced by Flagsmith, not by this repo. || `experiment_1641.json` | The main experiment exists and is `status: running`, with `started_at` set, 100% rollout, and a 50% allocation on the `long_form` variant (`multivariate_feature_state_values`). |
| `experiment_1641_results.json` | The Bayesian results: control `short_form` n=201/sum=49, `long_form` n=199/sum=25, and `inference.long_form.chance_to_win ≈ 1.47e-05` with `lift ≈ -0.485`. These are the numbers quoted in the root README. |
| `features.json` | The multivariate flag `signup_form_variant` (control `short_form`, one keyed variant `long_form`) actually exists in the project. |
| `project.json` | The project (`signuplab`) the run targeted. |
| `agent_end_to_end_transcript.raw.txt` | A **fresh, complete** `plan → apply → start` run of the Python agent on a throwaway flag `evidence_demo_flag`, which created and started **experiment 1653** (`status: running`). This is the "raw terminal output from the apply/start run" the review asked for. |

## How to reproduce / verify

With the Flagsmith CLI (`@flagsmith/cli` v2+) configured with your own
Master API key:

```bash
# the warehouse's own event counter (a server-side number):
flagsmith api "api/v1/environments/<environment key>/warehouse-connections/" --json

# the experiment and its state:
flagsmith api "api/v1/environments/<environment key>/experiments/<id>/" --json

# the Bayesian results:
flagsmith api "api/v1/environments/<environment key>/experiments/<id>/results/" --json
```

The experiment IDs (`1641`, `1653`) belong to the Flagsmith Cloud account
used for this run. They are not reusable by anyone else — a new project will
assign new IDs — but the shapes above are exactly what those calls return.

## Honest limitations

- These are textual API responses and a terminal transcript. There is **no
  screenshot** in this folder (the environment that produced this run had no
  browser/desktop to capture one). If the submission form or judges expect a
  visual, capture a screenshot of experiment `1641`'s results page in the
  Flagsmith dashboard before submitting.
- `evidence_demo_flag` / experiment `1653` were created **only** to produce
  a clean transcript, then can be deleted; the real demo is `1641` on
  `signup_form_variant`.
- Simulated traffic is allowed by the hackathon rules ("You don't need real
  users: simulated traffic is fine"); the point of the evidence here is that
  the *pipeline* is real, not that the visitors were humans.

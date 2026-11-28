# Architecture

```
                 ┌─────────────────────────┐
                 │   Flagsmith (Cloud or    │
                 │   self-hosted + Docker)  │
                 │                          │
                 │  flag: signup_form_      │
                 │  variant (multivariate)  │
                 │  metric: signup_         │
                 │  completed               │
                 │  experiment + results    │
                 └───────────▲──────────────┘
         CLI (flagsmith api) │ │ Management API (requests)
          ┌──────────────────┘ └──────────────────┐
          │                                        │
┌─────────┴─────────────┐              ┌───────────┴─────────────┐
│ skills/flagsmith-ship- │              │ agent/flagsmith_         │
│ -and-prove (Track 04)  │              │ experiment_agent.py      │
│ shell scripts a coding │              │ (Track 02) standalone    │
│ agent runs in order    │              │ Python CLI: plan/apply/  │
│                        │              │ start/status/rollout     │
└────────────────────────┘              └───────────────────────── ┘
          │ creates / starts / reads the same experiment as ------┘
          ▼
┌────────────────────────────────────────────────────────────────┐
│ app/ — SignupLab (Track 01)                                     │
│  GET  /            -> flagsmith.getExperimentFlag(...)          │
│                        renders short_form or long_form           │
│  POST /api/signup  -> flagsmith.trackEvent('signup_completed')  │
└───────────────────────────▲──────────────────────────────────────┘
                             │ HTTP (simulated or real visitors)
                 ┌───────────┴────────────┐
                 │ traffic-simulator/      │
                 │ simulate_traffic.py     │
                 └─────────────────────────┘
```

**One experiment, three tracks.** The flag, metric and experiment created
by either the Agent Skill or the Python agent are the exact ones SignupLab
reads from and writes events to — there's no separate "demo-only" flag.
That's deliberate: a judge who only watches the Track 01 demo video still
sees Track 02/04's tooling at work in the Flagsmith dashboard, and vice
versa.

## Why two different tools do roughly the same job (agent/ vs skills/)

They're not duplicates — they target different judging criteria:

- `skills/flagsmith-ship-and-prove` is a **portable Agent Skill**, built on
  the **Flagsmith CLI**, matching Track 04's ask exactly (a coding-agent
  workflow via the CLI, submittable to the official skills repo).
- `agent/flagsmith_experiment_agent.py` is a **standalone tool**, built on
  the **Management API directly**, matching Track 02's ask (a reusable
  program, not tied to any one coding agent or its skill format, that could
  run unattended in CI once trusted).

Both share the same JSON payload shapes (see
`skills/flagsmith-ship-and-prove/references/api-payloads.md` and the
docstrings in `agent/flagsmith_experiment_agent.py`), so fixing a mistake in
one is a strong hint to check the other.

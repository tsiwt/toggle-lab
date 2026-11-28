# Toggle Lab — Flagsmith Experimentation, an AI agent, and a reusable Agent Skill

Built for **Toggle Wars: The Flagsmith Experimentation Hackathon** (WeMakeDevs, Nov 26–29 2026).

> **Status: end-to-end against a live Flagsmith Cloud project (Development environment).**
> The Python agent created the flag, metric and experiment on Flagsmith Cloud; the experiment is
> **running**; the app served real exposures and conversion events; and the results below are from
> the real run. What is **not** done yet is purely admin: recording the demo video, pushing to a
> public GitHub repo, and submitting. See [`docs/HANDOFF_FOR_LOCAL_AGENT.md`](docs/HANDOFF_FOR_LOCAL_AGENT.md)
> for those remaining steps.

## Live run results (Development environment)

Hypothesis: a 3-field signup form converts more visitors than the 6-field form. 400 simulated
visitors hit the running app; each got a real exposure from the running experiment and some
converted via `POST /api/signup` → `signup_completed`.

| Variant | Exposures | Conversions | Rate |
|---|---|---|---|
| `short_form` (control, 3 fields) | 201 | 49 | 24.4% |
| `long_form` (6 fields) | 199 | 25 | 12.6% |

Bayesian result from Flagsmith: `long_form` has a **≈0% chance to win** (lift −48.5%,
95% CI [−71.2%, −25.7%]), so the control `short_form` is the clear winner — consistent with
the hypothesis that a shorter form converts better. (Simulated traffic, as the rules allow.)

**Evidence, not just prose:** the raw API responses behind these numbers — the experiment
state, the Bayesian results, the flag, and Flagsmith's own server-side event counter
(`total_events_received`) — are in [`docs/evidence/`](docs/evidence/), together with a
redacted terminal transcript of a fresh `plan → apply → start` run. See
[`docs/evidence/README.md`](docs/evidence/README.md) for what each file proves.

## Tracks entered

- **Track 01 — Test Something Real**: [`app/`](app) is **SignupLab**, a tiny signup page that A/B
  tests a 3-field form against a 6-field form, instrumented with Flagsmith Experimentation.
- **Track 02 — AI Agents and Feature Flags**: [`agent/flagsmith_experiment_agent.py`](agent) is a
  standalone Python CLI that plans an experiment, shows the plan for human approval, creates it
  against the Flagsmith Management API, and later rolls out the winner — all from one tool.
- **Track 04 — Flagsmith Agent Skills**: [`skills/flagsmith-ship-and-prove/`](skills/flagsmith-ship-and-prove)
  is a portable [Agent Skill](https://agentskills.io/specification) that takes a coding agent through
  the same job end to end using the **Flagsmith CLI**, matching Track 04's "Prove it works" idea.

All three pieces share one experiment, so the same work doubles as a live demo for every track
it's entered in: the Skill (or the Python agent) sets up and runs the real experiment that
SignupLab serves.

## The hypothesis

> A 3-field signup form ("Quick signup": email + password) converts more visitors into completed
> signups than the 6-field form we ship today ("Full signup": name, email, company, role,
> password, confirm password).

- **Flag**: `signup_form_variant` — multivariate, control value `short_form`, one variant
  `long_form`, 50/50 split.
- **Metric**: `signup_completed` — occurrence, direction `up`.
- **Success event**: the `POST /api/signup` handler fires on the first screen after sign-up,
  which is the earliest "real" success event in this app — important since the hackathon only
  gives four days of data.

## How Flagsmith is a core part of this, not decoration

- The app's only reason to exist is to host a Flagsmith Experimentation test: no flag, no app.
- The Python agent and the Agent Skill both *only* do Flagsmith work — creating flags, metrics,
  experiments, reading results, rolling out winners — nothing generic.
- The Agent Skill is built directly on the Flagsmith CLI (`flagsmith feature create`,
  `flagsmith feature variant add`, `flagsmith api <path>`), the same tool Track 04 asks for.

## Repository layout

```
toggle-lab/
├── app/                        Track 01 demo: the SignupLab Express app
├── traffic-simulator/          Script that drives simulated visits + signups at the app
├── agent/                      Track 02: the standalone experiment-setup/rollout agent
├── skills/flagsmith-ship-and-prove/   Track 04: the portable Agent Skill
└── docs/                       Demo script, handoff notes, submission checklist
```

## Quick start

```bash
# 1. App
cd app && cp .env.example .env   # fill in FLAGSMITH_ENVIRONMENT_KEY
npm install
npm test                        # pure logic tests, no network needed
npm start                       # http://localhost:3000

# 2. Set up the experiment (pick ONE of these two — they do the same job)
cd ../skills/flagsmith-ship-and-prove && ./scripts/01_preflight.sh
# ...or...
cd ../../agent && pip install -r requirements.txt && python flagsmith_experiment_agent.py plan --help

# 3. Generate traffic so results show up fast
cd ../traffic-simulator && pip install -r requirements.txt
python simulate_traffic.py --base-url http://localhost:3000 --num-users 600
```

Full, step-by-step instructions (including getting a Flagsmith account/instance, running the
skill or the agent against it, and recording the demo video) are in
[`docs/HANDOFF_FOR_LOCAL_AGENT.md`](docs/HANDOFF_FOR_LOCAL_AGENT.md).

## What's verified vs. what isn't

| Piece | Written | Logic unit-tested (no network) | Run against a real Flagsmith instance |
|---|---|---|---|
| SignupLab app (forms, session, routing) | ✅ | ✅ 10/10 (`app/test/`) | ✅ served 50/50 live variants; recorded exposures + conversions |
| Traffic simulator | ✅ | partial (sampling logic) | ✅ 400 users → 201/199 exposures, 74 conversions |
| Python agent (`agent/`) | ✅ | ✅ 13/13 (`agent/tests/`) | ✅ created flag + metric + experiment 1641 and started it |
| Agent Skill (`skills/`) | ✅ | syntax-checked (`bash -n`) | ✅ preflight/create-flag/create-experiment/check-results verified live |
| Demo video | 📝 script only, see `docs/DEMO_SCRIPT.md` | — | ⬜ not recorded (last remaining step) |

## License

MIT — see [`LICENSE`](LICENSE). Build it, remix it, ship it.

## Team

_Fill in team name and members here before submitting — see rules.txt #2._

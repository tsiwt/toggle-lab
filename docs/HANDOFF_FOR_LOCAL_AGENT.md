# Handoff to whoever finishes this submission (human or coding agent)

This project was drafted by an AI assistant (AWS Quick) with **no access to
a live Flagsmith account, no Docker, no browser, and no microphone/camera**.
Everything that needed those has been left for you, with the exact steps
below. Read `README.md` first for what this project is; this file is the
checklist to actually finish and submit it.

**Deadline: the hackathon ends Nov 29 2026, 22:30 in Asia/Shanghai time
(the same as the time zone this was written in) — check the live countdown
at https://www.wemakedevs.org/hackathons/flagsmith before you start, in case
the schedule changed.** Budget your time backwards from that.

## 0. What's already done, and what definitely still needs you

Done and verified (see each folder's README for what "verified" means —
mostly: pure logic unit-tested with no network):
- `app/` — the SignupLab Express app, with passing `node:test` logic tests.
- `agent/` — the Python experiment-setup/rollout CLI, with passing pytest
  payload-builder tests.
- `traffic-simulator/` — the simulated-visitor script.
- `skills/flagsmith-ship-and-prove/` — the Track 04 Agent Skill and its
  scripts.
- All the docs you're reading now.

Not done, because they need things this assistant doesn't have:
1. A real Flagsmith project/environment.
2. Running `npm install` and actually starting the Node app.
3. Running the skill's scripts or the Python agent against a live Flagsmith
   project (their *logic* is tested; their *network calls* are not).
4. Generating real/simulated traffic against the running app.
5. Recording the demo video.
6. Filling in README placeholders (team name, GitHub URL, final numbers)
   and pushing to a public GitHub repo.
7. Submitting on wemakedevs.org before the deadline.

## 1. Get a Flagsmith project (10–15 minutes)

Pick ONE:

**Option A — Flagsmith Cloud (fastest, recommended given the time left).**
Sign up free at https://app.flagsmith.com, create a project, and use its
Development environment. Grab:
- The environment's **client-side environment key** (Environment Settings →
  SDK Keys) → goes in `app/.env` as `FLAGSMITH_ENVIRONMENT_KEY`.
- A **Master API Key** for the organisation (Organisation Settings → API
  Keys → create one) → used as `FLAGSMITH_API_KEY` by `agent/` and by the
  CLI's static-credentials mode.
- Confirm Experimentation is available on your plan/trial and that the
  environment has a connected data warehouse (Flagsmith Cloud gives you a
  managed one — follow its setup prompt if asked).

**Option B — self-hosted, local, via Docker.** Paste this prompt (copied
from https://docs.flagsmith.com/getting-started/run-locally-with-a-coding-agent,
fetched 2026-11-28) into Claude Code or any coding agent that can run shell
commands, in an empty directory:

> Set up a local Flagsmith instance with experimentation for me, using
> Docker. Work step by step. After each step, verify that it worked. If
> something fails, stop and show me the exact error; don't guess or work
> around it.
> 1. Prerequisites. Check that Docker is running (`docker info`) and Docker
>    Compose v2 is available (`docker compose version`), and that ports
>    8000 and 8001 are free. If anything is missing or a port is taken,
>    tell me how to fix it and stop. Never stop or kill anything that is
>    already running.
> 2. Start Flagsmith. In a new `flagsmith` directory, download
>    https://raw.githubusercontent.com/Flagsmith/flagsmith/main/docker-compose.yml
>    and run `docker compose up -d`. Wait until
>    http://localhost:8000/health/liveness/ returns 200 and
>    `docker compose ps -a` shows the one-off `migrate-db` service exited
>    with code 0.
> 3. Create the admin account via the API (`POST /api/v1/auth/users/` with
>    `superuser: true`, or log in if one already exists), then an
>    organisation, a project, and Development/Production environments.
> 4. Connect each environment to the Flagsmith database with
>    `POST /api/v1/environments/<environment key>/warehouse-connections/`
>    and `{"warehouse_type": "postgres", "config": {"source": "flagsmith_database"}}`.
> 5. Install the Flagsmith CLI (v2+) and authenticate it with an
>    organisation API key you create via
>    `POST /api/v1/organisations/<id>/master-api-keys/`, writing
>    `flagsmith/flagsmith.env` with `FLAGSMITH_API_URL` and
>    `FLAGSMITH_API_KEY_localhost_8000`, permissions 600.
> 6. Finish with a summary: dashboard URL, login, environment keys, the
>    events URL (http://localhost:8000/api/), and how to stop
>    (`docker compose down`) or wipe (`docker compose down -v`) it.

Either way, write down: the environment's client-side key, a Master API
Key, and (self-hosted only) the API base URL.

## 2. Wire up and smoke-test the app

```bash
cd app
cp .env.example .env     # fill in FLAGSMITH_ENVIRONMENT_KEY (and, if self-hosted,
                          # FLAGSMITH_API_URL / FLAGSMITH_EVENTS_URL)
npm install
npm test                 # should pass with zero network access
npm start                 # http://localhost:3000
```

Open http://localhost:3000 in a browser. Without an experiment running yet,
you should see the control form (`short_form`, 2 fields) — that's correct;
it means the fallback logic is working. Check `curl -I http://localhost:3000`
for the `X-Signuplab-Variant` header.

## 3. Create and start the experiment — pick ONE path

**Path A — the Agent Skill (exercises the Track 04 deliverable):**

```bash
cd skills/flagsmith-ship-and-prove
./scripts/01_preflight.sh <environment-key>
./scripts/02_create_flag.sh signup_form_variant short_form long_form:long_form
./scripts/03_create_metric_and_experiment.sh <environment-key> signup_form_variant \
  "Signup completed" signup_completed \
  "A 3-field signup form converts more visitors than our 6-field form." \
  short_form long_form:50
# review the printed summary, THEN:
./scripts/04_start_experiment.sh <environment-key> <experiment-id> --yes
```

**Path B — the Python agent (exercises the Track 02 deliverable):**

```bash
cd agent
pip install -r requirements.txt
pytest   # should already pass
export FLAGSMITH_API_KEY=<master api key>
export FLAGSMITH_API_URL=https://api.flagsmith.com/api/v1/   # or your self-hosted URL
python flagsmith_experiment_agent.py plan \
  --flag signup_form_variant --control-value short_form \
  --variant long_form:long_form \
  --metric-name "Signup completed" --event signup_completed \
  --hypothesis "A 3-field signup form converts more visitors than our 6-field form." \
  --environment-key <environment-key>
# review .flagsmith-experiment-plan.json, THEN:
python flagsmith_experiment_agent.py apply --yes
python flagsmith_experiment_agent.py start --environment-key <environment-key> --experiment-id <id> --yes
```

You can honestly do both (one after the other, on two different flags, e.g.
`signup_form_variant` and `signup_form_variant_v2`) if you want the demo
video to show both tools working — just don't run both on the same flag
name at the same time.

**If anything in either path errors**, that's expected the first time — the
network-calling code paths were written against the docs but never run
against a live instance. Read the error, fix the script/agent (the logic
and the JSON shapes are what's most likely to need a small tweak), and keep
going. Cross-check against
`skills/flagsmith-ship-and-prove/references/api-payloads.md` and the
official "Set Up an Experiment with a Coding Agent" prompt at
https://docs.flagsmith.com/experimentation/set-up-with-a-coding-agent if a
payload is rejected.

## 4. Generate traffic and read results

```bash
cd traffic-simulator
pip install -r requirements.txt
python simulate_traffic.py --base-url http://localhost:3000 --num-users 5   # smoke test first
python simulate_traffic.py --base-url http://localhost:3000 --num-users 600 --seed 7
```

Wait a minute, then:

```bash
# Skill path:
./skills/flagsmith-ship-and-prove/scripts/05_check_results.sh <environment-key> <experiment-id>
# or agent path:
python agent/flagsmith_experiment_agent.py status --environment-key <environment-key> --experiment-id <id>
```

Also open the experiment in the Flagsmith dashboard
(`https://app.flagsmith.com/project/<id>/environment/<key>/experiments/<id>`
or the `http://localhost:8000` equivalent) — you'll want a screenshot of
this for the demo video and the README.

## 5. Ship the winner (optional but a nice finish for the video)

```bash
export FLAGSMITH_API_URL=https://api.flagsmith.com       # NOTE: no /api/v1 suffix for this one
export FLAGSMITH_API_KEY=<master api key>
./skills/flagsmith-ship-and-prove/scripts/06_rollout_winner.sh <environment-key> <feature-id> short_form --yes
# or: python agent/flagsmith_experiment_agent.py rollout --environment-key <key> --feature-id <id> --winning-value short_form --yes
```

## 6. Record the demo video

Follow `docs/DEMO_SCRIPT.md`. Any screen recorder works (OBS, QuickTime,
Loom). Keep it to 2–3 minutes. Upload to YouTube (unlisted is fine) or
attach the file per the submission form's instructions, then put the link
in the root `README.md`.

## 7. Finish the README and push to GitHub

- Fill in the "Team" section and the video link in the root `README.md`.
- Replace the "What's verified vs. what isn't" table once you've actually
  run things — move rows from "not done" to "done."
- `git init && git add -A && git commit -m "Toggle Lab submission"`
- Create a **public** GitHub repo (rule #8 requires one) and push.
- Double check the README has setup steps and explains the Flagsmith usage
  (it does, but re-read it once you've made changes).

## 8. Submit

Go to https://www.wemakedevs.org/hackathons/flagsmith, submit your GitHub
repo URL + demo video link, and select the tracks you're entering — this
project is built to qualify for **Track 01, Track 02, and Track 04** (see
`docs/SUBMISSION_CHECKLIST.md` for the rule-by-rule check). Submit before
the deadline — late submissions aren't accepted (rule #3).

## If you're short on time

In order of what to cut:
1. Skip rolling out the winner (step 5) — nice to have, not required.
2. Only run ONE of the two paths in step 3 (skill OR agent) end-to-end, and
   just mention the other exists in the video/README without demoing it.
3. Use `--num-users 150` instead of 600 in step 4 — fewer exposures still
   produce a result, just a noisier one.
4. Keep the demo video to 90 seconds instead of 2–3 minutes: problem (10s),
   app + both variants (20s), the tool creating the experiment (30s), the
   results in the dashboard (20s), done.

Do **not** cut: a public GitHub repo, a README that explains the Flagsmith
usage, and submitting before the deadline — those are the three rules that
disqualify an entry outright if missed (rules #3 and #8).

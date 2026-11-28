# Traffic simulator

Drives simulated visitors at the running SignupLab app (`../app`) so the
experiment accumulates exposures and conversions in minutes instead of over
four real days. This is explicitly allowed by the hackathon brief for Track 01:
"You don't need real users: simulated traffic is fine."

It calls the app over HTTP, not Flagsmith directly, so every event still goes
through the real SDK code path in `app/server.js`.

## Run it

```bash
pip install -r requirements.txt
# with the app already running (see ../app/README.md) and the experiment started:
python simulate_traffic.py --base-url http://localhost:3000 --num-users 600
```

`--rate-short-form` / `--rate-long-form` set the simulated conversion rate for
each variant (defaults: 18% vs 12%) so the demo has an explainable, visible
effect size rather than pure noise. Pass `--seed` for a reproducible run.

## What's tested, what isn't

`decide_conversion` and `build_signup_payload` are pure functions with no
network calls; see `../agent/tests/` for the pattern used to test Flagsmith
payload builders the same way — this script's own sampling logic can be
tested identically, but hasn't shipped with a dedicated test file since it
has no Flagsmith-specific payload shape to get wrong. The HTTP round-trips
themselves need the real app running and were not exercised while this was
written (no local Node/Flagsmith environment available) — smoke-test them
first with `--num-users 5` before a long run.

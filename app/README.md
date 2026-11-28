# SignupLab (Track 01 demo app)

A deliberately tiny Express app whose only job is to host one real Flagsmith
Experimentation test: does a 3-field signup form out-convert the 6-field
form we "already shipped"?

## Run it

```bash
cp .env.example .env     # then fill in FLAGSMITH_ENVIRONMENT_KEY
npm install
npm test                 # logic tests only, no network / no Flagsmith needed
npm start                # http://localhost:3000
```

Without a `FLAGSMITH_ENVIRONMENT_KEY`, the app still starts — it just serves
the control (`short_form`) variant to everyone and logs a warning, so you can
sanity-check the UI before Flagsmith is wired up.

## How the experiment is wired in

- `GET /` resolves the flag `signup_form_variant` for the visitor's session
  id (a cookie, minted on first visit — see `lib/session.js`) with
  `flagsmith.getExperimentFlag(...)`, which evaluates the flag **and**
  records the exposure in one call, matching the "call it where the user
  actually sees the variant" rule in the Flagsmith docs.
- `POST /api/signup` fires the `signup_completed` conversion event once the
  form is submitted. The event name must match the metric's configured
  event name exactly.
- On any Flagsmith error (missing key, network hiccup, flag not found yet)
  the app falls back to the control form instead of failing — see
  `resolveSignupVariant` in `server.js`.

## Files

```
app/
├── server.js               Express app / routes
├── lib/
│   ├── flagsmithClient.js  SDK init (no-ops gracefully if unconfigured)
│   ├── variants.js         The two form variants as data + HTML renderer
│   ├── session.js          Minimal cookie parsing / session id helper
│   └── pageShell.js        Shared HTML wrapper
└── test/                   node:test files — run with `npm test`
```

## What's not done yet

- Never run against a live Flagsmith environment (no credentials available
  while this was written) — see the repo-root `docs/HANDOFF_FOR_LOCAL_AGENT.md`.
- No persistence: signups are only logged to stdout. Fine for a 4-day
  hackathon experiment; swap in a real datastore if you keep building this.

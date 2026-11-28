'use strict';

const express = require('express');
const { flagsmith, initError, closeFlagsmith } = require('./lib/flagsmithClient');
const { getOrCreateSessionId } = require('./lib/session');
const { renderSignupForm, DEFAULT_VARIANT } = require('./lib/variants');
const { pageShell } = require('./lib/pageShell');

const PORT = process.env.PORT || 3000;
const FLAG_NAME = process.env.FLAGSMITH_SIGNUP_FLAG || 'signup_form_variant';
const EXPOSE_VARIANT_HEADER = process.env.EXPOSE_VARIANT_HEADER === 'true';

if (initError) {
  // Not fatal: the app still runs and serves the control form for everyone,
  // which keeps `npm start` useful even before Flagsmith is wired up.
  console.warn(`[SignupLab] Flagsmith not fully configured: ${initError.message}`);
  console.warn('[SignupLab] Falling back to the control signup form for every visitor.');
}

const app = express();
app.use(express.urlencoded({ extended: true }));
app.use(express.json());

/**
 * Resolves which variant this session should see AND records the exposure
 * in the same call (getExperimentFlag), which is correct here because the
 * value is used immediately to render what the visitor actually sees — see
 * https://docs.flagsmith.com/experimentation/run-an-experiment#record-exposures
 */
async function resolveSignupVariant(sessionId) {
  if (!flagsmith) return DEFAULT_VARIANT;
  try {
    const flag = await flagsmith.getExperimentFlag(FLAG_NAME, sessionId);
    return flag && flag.value ? flag.value : DEFAULT_VARIANT;
  } catch (err) {
    console.warn(`[SignupLab] Could not resolve "${FLAG_NAME}": ${err.message}`);
    return DEFAULT_VARIANT;
  }
}

app.get('/', async (req, res) => {
  const sessionId = getOrCreateSessionId(req, res);
  const variant = await resolveSignupVariant(sessionId);
  if (EXPOSE_VARIANT_HEADER) res.setHeader('X-Signuplab-Variant', variant);
  res.setHeader('Content-Type', 'text/html');
  res.end(
    pageShell({
      title: 'SignupLab',
      body: `<span class="tag">SignupLab</span>
      <h1>Create your account</h1>
      <p>Join SignupLab to get started — it takes less than a minute.</p>
      ${renderSignupForm(variant)}`,
    })
  );
});

app.post('/api/signup', async (req, res) => {
  const sessionId = getOrCreateSessionId(req, res);
  const { variant, ...fields } = req.body || {};

  if (!fields.email || !fields.password) {
    res.statusCode = 400;
    res.end('Missing required fields.');
    return;
  }

  // This is the success event: the earliest point at which a visit becomes
  // a signup. The event name must match the metric's "event" field exactly
  // (case-sensitive) — see skills/flagsmith-ship-and-prove/references/api-payloads.md.
  if (flagsmith) {
    try {
      await flagsmith.trackEvent('signup_completed', { identifier: sessionId, value: 1 });
    } catch (err) {
      console.warn(`[SignupLab] Could not track signup_completed: ${err.message}`);
    }
  }

  console.log(`[SignupLab] signup completed — session=${sessionId} variant=${variant || 'unknown'}`);
  res.setHeader('Content-Type', 'text/html');
  res.end(
    pageShell({
      title: 'Welcome',
      body: `<span class="tag">Signed up</span>
      <h1>You're in 🎉</h1>
      <p>Variant served: <strong>${variant || 'unknown'}</strong></p>`,
    })
  );
});

app.get('/healthz', (req, res) => {
  res.json({ ok: true, flagsmithConfigured: Boolean(flagsmith) });
});

const server = app.listen(PORT, () => {
  console.log(`[SignupLab] listening on http://localhost:${PORT}`);
});

async function shutdown() {
  console.log('[SignupLab] shutting down, flushing buffered Flagsmith events...');
  await closeFlagsmith();
  server.close(() => process.exit(0));
}

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);

module.exports = app;

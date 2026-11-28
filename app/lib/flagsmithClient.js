'use strict';

/**
 * Thin wrapper around the Flagsmith Node.js SDK. Lives in its own module so
 * server.js never has to know whether Flagsmith is actually configured —
 * if FLAGSMITH_ENVIRONMENT_KEY is missing, `flagsmith` stays null and the
 * rest of the app degrades to serving the control variant for everyone
 * (see resolveSignupVariant's catch block in server.js).
 *
 * Reference: https://docs.flagsmith.com/experimentation/run-an-experiment
 * (Node.js tab) — fetched 2026-11-28 for this project.
 */

require('dotenv').config();
const { Flagsmith } = require('@flagsmith/nodejs');

const environmentKey = process.env.FLAGSMITH_ENVIRONMENT_KEY;

let flagsmith = null;
let initError = null;

if (environmentKey) {
  try {
    const selfHosted = Boolean(process.env.FLAGSMITH_API_URL);
    flagsmith = new Flagsmith({
      environmentKey,
      enableEvents: true,
      ...(selfHosted
        ? {
            apiUrl: process.env.FLAGSMITH_API_URL,
            eventProcessorConfig: {
              eventsApiUrl: process.env.FLAGSMITH_EVENTS_URL || process.env.FLAGSMITH_API_URL,
            },
          }
        : {}),
    });
  } catch (err) {
    initError = err;
  }
} else {
  initError = new Error('FLAGSMITH_ENVIRONMENT_KEY is not set. Copy app/.env.example to app/.env and fill it in.');
}

async function closeFlagsmith() {
  if (flagsmith && typeof flagsmith.close === 'function') {
    await flagsmith.close();
  }
}

module.exports = { flagsmith, initError, closeFlagsmith };

'use strict';

/**
 * record_browser_demo.js — automates the browser-visible beats of the Toggle
 * Lab demo video with Playwright, so the two variants and the Flagsmith
 * dashboard get recorded deterministically and reproducibly, instead of
 * relying on manual clicking and hoping the right variant shows up.
 *
 * STATUS: written and syntax/logic-checked in a sandbox with no browser,
 * display, or Flagsmith credentials. The pure cookie-parsing logic
 * (extractSessionCookie) has been unit-tested (see tests/test_stitch_logic.py
 * for the equivalent Python-side tests on this repo's other pure logic).
 * The Playwright-driving code itself has NOT been run end-to-end — run it
 * on a machine that has the SignupLab app (../app) running with a live,
 * started Flagsmith experiment. See ../docs/HANDOFF_FOR_LOCAL_AGENT.md.
 *
 * Prerequisites (on the recording machine, not in this chat):
 *   npm install          (installs playwright, see package.json)
 *   npx playwright install chromium
 *   The app running at http://localhost:3000 with EXPOSE_VARIANT_HEADER=true
 *   (see app/.env.example) — this script reads that header to confirm which
 *   variant a session got, the same way the traffic simulator does.
 *
 * Usage:
 *   node record_browser_demo.js --dashboard-url "https://app.flagsmith.com/project/<id>/environment/<key>/experiments/<id>"
 *   node record_browser_demo.js --base-url http://localhost:3000 --dashboard-url "..."
 *
 * Output: demo-recorder/output/01_the_problem.webm, 02_variant_short_form.webm,
 * 03_variant_long_form.webm, 04_flagsmith_dashboard.webm — Playwright's own
 * per-context video recording, so these capture ONLY the browser viewport,
 * not the whole desktop or any terminal window. Pair this with
 * record_terminal_demo.sh/.ps1 for the terminal beats, then run
 * stitch_video.py to combine everything.
 */

const { chromium, request } = require('playwright');
const fs = require('fs');
const path = require('path');

const OUTPUT_DIR = path.join(__dirname, 'output');

function getArg(name, fallback) {
  const idx = process.argv.indexOf(`--${name}`);
  return idx !== -1 && process.argv[idx + 1] ? process.argv[idx + 1] : fallback;
}

/**
 * Parses the signuplab_sid value out of a raw Set-Cookie header string.
 * Pure string logic, deliberately separated from any network call so it
 * can be unit-tested without Playwright or a running server.
 */
function extractSessionCookie(setCookieHeader) {
  if (!setCookieHeader) return null;
  const match = /signuplab_sid=([^;]+)/.exec(setCookieHeader);
  return match ? match[1] : null;
}

/**
 * Keeps requesting fresh sessions (via a lightweight API request context,
 * no browser page needed) until one lands on targetVariant, returning the
 * session cookie value so the caller can pin a real recorded browser
 * context to that exact session — this avoids any visible "reload until it
 * works" flicker in the final video, because the retry loop never touches
 * a page that gets recorded.
 */
async function findSessionCookieForVariant(baseUrl, targetVariant, maxAttempts) {
  const ctx = await request.newContext();
  try {
    for (let attempt = 0; attempt < maxAttempts; attempt += 1) {
      const res = await ctx.get(baseUrl);
      const variant = res.headers()['x-signuplab-variant'];
      const cookie = extractSessionCookie(res.headers()['set-cookie']);
      if (variant === targetVariant && cookie) {
        return cookie;
      }
    }
    return null;
  } finally {
    await ctx.dispose();
  }
}

async function recordBeat(browser, baseUrlHostname, { name, sessionCookie, run }) {
  const context = await browser.newContext({
    recordVideo: { dir: OUTPUT_DIR, size: { width: 1280, height: 800 } },
  });
  if (sessionCookie) {
    await context.addCookies([
      { name: 'signuplab_sid', value: sessionCookie, domain: baseUrlHostname, path: '/' },
    ]);
  }
  const page = await context.newPage();
  try {
    await run(page);
  } finally {
    await context.close(); // Playwright only flushes the video file on context close.
  }
  const video = page.video();
  if (!video) return null;
  const tmpPath = await video.path();
  const finalPath = path.join(OUTPUT_DIR, `${name}.webm`);
  fs.renameSync(tmpPath, finalPath);
  return finalPath;
}

async function fillAndSubmitSignup(page) {
  // Works for both variants: only fills fields that actually exist on the
  // rendered form (short_form has 2 fields, long_form has 6), so one
  // function handles both without branching on which variant loaded.
  const fieldValues = {
    full_name: 'Demo User',
    email: `demo-${Date.now()}@example.com`,
    company: 'Acme Inc',
    role: 'Engineer',
    password: 'DemoPass123!',
    confirm_password: 'DemoPass123!',
  };
  for (const [field, value] of Object.entries(fieldValues)) {
    const input = page.locator(`input[name="${field}"]`);
    if ((await input.count()) > 0) {
      await input.fill(value);
    }
  }
  await page.waitForTimeout(800); // let the viewer actually see the filled form
  await page.click('button[type="submit"]');
  await page.waitForLoadState('networkidle');
  await page.waitForTimeout(1500); // hold on the "You're in" confirmation
}

async function main() {
  const baseUrl = getArg('base-url', 'http://localhost:3000');
  const dashboardUrl = getArg('dashboard-url', '');
  const maxAttempts = Number(getArg('max-attempts', '30'));
  const channel = getArg('channel', process.env.PLAYWRIGHT_CHANNEL || '');
  const hostname = new URL(baseUrl).hostname;

  fs.mkdirSync(OUTPUT_DIR, { recursive: true });
  // `channel` lets the recorder reuse an already-installed Chrome/Edge
  // (e.g. --channel chrome) when `playwright install chromium` can't fetch
  // the bundled build, which is common behind a restrictive network.
  const browser = await chromium.launch(channel ? { channel } : {});
  const clips = [];

  try {
    // Beat 1 — "the problem": the long form, held on screen so the viewer
    // can see today's six-field form before anything changes.
    const longFormCookie = await findSessionCookieForVariant(baseUrl, 'long_form', maxAttempts);
    if (!longFormCookie) {
      console.warn('Could not find a long_form session within', maxAttempts, 'attempts.');
      console.warn('Check EXPOSE_VARIANT_HEADER=true in app/.env and that the experiment is running.');
    }
    clips.push(await recordBeat(browser, hostname, {
      name: '01_the_problem',
      sessionCookie: longFormCookie,
      run: async (page) => {
        await page.goto(baseUrl, { waitUntil: 'networkidle' });
        await page.waitForTimeout(2500);
      },
    }));

    // Beat 2 — the short form variant, filled in and submitted.
    const shortFormCookie = await findSessionCookieForVariant(baseUrl, 'short_form', maxAttempts);
    clips.push(await recordBeat(browser, hostname, {
      name: '02_variant_short_form',
      sessionCookie: shortFormCookie,
      run: async (page) => {
        await page.goto(baseUrl, { waitUntil: 'networkidle' });
        await page.waitForTimeout(1000);
        await fillAndSubmitSignup(page);
      },
    }));

    // Beat 3 — the long form variant, filled in and submitted.
    const longFormCookie2 = await findSessionCookieForVariant(baseUrl, 'long_form', maxAttempts);
    clips.push(await recordBeat(browser, hostname, {
      name: '03_variant_long_form',
      sessionCookie: longFormCookie2,
      run: async (page) => {
        await page.goto(baseUrl, { waitUntil: 'networkidle' });
        await page.waitForTimeout(1000);
        await fillAndSubmitSignup(page);
      },
    }));

    // Beat 4 — the Flagsmith dashboard, if a URL was given.
    if (dashboardUrl) {
      clips.push(await recordBeat(browser, hostname, {
        name: '04_flagsmith_dashboard',
        sessionCookie: null,
        run: async (page) => {
          await page.goto(dashboardUrl, { waitUntil: 'networkidle' });
          await page.waitForTimeout(4000); // give the viewer time to read the results
        },
      }));
    } else {
      console.warn('No --dashboard-url given — skipping the Flagsmith results beat.');
    }
  } finally {
    await browser.close();
  }

  console.log('\nRecorded beats:');
  clips.filter(Boolean).forEach((p) => console.log(`  ${p}`));
  console.log('\nNext: run record_terminal_demo.sh (or .ps1) for the CLI beats,');
  console.log('then stitch_video.py to combine everything into one video.');
}

main().catch((err) => {
  console.error('record_browser_demo.js failed:', err);
  process.exitCode = 1;
});

module.exports = { extractSessionCookie };

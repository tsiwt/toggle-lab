'use strict';

const crypto = require('crypto');

const COOKIE_NAME = 'signuplab_sid';

/**
 * Minimal, dependency-free cookie parser — just enough for this app's one
 * cookie. Deliberately not a general-purpose cookie library.
 */
function parseCookies(header) {
  const out = {};
  if (!header) return out;
  header.split(';').forEach((pair) => {
    const idx = pair.indexOf('=');
    if (idx === -1) return;
    const key = pair.slice(0, idx).trim();
    const value = pair.slice(idx + 1).trim();
    if (key) out[key] = decodeURIComponent(value);
  });
  return out;
}

/**
 * Flagsmith's exposures and conversions are joined by identity, so the same
 * session id must be used for both the flag lookup and the signup event.
 * This reads it from the request's cookie if present, otherwise mints one
 * and sets it on the response for next time.
 */
function getOrCreateSessionId(req, res) {
  const cookies = parseCookies(req.headers.cookie);
  let sid = cookies[COOKIE_NAME];
  if (!sid) {
    sid = crypto.randomUUID();
    res.setHeader(
      'Set-Cookie',
      `${COOKIE_NAME}=${sid}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000`
    );
  }
  return sid;
}

module.exports = { COOKIE_NAME, parseCookies, getOrCreateSessionId };

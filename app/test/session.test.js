'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { parseCookies, COOKIE_NAME } = require('../lib/session');

test('parseCookies reads multiple cookies from one header', () => {
  const cookies = parseCookies(`a=1; b=2; ${COOKIE_NAME}=abc-123`);
  assert.equal(cookies[COOKIE_NAME], 'abc-123');
  assert.equal(cookies.a, '1');
  assert.equal(cookies.b, '2');
});

test('parseCookies handles a missing header without throwing', () => {
  assert.deepEqual(parseCookies(undefined), {});
});

test('parseCookies handles an empty header', () => {
  assert.deepEqual(parseCookies(''), {});
});

test('parseCookies url-decodes values', () => {
  const cookies = parseCookies(`${COOKIE_NAME}=abc%20123`);
  assert.equal(cookies[COOKIE_NAME], 'abc 123');
});

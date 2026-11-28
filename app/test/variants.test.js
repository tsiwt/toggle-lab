'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const { renderSignupForm, resolveVariant, DEFAULT_VARIANT } = require('../lib/variants');

test('resolveVariant falls back to the default for unknown keys', () => {
  assert.equal(resolveVariant('nonsense').key, DEFAULT_VARIANT);
});

test('resolveVariant returns the requested variant when it exists', () => {
  assert.equal(resolveVariant('long_form').key, 'long_form');
});

test('short_form renders exactly 2 fields (email, password)', () => {
  const html = renderSignupForm('short_form');
  const matches = html.match(/<input name=/g) || [];
  assert.equal(matches.length, 2);
  assert.match(html, /name="email"/);
  assert.match(html, /name="password"/);
});

test('long_form renders exactly 6 fields', () => {
  const html = renderSignupForm('long_form');
  const matches = html.match(/<input name=/g) || [];
  assert.equal(matches.length, 6);
});

test('rendered form tags itself with the resolved variant key', () => {
  const html = renderSignupForm('long_form');
  assert.match(html, /value="long_form"/);
});

test('an unknown variant still renders the control form, never an empty one', () => {
  const html = renderSignupForm('does-not-exist');
  const matches = html.match(/<input name=/g) || [];
  assert.equal(matches.length, 2); // same as short_form
});

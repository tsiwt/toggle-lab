'use strict';

/**
 * The two signup-form variants under test. `short_form` is the flag's
 * control value; `long_form` is the one multivariate variation.
 *
 * Keeping this list of fields (rather than hand-written HTML per variant)
 * is what makes the variants testable as pure data in app/test/variants.test.js.
 */
const VARIANTS = {
  short_form: {
    key: 'short_form',
    label: 'Quick signup',
    fields: ['email', 'password'],
  },
  long_form: {
    key: 'long_form',
    label: 'Full signup',
    fields: ['full_name', 'email', 'company', 'role', 'password', 'confirm_password'],
  },
};

const DEFAULT_VARIANT = 'short_form';

/**
 * Falls back to the control value for any value Flagsmith didn't resolve to
 * a known variant key (missing flag, network error, new/removed variant,
 * etc.) so a Flagsmith hiccup degrades to "show the current form", never a
 * crash or a blank page.
 */
function resolveVariant(rawValue) {
  if (rawValue && VARIANTS[rawValue]) return VARIANTS[rawValue];
  return VARIANTS[DEFAULT_VARIANT];
}

function titleCase(field) {
  return field.replace(/_/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase());
}

function inputTypeFor(field) {
  if (field.includes('password')) return 'password';
  if (field === 'email') return 'email';
  return 'text';
}

function renderSignupForm(variantKey) {
  const variant = resolveVariant(variantKey);
  const fieldHtml = variant.fields
    .map(
      (field) =>
        `<label>${titleCase(field)}<input name="${field}" type="${inputTypeFor(field)}" required /></label>`
    )
    .join('\n    ');
  return `<form method="POST" action="/api/signup" id="signup-form">
    <input type="hidden" name="variant" value="${variant.key}" />
    ${fieldHtml}
    <button type="submit">Sign up</button>
  </form>`;
}

module.exports = { VARIANTS, DEFAULT_VARIANT, resolveVariant, renderSignupForm };

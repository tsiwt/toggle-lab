#!/usr/bin/env python3
"""Simulate visitors hitting SignupLab so an experiment has enough exposures
and conversions to show a result within minutes instead of days.

The hackathon's own tip says this is fine: "You don't need real users:
simulated traffic is fine." This script talks to the *real* running app
(not to Flagsmith directly), so every exposure and conversion event still
goes through the actual SDK call path in app/server.js — it just supplies
the visitors.

Usage:
    python simulate_traffic.py --base-url http://localhost:3000 --num-users 600

Each simulated user:
  1. GETs "/" with a fresh cookie jar, so the app mints a new session id and
     Flagsmith buckets it into a variant.
  2. Reads which variant was served from the X-Signuplab-Variant response
     header (only present when the app's EXPOSE_VARIANT_HEADER=true).
  3. "Converts" (POSTs /api/signup) with a probability that depends on the
     variant it saw — see --rate-short-form / --rate-long-form — so the
     simulated data has a believable, explainable effect size instead of
     being pure noise.

This never talks to Flagsmith's API directly and has no network access of
its own at write time, so its *sampling logic* (who converts) is unit-tested
in this repo's test suite without needing a server at all; the HTTP calls
themselves can only be exercised against a running app.
"""
import argparse
import random
import sys
import time
import uuid

try:
    import requests
except ImportError:  # pragma: no cover - surfaced to the operator, not a test path
    print("This script needs the 'requests' package: pip install -r requirements.txt", file=sys.stderr)
    raise


def decide_conversion(variant, rate_short_form, rate_long_form, rng):
    """Pure decision logic, kept separate from the network call so it can be
    unit-tested without a server. Returns True/False."""
    if variant == "long_form":
        return rng.random() < rate_long_form
    # Unknown variants are treated like the control (short_form), matching
    # the app's own fallback behaviour.
    return rng.random() < rate_short_form


def build_signup_payload(variant, fields_for_variant):
    """Builds the form payload for a given variant. Pure + unit-testable."""
    payload = {"variant": variant}
    payload.update(fields_for_variant)
    return payload


FIELDS_BY_VARIANT = {
    "short_form": lambda uid: {
        "email": f"user-{uid}@example.com",
        "password": "Sim3Password!",
    },
    "long_form": lambda uid: {
        "full_name": f"Sim User {uid}",
        "email": f"user-{uid}@example.com",
        "company": "Acme Inc",
        "role": "Engineer",
        "password": "Sim3Password!",
        "confirm_password": "Sim3Password!",
    },
}


def simulate_one_user(session_factory, base_url, rate_short_form, rate_long_form, rng, timeout):
    session = session_factory()
    resp = session.get(f"{base_url}/", timeout=timeout)
    resp.raise_for_status()
    variant = resp.headers.get("X-Signuplab-Variant", "short_form")

    converts = decide_conversion(variant, rate_short_form, rate_long_form, rng)
    if not converts:
        return variant, False

    uid = uuid.uuid4().hex[:8]
    fields_fn = FIELDS_BY_VARIANT.get(variant, FIELDS_BY_VARIANT["short_form"])
    payload = build_signup_payload(variant, fields_fn(uid))
    signup_resp = session.post(f"{base_url}/api/signup", data=payload, timeout=timeout)
    signup_resp.raise_for_status()
    return variant, True


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base-url", default="http://localhost:3000")
    parser.add_argument("--num-users", type=int, default=500)
    parser.add_argument("--rate-short-form", type=float, default=0.18,
                         help="Simulated conversion rate for the control (3-field) form.")
    parser.add_argument("--rate-long-form", type=float, default=0.12,
                         help="Simulated conversion rate for the 6-field form.")
    parser.add_argument("--delay-seconds", type=float, default=0.0,
                         help="Pause between simulated visitors, to avoid hammering a local server.")
    parser.add_argument("--timeout", type=float, default=10.0)
    parser.add_argument("--seed", type=int, default=None, help="Random seed, for reproducible demo runs.")
    args = parser.parse_args()

    rng = random.Random(args.seed)
    totals = {"short_form": [0, 0], "long_form": [0, 0]}  # variant -> [exposures, conversions]

    for i in range(args.num_users):
        variant, converted = simulate_one_user(
            session_factory=requests.Session,
            base_url=args.base_url,
            rate_short_form=args.rate_short_form,
            rate_long_form=args.rate_long_form,
            rng=rng,
            timeout=args.timeout,
        )
        bucket = totals.setdefault(variant, [0, 0])
        bucket[0] += 1
        if converted:
            bucket[1] += 1
        if (i + 1) % 50 == 0:
            print(f"...{i + 1}/{args.num_users} simulated visitors")
        if args.delay_seconds:
            time.sleep(args.delay_seconds)

    print("\nSimulated traffic summary (local counts — the authoritative numbers are in Flagsmith):")
    for variant, (exposures, conversions) in totals.items():
        rate = (conversions / exposures * 100) if exposures else 0.0
        print(f"  {variant:12s} exposures={exposures:4d} conversions={conversions:4d} rate={rate:5.1f}%")
    print(
        "\nGive Flagsmith a minute to ingest events, then refresh and read the experiment's "
        "results (see skills/flagsmith-ship-and-prove/scripts/05_check_results.sh or "
        "agent/flagsmith_experiment_agent.py status)."
    )


if __name__ == "__main__":
    main()

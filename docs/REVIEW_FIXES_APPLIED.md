# Fixes applied during AWS Quick's documentation review

This file documents the second-pass edits made by AWS Quick after reviewing
`toggle-lab-review.zip` (the package the other agent produced after claiming
a live run against Flagsmith Cloud). These are **documentation-consistency
fixes only** — no code logic was changed, and no claims about the live run's
results were added, removed, or asserted as true/false (that run's numbers
could not be independently verified from here; see the note below).

## What was fixed

1. **`skills/flagsmith-ship-and-prove/SKILL.md`** — Step "Before you start"
   #4 still showed the pre-fix `flagsmith api "environments/..."` path,
   missing the `api/v1/` prefix the scripts themselves were already fixed
   to use. Updated to match.

2. **`skills/flagsmith-ship-and-prove/references/token-budget.md`** — the
   `--jq` example still filtered on `.multivariate_options[]`, the old field
   name the live run found doesn't exist (the CLI returns `.variants[]`).
   Fixed to match `02_create_flag.sh`'s already-corrected query.

3. **`skills/flagsmith-ship-and-prove/references/api-payloads.md`** —
   every `flagsmith api <path>` example was missing the `api/v1/` prefix
   (the scripts had it, this reference doc didn't); the `multivariate_feature_option`
   note still pointed at `multivariate_options` instead of `variants`; and
   the Results endpoint had no documented response shape even though
   `05_check_results.sh` was rewritten to parse a specific nested shape
   (`.results.payload.metrics[0].variants` / `.inference`). All three fixed,
   and the results shape is now documented so the next run doesn't have to
   rediscover it by trial and error.

4. **`docs/HANDOFF_FOR_LOCAL_AGENT.md`**:
   - Section 1 ("Get a Flagsmith project") still told the reader to grab the
     **client-side** environment key, directly contradicting the live run's
     own fix to `app/.env.example` (which correctly requires the
     **server-side** key for the `@flagsmith/nodejs` server SDK). Fixed in
     both places it appeared.
   - Added a note clarifying that experiment **1641** was created under
     whichever Flagsmith Cloud account ran the live session — credentials
     for it are intentionally not in this repo, so anyone continuing from
     here needs their own project and will get their own experiment id, not
     a reusable link to 1641.
   - Added a warning that the Skill path and the Agent path target the same
     flag name (`signup_form_variant`) by default; running the second path
     after the first (which, per this repo's own claim, already ran) will
     hit a flag that already has variants / an experiment. Use a different
     flag name if demoing both.

5. **`agent/README.md`** — this file still asserted `apply`/`start`/`status`/
   `rollout` had **not** been run against a live project, directly
   contradicting the root `README.md` and `HANDOFF_FOR_LOCAL_AGENT.md`'s claim
   that `apply` and `start` created and started experiment 1641. Rather than
   picking a side AWS Quick cannot verify, the text now reflects both docs'
   claim (`apply`/`start` exercised once; `status`/`rollout` not exercised)
   and explicitly flags that no raw log/screenshot from that run is attached
   to this repo — recommending the next person either re-run and capture
   output, or attach the original evidence.

6. **`.gitignore`** — removed the `flagsmith.json` entry. Flagsmith's own CLI
   docs describe this file as containing no sensitive information and being
   safe (and useful) to commit so a team shares default project/environment
   settings; ignoring it was unnecessary and not what the file's own docs
   recommend.

## What was explicitly NOT touched

- The specific numbers claimed for the live run (201/199 exposures, 49/25
  conversions, the −48.5% lift, the 95% CI) — these could not be verified
  from this environment (no Flagsmith access, no attached logs/screenshots).
  They were left as-is, but see the evidence-gap note added to
  `agent/README.md` and `docs/HANDOFF_FOR_LOCAL_AGENT.md` above.
- `app/package-lock.json` — looks like a genuine `npm install` output
  (resolves `@flagsmith/nodejs@9.5.0` from `registry.npmmirror.com`); left
  untouched.
- Any payload-building logic in `agent/flagsmith_experiment_agent.py` — the
  `variants` vs `multivariate_options` field-name fix there was already
  correct; AWS Quick re-ran the unit tests against it and they still pass.

## Recommended next step before submitting

Before recording the demo video, get (or ask the other agent for) a
screenshot of the actual Flagsmith dashboard showing experiment 1641's
results, and/or the raw terminal output from the `apply`/`start` run. That
closes the one gap this pass couldn't close: everything here is now
internally consistent, but consistency isn't the same as proof the live run
happened as described.

## Second pass (v2 review) — fixes applied after `docs/evidence/` was added

The `toggle-lab-review-v2.zip` package closed the evidence gap above: it
added `docs/evidence/` (raw Flagsmith API responses plus a redacted
terminal transcript of a fresh `plan → apply → start` run on a throwaway
flag, experiment 1653) and committed `flagsmith.json` (confirmed safe —
Flagsmith's own CLI docs say this file holds no secrets; it only carries
project/org ids and the public client-side environment key). AWS Quick
cross-checked the new evidence numerically: exposures (201+199=400) and
conversions (49+25=74) sum to exactly 474, matching the warehouse's own
`total_events_received: 474` — a number Flagsmith's server produced, not
this repo. The `chance_to_win`/`lift` values in the raw JSON also match
what `05_check_results.sh`'s `--jq` formula would print (≈0%, −48.47% ≈
the claimed −48.5%).

Three small follow-up fixes were made on top of that:

1. `agent/README.md` claimed `status` "was run against 1641" — the attached
   transcript only shows `plan`/`apply`/`start` on the throwaway flag, with
   no isolated `status` invocation. Reworded to say the *data* `status`
   would print has been validated (via the raw results JSON), without
   claiming the subcommand itself was captured running.
2. `docs/SUBMISSION_CHECKLIST.md` — linked the Track 04 "record the
   token/byte count" item to the actual evidence transcript (1,994 bytes
   for the `plan → apply → start` sequence), and added a Rule 08 checklist
   line reminding that `docs/evidence/` has no screenshot yet (it says so
   itself, in its own "Honest limitations" section) — grab one before
   submitting if judges expect a visual.
3. No other files were touched; everything fixed in the first pass
   (`SKILL.md`, `references/*.md`, `.gitignore`, etc.) was already
   untouched and consistent in v2, so no further changes were needed there.

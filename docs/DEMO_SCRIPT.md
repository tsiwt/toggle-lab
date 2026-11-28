# Demo video script (~2–3 minutes)

**Official guidance, not just this repo's opinion**: WeMakeDevs' own "How to
Win Toggle Wars" post says two or three minutes is plenty — fifteen seconds
on the problem, most of the time on the thing working, and a clear look at
the Flagsmith side. It's a quarter of the scorecard and the only part most
judges watch all the way through. Neither the rules nor that post require
you to appear on camera — a screen recording with narration (your voice, or
even just on-screen captions) satisfies "a short demo video of the working
project." It also warns not to record it in the last hour before the
deadline — it shows.

Record your screen (and optionally your face/voice) with any recorder —
OBS, QuickTime, Loom. Read this as a guide, not a script to read verbatim;
say it in your own words.

**Want this automated instead of clicking through by hand?** See
`../demo-recorder/` — it drives the browser beats for you with Playwright
(fully automatic, including picking the right variant every time) and
paces/narrates/logs the terminal beats for you to screen-record yourself.
It maps onto the same five scenes below.

## Scene 1 — The problem (15–20s)

Show: the SignupLab control form (6 fields: name, email, company, role,
password, confirm password) in a browser.

Say: "Our signup form has six fields. We think that's costing us signups,
but we've never actually measured it. Let's test a 3-field version against
it with Flagsmith Experimentation."

## Scene 2 — Setting it up with the tool (40–60s)

Show: a terminal running EITHER the Agent Skill scripts (Track 04) OR the
Python agent (Track 02) — pick whichever one you actually ran. Show the
plan/summary it prints before anything is created, and the moment you
confirm.

Say, while it runs: "This tool creates the multivariate flag, the metric —
tracking `signup_completed` — and the experiment itself, a 50/50 split. It
stops and asks before it creates anything, and again before it starts the
experiment, because starting it locks the flag."

Show: the experiment now visible in the Flagsmith dashboard, status
"running".

## Scene 3 — The app actually using it (20–30s)

Show: refreshing http://localhost:3000 a couple of times in two different
private/incognito windows (so you get two different session cookies) to
show both the short form and the long form being served.

Say: "Each visitor gets bucketed into a variant by their session, and
completing either form fires the same conversion event."

## Scene 4 — Traffic and results (30–40s)

Show: running `simulate_traffic.py` in a terminal, then the Flagsmith
dashboard's experiment results page with the win-probability chart (or the
`05_check_results.sh` / `status` command's plain-language summary).

Say: "That's a few hundred simulated visits, something we can't get from
real traffic in four days — but it exercises the exact same code path a
real visitor would. The short form comes out ahead with an X% chance of
beating the long form." *(fill in X once you've actually run it)*

## Scene 5 — Shipping the winner, and wrap-up (20–30s)

Show (optional but a strong finish): running `06_rollout_winner.sh` or
`agent ... rollout`, and the flag's live value updating.

Say: "Once we trust the result, the same tool ships the winner to
everyone — no redeploy, just a flag update. That's the whole loop: flag,
experiment, result, rollout, all through [the Flagsmith CLI / the
Flagsmith API], with a human approving every step that actually changes
something live."

## After recording

- Trim dead air, keep it under ~3 minutes.
- Upload to YouTube (unlisted is fine) or wherever the submission form
  accepts, and put the link in the root `README.md`.
- If you entered more than one track, make sure the video at least touches
  on each one you're claiming (Track 01's app + real metric, Track 02/04's
  tooling) — the judging note for Track 01 specifically asks "does the
  video clearly show the problem, what you built, and how Flagsmith fits
  in?"

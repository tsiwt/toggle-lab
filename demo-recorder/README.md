# Demo recorder — automated capture for the Toggle Lab demo video

Three scripts that together produce the demo video `docs/DEMO_SCRIPT.md`
describes, instead of clicking through the app by hand and hoping OBS
caught the right moment:

```
demo-recorder/
├── record_browser_demo.js      Playwright: fully automated, records itself
├── record_terminal_demo.sh     Narrated, paced CLI run — YOU screen-record it
├── record_terminal_demo.ps1    Same, for Windows
├── stitch_video.py             Combines everything into one final mp4
├── tests/test_stitch_logic.py  Unit tests for stitch_video.py's pure logic
├── requirements.txt            ffmpeg-python, pytest
└── package.json                playwright
```

## Honest status before you run any of this

This was written and reasoned about in a sandbox with **no browser, no
display, no screen recorder, and no Flagsmith credentials**. What's been
verified and what hasn't:

| Piece | Verified how | Not verified |
|---|---|---|
| `record_browser_demo.js` | The cookie-parsing logic (`extractSessionCookie`) was unit-tested standalone. The script was written and carefully reviewed, but never run — it needs Playwright, a real browser, and the live app. | Launching Chromium, navigating real pages, recording real video, the retry-until-right-variant loop against a real server. |
| `record_terminal_demo.sh` / `.ps1` | Logic mirrors `skills/flagsmith-ship-and-prove`'s own already-tested scripts; the narration-log *format* it writes was tested via `stitch_video.py`'s parser. | Never executed in either bash or PowerShell. |
| `stitch_video.py` | Every pure function (narration-log parsing, clip-offset math, drawtext caption formatting/escaping, duration-guidance warnings, a drawtext-clause round-trip parser) is unit-tested in `tests/test_stitch_logic.py` and passes. One real bug (a quoting bug in the clause round-trip) was caught and fixed this way before shipping. | The actual ffmpeg pipeline — scaling, padding, concatenating, encoding — has never run against real media, because no ffmpeg binary or video files exist in this environment. |

**Run a short smoke test before trusting any of this for the real
recording** — a 10-second dry run of each script costs you two minutes and
catches most integration problems (wrong path, missing Playwright browser
binary, ffmpeg not on PATH) before you're mid-take.

## What's genuinely fully automated vs. what still needs you

- **`record_browser_demo.js` is the one piece that doesn't need a human
  driving it.** It opens its own browser, gets a session, confirms (via the
  `X-Signuplab-Variant` header) which variant it landed on, retries until it
  gets the one it wants, fills in and submits the form, and saves its own
  `.webm` clip per beat — with Playwright's built-in video recording, not
  OS screen capture. Run it, walk away, come back to finished clips.
- **The terminal/CLI beats still need an actual screen recorder running on
  your machine**, because capturing a terminal window is OS-level and this
  repo has no way to know your monitor setup, OS, or permissions from here.
  `record_terminal_demo.sh`/`.ps1` only handles the *pacing and narration*
  — it prints each line, waits a beat, runs the real command, and logs
  exactly when each line happened. You start/stop the recorder yourself
  (Win+Alt+R, OBS, QuickTime, whatever you have).
- **`stitch_video.py` needs the ffmpeg binary installed** (not just the
  `ffmpeg-python` package, which is a thin wrapper around the real CLI tool).

## Step by step

```bash
# 0. Install
cd demo-recorder
npm install && npx playwright install chromium
pip install -r requirements.txt
pytest tests/   # should pass immediately, no setup needed

# 1. Make sure the app + a live, started experiment exist (see
#    ../docs/HANDOFF_FOR_LOCAL_AGENT.md), and EXPOSE_VARIANT_HEADER=true
#    is set in ../app/.env.

# 2. Record the browser beats — fully automatic:
node record_browser_demo.js --dashboard-url "https://app.flagsmith.com/project/<id>/environment/<key>/experiments/<id>"
#   -> output/01_the_problem.webm, 02_variant_short_form.webm,
#      03_variant_long_form.webm, 04_flagsmith_dashboard.webm

# 3. Start your screen recorder, THEN run the terminal beat:
export FLAGSMITH_API_KEY=<master api key>
export FLAGSMITH_API_URL=https://api.flagsmith.com/api/v1/
export FLAGSMITH_ENVIRONMENT_KEY=<environment key>
export DEMO_EXPERIMENT_ID=<experiment id>
./record_terminal_demo.sh
#   -> stop your screen recorder once it prints "DONE"
#   -> save that recording as, say, terminal_recording.mp4
#   -> output/narration_log.tsv now has the exact timing of each line

# 4. Stitch everything into one video, in your chosen running order:
python stitch_video.py \
  --browser-clip output/01_the_problem.webm \
  --terminal-recording terminal_recording.mp4 \
  --narration-log output/narration_log.tsv \
  --browser-clip output/02_variant_short_form.webm \
  --browser-clip output/03_variant_long_form.webm \
  --browser-clip output/04_flagsmith_dashboard.webm \
  --output ../../toggle-lab-demo.mp4
```

`stitch_video.py` prints a duration warning if the total runs noticeably
outside the hackathon's own guidance of **2-3 minutes** (one of its own
blog posts: "two or three minutes is plenty: fifteen seconds on the
problem, most of the time on the thing working, and a clear look at the
Flagsmith side").

Pass `--dry-run` to `stitch_video.py` first to print the ffmpeg command
without actually encoding anything — a good way to sanity-check clip order
before committing to a real render.

## Rehearsing without real Flagsmith credentials

Both terminal scripts fall back to a dry run (prints what each command
*would* do, with the same pacing and narration) when
`FLAGSMITH_API_KEY`/`FLAGSMITH_ENVIRONMENT_KEY` aren't set — useful for
rehearsing the pacing and testing your screen recorder setup before doing
the real take against live data.

## If something doesn't work

This is genuinely untested end-to-end code, written against documentation
rather than a live run. Likely failure points, roughly in the order you'll
hit them:
1. `npx playwright install chromium` failing — needs network access and disk
   space; retry or install a different browser engine with `--with-deps`.
2. `record_browser_demo.js` never finding a `long_form` or `short_form`
   session within its 30 attempts — almost always means
   `EXPOSE_VARIANT_HEADER` isn't `true` in `app/.env`, or the experiment
   isn't actually running yet.
3. `ffmpeg: command not found` when running `stitch_video.py` — install
   ffmpeg itself (not just the Python package) via your OS's package
   manager (`brew install ffmpeg`, `apt install ffmpeg`,
   `winget install ffmpeg`).
4. Garbled or missing captions — check `output/narration_log.tsv` actually
   has lines in it (an empty file usually means the terminal script errored
   out before reaching its first `say`/`Write-Narration` call).

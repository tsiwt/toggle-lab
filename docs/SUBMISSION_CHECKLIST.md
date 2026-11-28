# Submission checklist

Mapped to `rules.txt` from the hackathon's own resources, so nothing gets
missed.

- [ ] **Rule 01** — Team is 1–4 people; decide who's on it.
- [ ] **Rule 02** — Every team member has registered with a WeMakeDevs
      account on https://www.wemakedevs.org/hackathons/flagsmith.
- [ ] **Rule 03** — Submitted before the hackathon's own schedule page says
      it ends — Nov 29 2026, 22:30 in the organiser's listed time zone
      (GMT+8 / Asia/Shanghai, per the hackathon's Schedule page). Double
      check against the live countdown on the event page, not just this doc.
- [ ] **Rule 05** — Flagsmith is core to the project (it is — see root
      README's "How Flagsmith is a core part of this" section) and you've
      picked which of Track 01 / 02 / 04 you're entering (this project
      supports claiming all three).
- [ ] **Rule 07** — Everyone on the team can explain the code — read
      through `app/`, `agent/`, and `skills/flagsmith-ship-and-prove/`
      before submitting, don't just paste the repo link.
- [ ] **Rule 08** — A **public** GitHub repo, with:
      - [ ] a README with setup steps (root `README.md` has them)
      - [ ] a README section on how Flagsmith was used (it has one)
      - [ ] a short demo video of the **working** project (record this —
            see `docs/DEMO_SCRIPT.md`)
      - [ ] a screenshot of the experiment's results page in the Flagsmith
            dashboard — `docs/evidence/` has the raw JSON but explicitly
            has NO screenshot (see its "Honest limitations" section); grab
            one before submitting if judges expect a visual.
- [ ] **Rule 10** — Team has agreed on IP ownership (not something this
      repo can do for you).
- [ ] **Rule 11** — Nothing here conflicts with the Code of Conduct.

## Track-specific scorecard self-check

**Track 01 — Test Something Real**
- [x] A clear hypothesis: 3-field vs 6-field signup form.
- [x] Versions behind a flag: `signup_form_variant`.
- [x] A metric from a real event: `signup_completed`, fired by the app.
- [x] Results you can explain: from the live run, control `short_form`
      got 201 exposures / 49 conversions (24.4%) vs `long_form` 199 / 25
      (12.6%). Flagsmith's Bayesian result: `long_form` ≈0% chance to win
      (lift −48.5%, 95% CI [−71.2%, −25.7%]) → `short_form` wins. Replace
      these with your own final numbers if you re-run.

**Track 02 — AI Agents and Feature Flags**
- [x] Uses the Flagsmith API (directly, via `agent/flagsmith_experiment_agent.py`).
- [x] Saves real time: scaffolds flag+metric+experiment+rollout in one
      tool instead of five dashboard screens.
- [x] A human approves changes: every state-changing subcommand needs an
      explicit yes.
- [x] Clear output: the `plan` step prints a readable summary before
      anything is created; `status` prints a plain-language results readout.

**Track 04 — Flagsmith Agent Skills**
- [x] Completes the whole job: flag → metric → experiment → start →
      results → rollout, not a single command.
- [x] Token efficiency: `--json --jq` filtering throughout, see
      `skills/flagsmith-ship-and-prove/references/token-budget.md`.
- [x] Creative use of the CLI: the `flagsmith api` passthrough for
      metric/experiment creation, since those aren't yet first-class CLI
      subcommands.
- [x] Safety around production changes: explicit confirmation gates
      before starting an experiment and before rolling out a winner, plus
      a printed rollback command.
- [x] Verified live on CLI v2.0.0: preflight, create-flag,
      create-metric-and-experiment and check-results all run against a real
      Flagsmith Cloud project (see HANDOFF_FOR_LOCAL_AGENT.md for the CLI-v2
      fixes this required).
- [x] Recorded the byte count from a real run:
      `docs/evidence/agent_end_to_end_transcript.raw.txt` (the raw
      `plan → apply → start` transcript, credentials redacted) is 1,994
      bytes for the whole three-command sequence. If your coding agent
      reports an actual token count (e.g. Claude Code's `/cost`), prefer
      that number in the submission and cite it instead — see
      `skills/flagsmith-ship-and-prove/references/token-budget.md`.

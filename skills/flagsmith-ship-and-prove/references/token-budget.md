# Keeping this skill's output small (Track 04 judging: token efficiency)

The scorecard for Track 04 explicitly judges token usage, so this skill is
built around two habits:

1. **`--json --jq` everywhere.** Every script below filters CLI/API output
   down to the two or three fields the next step actually needs, instead of
   dumping a whole feature or experiment object into the agent's context.
   Compare:

   ```bash
   # 1.2 KB of JSON the agent doesn't need
   flagsmith feature get signup_form_variant --json

   # ~40 bytes — exactly what Step 2 needs
   flagsmith feature get signup_form_variant --json \
     --jq '{id: .id, variants: [.multivariate_options[] | {key, id}]}'
   ```

2. **Scripts print one summary line, not raw payloads**, for anything that
   doesn't need to be inspected in full (see `05_check_results.sh`'s
   win-probability summary vs. the full results JSON it reads from).

## Recording the count for your demo run

The hackathon asks you to "record the count" for your demo. The simplest
way, with no extra tooling:

```bash
./scripts/01_preflight.sh 2>&1 | tee /tmp/run.log
./scripts/02_create_flag.sh ... 2>&1 | tee -a /tmp/run.log
./scripts/03_create_metric_and_experiment.sh ... 2>&1 | tee -a /tmp/run.log
wc -c /tmp/run.log     # bytes — report this in the submission README
```

If your coding agent reports token counts directly (Claude Code's
`/cost`, for example), prefer that number and cite it instead; `wc -c` is a
byte-count proxy for when no such feature is available, not an exact token
count.

#!/usr/bin/env python3
"""flagsmith_experiment_agent — a small, human-in-the-loop CLI that takes a
Flagsmith Experimentation test from an idea to a running experiment, and
later rolls the winner out.

Track 02 (AI Agents and Feature Flags) submission: this is a reusable tool,
not a one-off prompt. It talks to Flagsmith over the Flagsmith CLI (for
feature/variant management, which is well-covered by CLI commands) and over
the Management API directly via `requests` (for experiment-metrics,
experiments, and the Updating Flags admin endpoint, which the CLI exposes
only through its generic `flagsmith api` passthrough).

Workflow (see README.md in this folder for a worked example):

    plan      Validate inputs, compute a 50/50-ish split, and write a
              human-readable plan to .flagsmith-experiment-plan.json for
              review. Makes NO network calls.
    apply     Read the plan, show it again, require an explicit --yes
              (or an interactive "yes" confirmation), then create the flag
              + variants (via the Flagsmith CLI), the metric and the
              experiment (via the Management API). Prints the experiment id
              and a dashboard link but does NOT start the experiment.
    start     Starts a previously-created experiment, after confirmation.
    status    Refreshes and prints an experiment's results.
    rollout   Rolls the winning variant out to 100% of an environment by
              updating the flag's default value, after confirmation. This
              is the "ship the winner" step from the challenge's Round 04.

Every network-touching subcommand requires either an interactive "yes" or
`--yes` on an already-reviewed plan — this tool never calls `.../start/` or
changes a live environment_default on its own.

Credentials:
    FLAGSMITH_API_KEY   A Flagsmith *Master API Key*, scoped to your
                         organisation (the same kind of key the Flagsmith
                         CLI's static-credentials mode uses). Create one at
                         Organisation Settings > API Keys, or see
                         the repo-root README Setup section for the local/Docker
                         equivalent.
    FLAGSMITH_API_URL   Base Management API URL, default
                         https://api.flagsmith.com/api/v1/
                         (self-hosted: http://localhost:8000/api/v1/)

IMPORTANT — unverified against a live instance: this script was written and
its pure payload-building logic unit-tested (see tests/test_payloads.py),
but every function that actually calls `requests` or shells out to the
`flagsmith` CLI has not been run against a real Flagsmith project. Smoke-test
each subcommand once by hand before relying on it for the real submission —
see the repo-root README Setup section.
"""
import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field, asdict
from typing import Optional

PLAN_FILE = ".flagsmith-experiment-plan.json"
DEFAULT_API_URL = "https://api.flagsmith.com/api/v1/"


# --------------------------------------------------------------------------
# Pure payload builders — no network, no subprocess. Unit-tested in
# tests/test_payloads.py and safe to import from anywhere.
# --------------------------------------------------------------------------

def build_metric_payload(name: str, event_name: str, aggregation: str = "occurrence",
                          direction: str = "up") -> dict:
    """POST .../environments/<key>/experiment-metrics/ body."""
    if direction not in {"up", "down"}:
        raise ValueError(f"direction must be 'up' or 'down', got {direction!r}")
    if not event_name:
        raise ValueError("event_name is required and must match the event the SDK sends, exactly")
    return {
        "name": name,
        "aggregation": aggregation,
        "direction": direction,
        "definition": {"version": 1, "event": event_name},
    }


def even_split(variant_ids, reserve_for_control=50):
    """Evenly divide (100 - reserve_for_control) percentage points across
    variant_ids, giving any remainder to the earliest variants. Returns a
    list of {"multivariate_feature_option": id, "percentage_allocation": pct}.
    """
    remaining = 100 - reserve_for_control
    n = len(variant_ids)
    if n == 0:
        return []
    if remaining <= 0:
        raise ValueError("reserve_for_control leaves no room for variants")
    base = remaining // n
    leftover = remaining - base * n
    allocations = []
    for i, vid in enumerate(variant_ids):
        pct = base + (1 if i < leftover else 0)
        allocations.append({"multivariate_feature_option": vid, "percentage_allocation": pct})
    return allocations


def build_experiment_payload(feature_id, name, hypothesis, metric_id, control_value,
                              variant_allocations, rollout_percentage=100,
                              expected_direction="increase") -> dict:
    """POST .../environments/<key>/experiments/ body."""
    total_variant_pct = sum(v["percentage_allocation"] for v in variant_allocations)
    if total_variant_pct >= 100:
        raise ValueError("variant allocations must leave room for the control value (sum must be < 100)")
    if not (0 < rollout_percentage <= 100):
        raise ValueError("rollout_percentage must be between 1 and 100")
    return {
        "feature": feature_id,
        "name": name,
        "hypothesis": hypothesis,
        "metrics": [{"metric": metric_id, "expected_direction": expected_direction}],
        "experiment_rollout": {
            "enabled": True,
            "rollout_percentage": rollout_percentage,
            "feature_state_value": {"type": "string", "value": control_value},
            "multivariate_feature_state_values": variant_allocations,
        },
    }


def build_rollout_payload(winning_value: str, value_type: str = "string") -> dict:
    """PATCH .../api/__future__/environments/<key>/features/<feature_id>/ body,
    for rolling the winner out to 100% of the environment."""
    if value_type not in {"string", "integer", "boolean"}:
        raise ValueError(f"unsupported value_type {value_type!r}")
    return {"environment_default": {"value": {"type": value_type, "value": winning_value}}}


# --------------------------------------------------------------------------
# Plan data model
# --------------------------------------------------------------------------

@dataclass
class Variant:
    key: str
    value: str


@dataclass
class ExperimentPlan:
    flag: str
    control_value: str
    variants: list  # list[Variant]
    metric_name: str
    event_name: str
    hypothesis: str
    environment_key: str
    rollout_percentage: int = 100
    control_reserve: int = 50

    def to_dict(self):
        d = asdict(self)
        return d

    @staticmethod
    def from_dict(d):
        variants = [Variant(**v) for v in d["variants"]]
        d = dict(d)
        d["variants"] = variants
        return ExperimentPlan(**d)


def confirm(prompt: str, auto_yes: bool) -> bool:
    if auto_yes:
        print(f"{prompt} [auto-confirmed with --yes]")
        return True
    answer = input(f"{prompt} [y/N] ").strip().lower()
    return answer in {"y", "yes"}


# --------------------------------------------------------------------------
# flagsmith CLI + Management API plumbing
# --------------------------------------------------------------------------

def run_cli(*args, check=True):
    """Run the Flagsmith CLI and return (returncode, stdout, stderr)."""
    cmd = ["flagsmith", *args]
    result = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if check and result.returncode != 0:
        raise RuntimeError(
            f"`{' '.join(cmd)}` failed (exit {result.returncode}):\n{result.stderr or result.stdout}"
        )
    return result.returncode, result.stdout, result.stderr


def management_api_request(method, path, json_body=None):
    """Call the Flagsmith Management API directly with a Master API Key.
    `path` is relative to FLAGSMITH_API_URL, e.g. 'environments/abc123/experiments/'.
    """
    import requests  # imported lazily so `plan` works with zero extra deps installed

    api_key = os.environ.get("FLAGSMITH_API_KEY")
    if not api_key:
        raise RuntimeError(
            "FLAGSMITH_API_KEY is not set. It must be a Master API Key for your organisation — "
            "see the repo-root README Setup section."
        )
    base = os.environ.get("FLAGSMITH_API_URL", DEFAULT_API_URL).rstrip("/")
    url = f"{base}/{path.lstrip('/')}"
    headers = {"Authorization": f"Api-Key {api_key}", "Content-Type": "application/json"}
    resp = requests.request(method, url, headers=headers, json=json_body, timeout=30)
    resp.raise_for_status()
    return resp.json() if resp.content else {}


def future_api_request(method, path, json_body=None):
    """Same as management_api_request but against the /api/__future__/ host,
    used only by the experimental Updating Flags endpoint (for rollout)."""
    base = os.environ.get("FLAGSMITH_API_URL", DEFAULT_API_URL)
    future_base = base.replace("/api/v1", "/api/__future__").rstrip("/")
    import requests

    api_key = os.environ.get("FLAGSMITH_API_KEY")
    if not api_key:
        raise RuntimeError("FLAGSMITH_API_KEY is not set.")
    url = f"{future_base}/{path.lstrip('/')}"
    headers = {"Authorization": f"Api-Key {api_key}", "Content-Type": "application/json"}
    resp = requests.request(method, url, headers=headers, json=json_body, timeout=30)
    resp.raise_for_status()
    return resp.json() if resp.content else {}


# --------------------------------------------------------------------------
# Subcommands
# --------------------------------------------------------------------------

def cmd_plan(args):
    variants = []
    for spec in args.variant:
        if ":" not in spec:
            print(f"--variant must look like key:value, got {spec!r}", file=sys.stderr)
            sys.exit(2)
        key, value = spec.split(":", 1)
        variants.append(Variant(key=key, value=value))

    plan = ExperimentPlan(
        flag=args.flag,
        control_value=args.control_value,
        variants=variants,
        metric_name=args.metric_name,
        event_name=args.event,
        hypothesis=args.hypothesis,
        environment_key=args.environment_key,
        rollout_percentage=args.rollout_percentage,
        control_reserve=args.control_reserve,
    )

    with open(PLAN_FILE, "w", encoding="utf-8") as f:
        json.dump(plan.to_dict(), f, indent=2)

    print(f"Plan written to {PLAN_FILE}:\n")
    print(json.dumps(plan.to_dict(), indent=2))
    print(
        "\nNothing has been created yet. Review the plan above, then run:\n"
        "    python flagsmith_experiment_agent.py apply\n"
        "(add --yes to skip the interactive confirmation once you trust the plan)."
    )


def cmd_apply(args):
    if not os.path.exists(PLAN_FILE):
        print(f"No {PLAN_FILE} found — run `plan` first.", file=sys.stderr)
        sys.exit(2)
    with open(PLAN_FILE, encoding="utf-8") as f:
        plan = ExperimentPlan.from_dict(json.load(f))

    print("About to create, against your Flagsmith project:")
    print(f"  Flag               {plan.flag} (control value: {plan.control_value!r})")
    for v in plan.variants:
        print(f"  Variant            {v.key} -> {v.value!r}")
    print(f"  Metric             {plan.metric_name} (event: {plan.event_name})")
    print(f"  Hypothesis         {plan.hypothesis}")
    print(f"  Environment        {plan.environment_key}")

    if not confirm("Create these in Flagsmith now?", args.yes):
        print("Aborted — nothing was created.")
        return

    # 1. Feature + variants, via the CLI (well-documented commands).
    run_cli("feature", "create", plan.flag, "--value", plan.control_value, "--enabled")
    for v in plan.variants:
        run_cli("feature", "variant", "add", plan.flag, "--value", v.value, "--key", v.key, "--weight", "0")
    _, feature_json, _ = run_cli("feature", "get", plan.flag, "--json")
    feature = json.loads(feature_json)
    feature_id = feature["id"]
    variant_ids_by_key = {opt["key"]: opt["id"] for opt in feature.get("variants", [])}

    # 2. Metric, via the Management API.
    metric_payload = build_metric_payload(plan.metric_name, plan.event_name)
    metric = management_api_request(
        "POST", f"environments/{plan.environment_key}/experiment-metrics/", metric_payload
    )
    metric_id = metric["id"]

    # 3. Experiment, via the Management API.
    variant_ids = [variant_ids_by_key[v.key] for v in plan.variants]
    allocations = even_split(variant_ids, reserve_for_control=plan.control_reserve)
    experiment_payload = build_experiment_payload(
        feature_id=feature_id,
        name=f"{plan.flag}: {plan.hypothesis[:60]}",
        hypothesis=plan.hypothesis,
        metric_id=metric_id,
        control_value=plan.control_value,
        variant_allocations=allocations,
        rollout_percentage=plan.rollout_percentage,
    )
    experiment = management_api_request(
        "POST", f"environments/{plan.environment_key}/experiments/", experiment_payload
    )
    experiment_id = experiment["id"]

    print(f"\nCreated experiment {experiment_id}. It is NOT running yet.")
    print(
        "Start it with:\n"
        f"    python flagsmith_experiment_agent.py start --environment-key {plan.environment_key} "
        f"--experiment-id {experiment_id}"
    )


def cmd_start(args):
    if not confirm(
        f"Start experiment {args.experiment_id}? This locks the flag and turns the rollout on.",
        args.yes,
    ):
        print("Aborted.")
        return
    management_api_request(
        "POST", f"environments/{args.environment_key}/experiments/{args.experiment_id}/start/"
    )
    print("Experiment started.")


def cmd_status(args):
    management_api_request(
        "POST", f"environments/{args.environment_key}/experiments/{args.experiment_id}/results/refresh/"
    )
    time.sleep(1)
    results = management_api_request(
        "GET", f"environments/{args.environment_key}/experiments/{args.experiment_id}/results/"
    )
    print(json.dumps(results, indent=2))


def cmd_rollout(args):
    payload = build_rollout_payload(args.winning_value, value_type=args.value_type)
    print(f"About to set the live default value of feature {args.feature_id} to {args.winning_value!r}")
    print("for ALL users in this environment — this is a production change.")
    if not confirm("Roll the winner out to everyone now?", args.yes):
        print("Aborted — nothing was changed.")
        return
    result = future_api_request(
        "PATCH", f"environments/{args.environment_key}/features/{args.feature_id}/", payload
    )
    print("Rolled out. New state:")
    print(json.dumps(result, indent=2))


def build_arg_parser():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)

    p_plan = sub.add_parser("plan", help="Write a reviewable experiment plan (no network calls).")
    p_plan.add_argument("--flag", required=True)
    p_plan.add_argument("--control-value", required=True)
    p_plan.add_argument("--variant", action="append", required=True,
                         help="key:value, repeatable for more than one variant")
    p_plan.add_argument("--metric-name", required=True)
    p_plan.add_argument("--event", required=True, help="Event name the SDK sends on conversion")
    p_plan.add_argument("--hypothesis", required=True)
    p_plan.add_argument("--environment-key", required=True)
    p_plan.add_argument("--rollout-percentage", type=int, default=100)
    p_plan.add_argument("--control-reserve", type=int, default=50,
                         help="Percent of traffic reserved for the control value")
    p_plan.set_defaults(func=cmd_plan)

    p_apply = sub.add_parser("apply", help="Create the flag, metric and experiment from the saved plan.")
    p_apply.add_argument("--yes", action="store_true", help="Skip the interactive confirmation.")
    p_apply.set_defaults(func=cmd_apply)

    p_start = sub.add_parser("start", help="Start a created experiment.")
    p_start.add_argument("--environment-key", required=True)
    p_start.add_argument("--experiment-id", required=True)
    p_start.add_argument("--yes", action="store_true")
    p_start.set_defaults(func=cmd_start)

    p_status = sub.add_parser("status", help="Refresh and print an experiment's results.")
    p_status.add_argument("--environment-key", required=True)
    p_status.add_argument("--experiment-id", required=True)
    p_status.set_defaults(func=cmd_status)

    p_rollout = sub.add_parser("rollout", help="Ship the winning variant to 100%% of the environment.")
    p_rollout.add_argument("--environment-key", required=True)
    p_rollout.add_argument("--feature-id", required=True)
    p_rollout.add_argument("--winning-value", required=True)
    p_rollout.add_argument("--value-type", default="string", choices=["string", "integer", "boolean"])
    p_rollout.add_argument("--yes", action="store_true")
    p_rollout.set_defaults(func=cmd_rollout)

    return parser


def main():
    parser = build_arg_parser()
    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()

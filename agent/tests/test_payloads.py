"""Unit tests for the pure, network-free payload builders in
flagsmith_experiment_agent.py. These run with zero Flagsmith credentials and
no network access — exactly the kind of test this project's author (an AI
assistant) could run and verify before handing off to a human/agent with a
real Flagsmith account.

Run with:
    pip install -r ../requirements.txt
    pytest
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest  # noqa: E402

from flagsmith_experiment_agent import (  # noqa: E402
    build_metric_payload,
    build_experiment_payload,
    build_rollout_payload,
    even_split,
)


def test_build_metric_payload_shape():
    assert build_metric_payload("Signup completed", "signup_completed") == {
        "name": "Signup completed",
        "aggregation": "occurrence",
        "direction": "up",
        "definition": {"version": 1, "event": "signup_completed"},
    }


def test_build_metric_payload_rejects_bad_direction():
    with pytest.raises(ValueError):
        build_metric_payload("x", "e", direction="sideways")


def test_build_metric_payload_rejects_empty_event():
    with pytest.raises(ValueError):
        build_metric_payload("x", "")


def test_even_split_one_variant_fifty_fifty():
    assert even_split([101], reserve_for_control=50) == [
        {"multivariate_feature_option": 101, "percentage_allocation": 50}
    ]


def test_even_split_three_variants_exact_division():
    allocations = even_split([1, 2, 3], reserve_for_control=10)
    assert sum(a["percentage_allocation"] for a in allocations) == 90
    assert allocations == [
        {"multivariate_feature_option": 1, "percentage_allocation": 30},
        {"multivariate_feature_option": 2, "percentage_allocation": 30},
        {"multivariate_feature_option": 3, "percentage_allocation": 30},
    ]


def test_even_split_distributes_remainder_to_earliest_variants():
    allocations = even_split([1, 2], reserve_for_control=5)  # 95 / 2 -> 47 + remainder 1
    assert allocations[0]["percentage_allocation"] == 48
    assert allocations[1]["percentage_allocation"] == 47
    assert sum(a["percentage_allocation"] for a in allocations) == 95


def test_even_split_no_variants_returns_empty():
    assert even_split([], reserve_for_control=50) == []


def test_even_split_rejects_no_room_for_variants():
    with pytest.raises(ValueError):
        even_split([1, 2], reserve_for_control=100)


def test_build_experiment_payload_shape():
    payload = build_experiment_payload(
        feature_id=55,
        name="Short vs long signup form",
        hypothesis="A shorter form converts more visitors.",
        metric_id=9,
        control_value="short_form",
        variant_allocations=[{"multivariate_feature_option": 101, "percentage_allocation": 50}],
    )
    assert payload["feature"] == 55
    assert payload["metrics"] == [{"metric": 9, "expected_direction": "increase"}]
    assert payload["experiment_rollout"]["feature_state_value"] == {"type": "string", "value": "short_form"}
    assert payload["experiment_rollout"]["multivariate_feature_state_values"][0]["percentage_allocation"] == 50


def test_build_experiment_payload_rejects_variants_that_crowd_out_control():
    with pytest.raises(ValueError):
        build_experiment_payload(
            1, "n", "h", 1, "control",
            [{"multivariate_feature_option": 1, "percentage_allocation": 100}],
        )


def test_build_experiment_payload_rejects_bad_rollout_percentage():
    with pytest.raises(ValueError):
        build_experiment_payload(
            1, "n", "h", 1, "control",
            [{"multivariate_feature_option": 1, "percentage_allocation": 10}],
            rollout_percentage=0,
        )


def test_build_rollout_payload_shape():
    assert build_rollout_payload("long_form") == {
        "environment_default": {"value": {"type": "string", "value": "long_form"}}
    }


def test_build_rollout_payload_rejects_bad_value_type():
    with pytest.raises(ValueError):
        build_rollout_payload("x", value_type="float")

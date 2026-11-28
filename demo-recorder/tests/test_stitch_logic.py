"""Pure-logic unit tests for demo-recorder/stitch_video.py. None of these
need ffmpeg, a browser, or real video files — they exercise only the
string/arithmetic logic that decides WHAT ffmpeg should be told to do.

Run with:
    pip install -r ../requirements.txt
    pytest
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from stitch_video import (  # noqa: E402
    parse_narration_log,
    compute_clip_offsets,
    escape_drawtext,
    format_drawtext_filter,
    estimate_total_duration_and_warn,
    build_caption_clauses_for_terminal_segment,
    _parse_drawtext_clause,
)


def test_parse_narration_log_basic():
    lines = [
        "0\tOur signup form has six fields.",
        "2\tFirst, create the multivariate flag.",
        "10\tNow the metric and the experiment.",
    ]
    assert parse_narration_log(lines) == [
        (0, "Our signup form has six fields."),
        (2, "First, create the multivariate flag."),
        (10, "Now the metric and the experiment."),
    ]


def test_parse_narration_log_skips_blank_and_malformed_lines():
    assert parse_narration_log([""]) == []
    assert parse_narration_log(["no tab here"]) == []
    assert parse_narration_log(["notanumber\ttext"]) == []


def test_compute_clip_offsets():
    assert compute_clip_offsets([5.0, 3.5, 10.0]) == [0.0, 5.0, 8.5]


def test_compute_clip_offsets_empty():
    assert compute_clip_offsets([]) == []


def test_escape_drawtext_handles_special_chars():
    assert escape_drawtext("It's a 50% split: control vs long_form") == (
        "It\\'s a 50\\% split\\: control vs long_form"
    )


def test_format_drawtext_filter_shape():
    clause = format_drawtext_filter("50% chance to win", 1.0, 3.5)
    assert "drawtext=text='50\\% chance to win'" in clause
    assert "enable='between(t,1.00,3.50)'" in clause


def test_estimate_total_duration_warns_when_too_long():
    total, warnings = estimate_total_duration_and_warn([30, 40, 200])
    assert total == 270
    assert len(warnings) == 1
    assert "longer than" in warnings[0]


def test_estimate_total_duration_warns_when_too_short():
    total, warnings = estimate_total_duration_and_warn([10])
    assert total == 10
    assert len(warnings) == 1
    assert "quite short" in warnings[0]


def test_estimate_total_duration_no_warning_in_range():
    total, warnings = estimate_total_duration_and_warn([130])
    assert total == 130
    assert warnings == []


def test_build_caption_clauses_times_against_segment_offset():
    caps = build_caption_clauses_for_terminal_segment(
        [(0, "intro"), (3, "step two"), (8, "done")], segment_start_offset=20.0
    )
    assert len(caps) == 3
    assert "between(t,20.00,23.00)" in caps[0]
    assert "between(t,23.00,28.00)" in caps[1]
    assert "between(t,28.00,32.00)" in caps[2]  # last caption gets a +4s hold


def test_parse_drawtext_clause_round_trips_format_drawtext_filter():
    clause = format_drawtext_filter("50% chance to win", 1.0, 3.5)
    kwargs = _parse_drawtext_clause(clause)
    assert kwargs["text"] == "50\\% chance to win"
    assert kwargs["fontcolor"] == "white"
    assert kwargs["fontsize"] == "28"
    assert kwargs["enable"] == "between(t,1.00,3.50)"

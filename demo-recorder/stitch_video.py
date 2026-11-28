#!/usr/bin/env python3
"""stitch_video.py — combines the Playwright browser clips and the screen
recording of the terminal demo into one final MP4, matching the five-beat
structure in ../docs/DEMO_SCRIPT.md, and (optionally) burns the terminal
narration log in as captions synced to its actual timing.

STATUS: the pure logic in this file (narration-log parsing, clip-offset
math, drawtext caption formatting, duration-guidance checks) has been
unit-tested with no ffmpeg binary and no real media files — see
tests/test_stitch_logic.py. The actual ffmpeg pipeline (scale/pad/concat,
running the encode) has NOT been executed end-to-end: that needs a real
ffmpeg binary and real video files, neither available in the environment
this was written in. Smoke-test it on a couple of short clips before
trusting it for the real stitch.

Usage:
    pip install -r requirements.txt   # ffmpeg-python; needs the ffmpeg binary too
    python stitch_video.py \\
        --browser-clip output/01_the_problem.webm \\
        --browser-clip output/02_variant_short_form.webm \\
        --browser-clip output/03_variant_long_form.webm \\
        --terminal-recording /path/to/your/screen_recording.mp4 \\
        --browser-clip output/04_flagsmith_dashboard.webm \\
        --narration-log output/narration_log.tsv \\
        --output ../artifacts/toggle-lab-demo.mp4

Clips are concatenated in the exact order given on the command line — put
--terminal-recording wherever it belongs in your chosen running order (the
example above interleaves it after the two variant beats, matching
docs/DEMO_SCRIPT.md's scene order: problem, setup tool, app using it,
traffic+results, wrap-up).
"""
import argparse
import json
import subprocess
import sys


# --------------------------------------------------------------------------
# Pure logic — no ffmpeg, no filesystem access beyond reading lines already
# given to them. Unit-tested in tests/test_stitch_logic.py.
# --------------------------------------------------------------------------

def parse_narration_log(lines):
    """Parses the 'elapsed_seconds\\ttext' format written by
    record_terminal_demo.sh / .ps1. Takes an iterable of lines (not a path)
    so it's testable without touching the filesystem."""
    entries = []
    for line in lines:
        line = line.rstrip("\n")
        if not line.strip():
            continue
        parts = line.split("\t", 1)
        if len(parts) != 2:
            continue
        try:
            elapsed = int(parts[0])
        except ValueError:
            continue
        entries.append((elapsed, parts[1]))
    return entries


def compute_clip_offsets(durations):
    """Given a list of clip durations (seconds), returns the cumulative
    start offset of each clip in the final concatenated timeline."""
    offsets = []
    total = 0.0
    for d in durations:
        offsets.append(total)
        total += d
    return offsets


_DRAWTEXT_ESCAPE_MAP = {"\\": "\\\\", "'": "\\'", ":": "\\:", "%": "\\%"}


def escape_drawtext(text):
    """Escapes characters ffmpeg's drawtext filter treats specially inside
    a filter option value."""
    return "".join(_DRAWTEXT_ESCAPE_MAP.get(ch, ch) for ch in text)


def format_drawtext_filter(text, start, end, fontsize=28, y_expr="h-th-40"):
    """Builds one ffmpeg drawtext filter clause for a caption visible
    between `start` and `end` seconds in the final timeline."""
    escaped = escape_drawtext(text)
    return (
        f"drawtext=text='{escaped}':fontcolor=white:fontsize={fontsize}:"
        f"box=1:boxcolor=black@0.5:boxborderw=8:x=(w-text_w)/2:y={y_expr}:"
        f"enable='between(t,{start:.2f},{end:.2f})'"
    )


def estimate_total_duration_and_warn(durations, min_seconds=60, max_seconds=200):
    """Checks the planned total against the hackathon's own guidance
    ("two or three minutes is plenty"). Returns (total, [warning, ...])."""
    total = sum(durations)
    warnings = []
    if total < min_seconds:
        warnings.append(
            f"Total duration {total:.0f}s is quite short — the official guidance "
            f"suggests 2-3 minutes (120-180s) is plenty."
        )
    if total > max_seconds:
        warnings.append(
            f"Total duration {total:.0f}s is longer than the ~3 minute guidance "
            f"— consider trimming a clip."
        )
    return total, warnings


def build_caption_clauses_for_terminal_segment(narration_entries, segment_start_offset):
    """Converts narration log entries (elapsed seconds within the terminal
    recording) into drawtext clauses positioned on the FINAL timeline,
    given where that terminal segment starts once concatenated with the
    other clips. Each caption is shown from its own timestamp until the
    next one begins (or +4s for the last one)."""
    clauses = []
    for i, (elapsed, text) in enumerate(narration_entries):
        start = segment_start_offset + elapsed
        if i + 1 < len(narration_entries):
            end = segment_start_offset + narration_entries[i + 1][0]
        else:
            end = start + 4
        clauses.append(format_drawtext_filter(text, start, end))
    return clauses


# --------------------------------------------------------------------------
# ffmpeg-dependent plumbing — needs the real binary + real files.
# --------------------------------------------------------------------------

def probe_duration(path):
    """Returns a clip's duration in seconds via ffprobe. Requires the
    ffmpeg/ffprobe binaries to be installed and on PATH."""
    result = subprocess.run(
        [
            "ffprobe", "-v", "error", "-show_entries", "format=duration",
            "-of", "json", path,
        ],
        capture_output=True, text=True, check=True,
    )
    data = json.loads(result.stdout)
    return float(data["format"]["duration"])


def build_and_run_pipeline(clip_paths, output_path, narration_log_path, terminal_recording_path,
                            width=1280, height=720, fps=30, dry_run=False):
    import ffmpeg  # imported lazily so the pure-logic tests above don't need it installed

    durations = [probe_duration(p) for p in clip_paths]
    offsets = compute_clip_offsets(durations)
    total, warnings = estimate_total_duration_and_warn(durations)
    for w in warnings:
        print(f"WARNING: {w}")
    print(f"Planned total duration: {total:.0f}s across {len(clip_paths)} clip(s).")

    caption_clauses = []
    if narration_log_path and terminal_recording_path and terminal_recording_path in clip_paths:
        segment_index = clip_paths.index(terminal_recording_path)
        with open(narration_log_path, encoding="utf-8") as f:
            entries = parse_narration_log(f.readlines())
        caption_clauses = build_caption_clauses_for_terminal_segment(entries, offsets[segment_index])
        print(f"Will burn in {len(caption_clauses)} caption(s) over the terminal segment.")

    streams = []
    for p in clip_paths:
        v = (
            ffmpeg.input(p)
            .filter("scale", width, height, force_original_aspect_ratio="decrease")
            .filter("pad", width, height, "(ow-iw)/2", "(oh-ih)/2")
            .filter("fps", fps=fps)
        )
        streams.append(v)

    joined = ffmpeg.concat(*streams, v=1, a=0)
    for clause in caption_clauses:
        joined = joined.filter("drawtext", **_parse_drawtext_clause(clause))

    out = ffmpeg.output(joined, output_path, vcodec="libx264", pix_fmt="yuv420p", movflags="faststart")

    if dry_run:
        print("DRY RUN — not invoking ffmpeg. Command would be:")
        print(" ".join(ffmpeg.get_args(out)))
        return

    ffmpeg.run(out, overwrite_output=True)
    print(f"\nWrote {output_path}")


def _parse_drawtext_clause(clause):
    """Converts one 'drawtext=k=v:k=v:...' string (as produced by
    format_drawtext_filter) back into a kwargs dict for ffmpeg-python's
    .filter('drawtext', **kwargs) call. Splits only on ':' that are not
    escaped, since drawtext's own text value may contain escaped colons."""
    body = clause.split("=", 1)[1]
    kwargs = {}
    buf = ""
    key = None
    i = 0
    while i < len(body):
        ch = body[i]
        if ch == "\\" and i + 1 < len(body):
            buf += ch + body[i + 1]
            i += 2
            continue
        if ch == "=" and key is None:
            key = buf
            buf = ""
        elif ch == ":":
            kwargs[key] = buf
            key, buf = None, ""
        else:
            buf += ch
        i += 1
    if key is not None:
        kwargs[key] = buf
    for k, v in list(kwargs.items()):
        # format_drawtext_filter wraps text/enable values in single quotes;
        # strip that wrapper so the dict holds the bare value ffmpeg-python
        # expects (it adds its own quoting when it serializes the filter).
        if len(v) >= 2 and v[0] == "'" and v[-1] == "'":
            kwargs[k] = v[1:-1]
    return kwargs


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--browser-clip", action="append", default=[], dest="clips_in_order",
                         help="Path to a Playwright-recorded .webm clip. Repeatable; order matters.")
    parser.add_argument("--terminal-recording", default=None,
                         help="Path to your own screen recording of record_terminal_demo.sh/.ps1's run.")
    parser.add_argument("--narration-log", default=None,
                         help="Path to demo-recorder/output/narration_log.tsv, for burned-in captions.")
    parser.add_argument("--output", required=True)
    parser.add_argument("--dry-run", action="store_true", help="Print the ffmpeg command instead of running it.")
    args = parser.parse_args()

    # Build the final clip order: --terminal-recording is inserted wherever
    # its position among the --browser-clip flags was given, by simply
    # treating argv order as authoritative.
    clip_paths = []
    terminal_inserted = False
    argv = sys.argv[1:]
    i = 0
    while i < len(argv):
        if argv[i] == "--browser-clip":
            clip_paths.append(argv[i + 1])
            i += 2
        elif argv[i] == "--terminal-recording":
            clip_paths.append(argv[i + 1])
            terminal_inserted = True
            i += 2
        else:
            i += 1

    if args.terminal_recording and not terminal_inserted:
        clip_paths.append(args.terminal_recording)

    if not clip_paths:
        print("No clips given — pass at least one --browser-clip or --terminal-recording.", file=sys.stderr)
        sys.exit(2)

    build_and_run_pipeline(
        clip_paths, args.output, args.narration_log, args.terminal_recording, dry_run=args.dry_run
    )


if __name__ == "__main__":
    main()

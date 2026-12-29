#!/usr/bin/env python3
"""BVH channel export with explicit handling of a prepended calibration / T-pose frame.

Exploratory and educational use only. Not a clinical or diagnostic tool.

Some BVH converters prepend a calibration pose as motion row 0. Bruce Hahne's
MotionBuilder-friendly CMU Mocap BVH release (2010) does this: row 0 is a fixed
reference pose, the root position is copied from row 1, and most rotation
channels are 0 while a few carry fixed offsets (for example LeftUpLeg.Zrotation
-21 and RightUpLeg.Zrotation 21). Other tools (for example Axis Studio exports)
prepend an all-zero-rotation bind pose instead.

Row 0 is therefore not a recorded motion sample in those files, and including it
in min/max/range summaries of raw Euler channels can widen the range.

This script:
  * parses a BVH file (standard library only);
  * flags row 0 when it looks like a prepended calibration frame
    (cmu_prepended_calibration_pose or zero_rotation_bind_pose);
  * automatically detects a block of leading calibration / T-pose rows
    (0, 1 or several rows), see detect_leading_calibration_frames();
  * exports the raw motion channels with the original source row index (frame and source_frame, both equal to the 0-based row index in the BVH MOTION block)
    (source_frame) preserved;
  * by default (auto) drops the automatically detected leading calibration
    rows and starts time_s at 0.0 on the first motion row;
  * with --keep-calibration-frames keeps every row (same rows as a plain
    export; this was the default before automatic detection);
  * with --skip-calibration-frame keeps the earlier manual behaviour: drops
    row 0 only, and only when row 0 was flagged;
  * writes a raw-Euler-channel range summary that reports both scopes
    (all rows, and motion rows excluding the detected leading rows).

Rotation values are the raw Euler channels stored in the BVH, in degrees, in the
file's own rotation order. They are not anatomical joint angles and not
anatomical joint range of motion.
"""
from __future__ import annotations

import argparse
import math
import statistics
import csv
import json
import sys
from dataclasses import dataclass, field
from pathlib import Path

ZERO_TOL = 1e-6

# Fixed rotation offsets of row 0 in Bruce Hahne's CMU BVH conversion.
CMU_CALIBRATION_POSE = {
    "LeftUpLeg.Zrotation": -21.0,
    "RightUpLeg.Zrotation": 21.0,
    "Neck.Xrotation": -16.0,
    "Neck1.Xrotation": 21.0,
    "Head.Xrotation": 11.0,
    "LeftArm.Zrotation": -8.0,
    "RightArm.Zrotation": 8.0,
}
CMU_POSE_TOL = 1e-3


@dataclass
class BVHMotion:
    channels: list
    frame_time: float
    declared_frames: int
    rows: list = field(default_factory=list)


def parse_bvh(path) -> BVHMotion:
    text = Path(path).read_text(encoding="utf-8-sig")
    lines = [ln.strip() for ln in text.splitlines()]
    channels: list = []
    joint_stack: list = []
    i = 0
    if not lines or lines[0] != "HIERARCHY":
        raise ValueError(f"{path}: not a BVH file (missing HIERARCHY)")
    while i < len(lines) and lines[i] != "MOTION":
        parts = lines[i].split()
        if parts and parts[0] in ("ROOT", "JOINT"):
            joint_stack.append(parts[1])
        elif parts and parts[0] == "End":
            joint_stack.append(None)
        elif parts and parts[0] == "CHANNELS":
            n = int(parts[1])
            for ch in parts[2 : 2 + n]:
                channels.append(f"{joint_stack[-1]}.{ch}")
        elif parts and parts[0] == "}":
            if joint_stack:
                joint_stack.pop()
        i += 1
    if i >= len(lines):
        raise ValueError(f"{path}: missing MOTION block")
    declared = int(lines[i + 1].split()[1])
    frame_time = float(lines[i + 2].split()[2])
    rows = [[float(v) for v in ln.split()] for ln in lines[i + 3 :] if ln]
    if len(rows) != declared:
        raise ValueError(f"{path}: declared {declared} frames but found {len(rows)} rows")
    if any(len(r) != len(channels) for r in rows):
        raise ValueError(f"{path}: row width does not match channel count {len(channels)}")
    return BVHMotion(channels, frame_time, declared, rows)


def _is_rotation(channel: str) -> bool:
    return channel.lower().endswith("rotation")


def detect_calibration_frame(motion: BVHMotion) -> dict:
    """Return metadata describing whether row 0 looks like a prepended calibration frame."""
    rows = motion.rows
    info = {
        "row0_likely_prepended_calibration_frame": False,
        "detection": "none",
        "reason": "",
    }
    if len(rows) < 2:
        info["reason"] = "fewer than 2 motion rows"
        return info
    rot_idx = [k for k, c in enumerate(motion.channels) if _is_rotation(c)]
    pos_idx = [k for k, c in enumerate(motion.channels) if c.lower().endswith("position")]
    row0, row1 = rows[0], rows[1]
    row1_has_rotation = any(abs(row1[k]) > ZERO_TOL for k in rot_idx)

    # 1) CMU (Bruce Hahne conversion) fixed calibration pose.
    names = set(motion.channels)
    if all(name in names for name in CMU_CALIBRATION_POSE):
        matches = True
        for k in rot_idx:
            expected = CMU_CALIBRATION_POSE.get(motion.channels[k], 0.0)
            if abs(row0[k] - expected) > CMU_POSE_TOL:
                matches = False
                break
        root_copied = all(abs(row0[k] - row1[k]) <= ZERO_TOL for k in pos_idx)
        if matches and row1_has_rotation:
            info.update(
                row0_likely_prepended_calibration_frame=True,
                detection="cmu_prepended_calibration_pose",
                reason=(
                    "row 0 rotation channels equal the fixed CMU calibration pose "
                    "(LeftUpLeg.Zrotation -21, RightUpLeg.Zrotation 21, Neck.Xrotation -16, "
                    "Neck1.Xrotation 21, Head.Xrotation 11, LeftArm.Zrotation -8, "
                    "RightArm.Zrotation 8, all other rotations 0)"
                    + ("; root position equals row 1" if root_copied else "")
                ),
            )
            return info

    # 2) All-zero-rotation bind / T-pose followed by motion.
    if all(abs(row0[k]) <= ZERO_TOL for k in rot_idx) and row1_has_rotation:
        info.update(
            row0_likely_prepended_calibration_frame=True,
            detection="zero_rotation_bind_pose",
            reason="all row 0 rotation channels are 0 while row 1 contains rotations",
        )
        return info

    info["reason"] = "row 0 does not match a known prepended calibration pose"
    return info


# ---------------------------------------------------------------------------
# Automatic detection of leading calibration / T-pose frames (0, 1 or several).
# ---------------------------------------------------------------------------
#
# Rule (rotation channels only; angles compared modulo 360 degrees so that
# Euler wrap-around such as 179 -> -179 is not treated as a jump):
#
# 1. Rest-pose frame: at least REST_POSE_MIN_FRACTION (80%) of the rotation
#    channels are within REST_POSE_TOL_DEG (2 deg) of 0. BVH rotations are
#    relative to the skeleton rest pose, which for human skeletons is normally
#    a T-pose (arms out to the sides) or another fixed reference pose. The
#    fixed CMU calibration pose (seven offsets, the largest 21 deg) still has
#    about 92% of channels near 0.
# 2. Leading block: count the leading rows that are rest-pose frames and, from
#    the second row on, are near-identical to row 0 (at least
#    BLOCK_SAME_MIN_FRACTION = 95% of rotation channels within
#    BLOCK_SAME_TOL_DEG = 1 deg of row 0). Stop at the first row that fails.
# 3. Discontinuity: the block is accepted as prepended calibration only if the
#    step from its last row to the next row changes more than
#    JUMP_CHANNEL_DEG (2 deg) in at least JUMP_MIN_FRACTION (25%) of the
#    rotation channels, and that fraction is at least JUMP_RATIO (3x) the
#    typical (median) fraction over the next MOTION_WINDOW (30) steps of the
#    motion. Otherwise nothing is detected.
#
# The block must be followed by at least one motion row; a file that is a
# rest pose throughout is not trimmed.

REST_POSE_TOL_DEG = 2.0
REST_POSE_MIN_FRACTION = 0.80
BLOCK_SAME_TOL_DEG = 1.0
BLOCK_SAME_MIN_FRACTION = 0.95
JUMP_CHANNEL_DEG = 2.0
JUMP_MIN_FRACTION = 0.25
JUMP_RATIO = 3.0
MOTION_WINDOW = 30

AUTO_DETECT_RULE = (
    "leading rows in which >= 80% of rotation channels are within 2 deg of 0 (skeleton rest / T-pose) "
    "and, after row 0, >= 95% of rotation channels are within 1 deg of row 0; accepted only if the step "
    "to the next row changes > 2 deg in >= 25% of rotation channels and that fraction is >= 3x the median "
    "fraction of the next 30 motion steps (angles compared modulo 360 deg)"
)


def _angle_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def detect_leading_calibration_frames(motion: BVHMotion) -> dict:
    """Detect a block of leading calibration / T-pose rows (0, 1 or several)."""
    rows = motion.rows
    n = len(rows)
    rot_idx = [k for k, c in enumerate(motion.channels) if _is_rotation(c)]
    info = {
        "auto_detected_leading_calibration_frames": 0,
        "auto_detection": "none",
        "auto_detection_reason": "",
        "auto_detection_rule": AUTO_DETECT_RULE,
    }
    if n < 2 or not rot_idx:
        info["auto_detection_reason"] = "fewer than 2 motion rows or no rotation channels"
        return info
    nr = len(rot_idx)

    def rest_fraction(row):
        return sum(1 for k in rot_idx if _angle_diff(row[k], 0.0) <= REST_POSE_TOL_DEG) / nr

    def same_fraction(a, b, tol):
        return sum(1 for k in rot_idx if _angle_diff(a[k], b[k]) <= tol) / nr

    def changed_fraction(a, b):
        return sum(1 for k in rot_idx if _angle_diff(a[k], b[k]) > JUMP_CHANNEL_DEG) / nr

    block = 0
    rest_fractions = []
    while block < n:
        rf = rest_fraction(rows[block])
        if rf < REST_POSE_MIN_FRACTION:
            break
        if block > 0 and same_fraction(rows[block], rows[0], BLOCK_SAME_TOL_DEG) < BLOCK_SAME_MIN_FRACTION:
            break
        rest_fractions.append(round(rf, 4))
        block += 1
    info["leading_rest_pose_rows"] = block
    if block == 0:
        info["auto_detection_reason"] = "row 0 is not a rest / T-pose frame"
        return info
    if block >= n:
        info["auto_detection_reason"] = "every row is a rest / T-pose frame; nothing trimmed"
        return info
    jump = changed_fraction(rows[block], rows[block - 1])
    steps = [changed_fraction(rows[i + 1], rows[i]) for i in range(block, min(n - 1, block + MOTION_WINDOW))]
    typical = statistics.median(steps) if steps else 0.0
    info["jump_changed_channel_fraction"] = round(jump, 4)
    info["typical_motion_changed_channel_fraction"] = round(typical, 4)
    if jump >= JUMP_MIN_FRACTION and jump >= JUMP_RATIO * typical:
        info.update(
            auto_detected_leading_calibration_frames=block,
            auto_detection="leading_rest_pose_block_followed_by_channel_jump",
            auto_detection_reason=(
                f"source rows 0-{block - 1} are rest / T-pose frames"
                + (" near-identical to row 0" if block > 1 else "")
                + f"; {jump:.1%} of rotation channels change by > {JUMP_CHANNEL_DEG:g} deg from source row "
                f"{block - 1} to {block} (typical motion step: {typical:.1%})"
            ),
        )
        return info
    info["auto_detection_reason"] = (
        f"{block} leading rest / T-pose row(s) found, but the step to source row {block} is not a "
        f"discontinuity ({jump:.1%} of rotation channels changed; typical motion step {typical:.1%})"
    )
    return info


def resolve_calibration_scope(
    motion: BVHMotion,
    skip_calibration_frame: bool = False,
    keep_calibration_frames: bool = False,
) -> dict:
    """Decide which leading rows are excluded.

    Default (auto): exclude the automatically detected leading calibration block.
    keep_calibration_frames=True: analyse all rows.
    skip_calibration_frame=True: legacy manual option, exclude row 0 only if the
    row-0 detector flags it.
    """
    if skip_calibration_frame and keep_calibration_frames:
        raise ValueError("--skip-calibration-frame and --keep-calibration-frames cannot be combined")
    row0 = detect_calibration_frame(motion)
    auto = detect_leading_calibration_frames(motion)
    detected = auto["auto_detected_leading_calibration_frames"]
    if keep_calibration_frames:
        mode, first = "keep_all_rows", 0
    elif skip_calibration_frame:
        mode = "manual_skip_row0"
        first = 1 if row0["row0_likely_prepended_calibration_frame"] else 0
    else:
        mode, first = "auto", detected
    out = {
        "calibration_mode": mode,
        "first": first,
        "excluded_count": first,
        **row0,
        **auto,
    }
    if skip_calibration_frame and first == 0:
        out["note"] = "--skip-calibration-frame requested but row 0 was not flagged; no row removed"
    return out


def export_rows(
    motion: BVHMotion,
    skip_calibration_frame: bool = False,
    keep_calibration_frames: bool = False,
):
    """Return (records, metadata). Each record keeps the original source row index.

    Default: automatic detection (exclude the detected leading calibration rows).
    """
    scope = resolve_calibration_scope(motion, skip_calibration_frame, keep_calibration_frames)
    first = scope["first"]
    exclude = first > 0
    records = []
    for src in range(first, len(motion.rows)):
        records.append(
            {
                "source_frame": src,
                "time_s": round((src - first) * motion.frame_time, 6),
                "values": motion.rows[src],
            }
        )
    meta = {
        "frame_time_s": motion.frame_time,
        "source_rows": len(motion.rows),
        "exported_rows": len(records),
        "skip_calibration_frame_requested": bool(skip_calibration_frame),
        "keep_calibration_frames_requested": bool(keep_calibration_frames),
        "calibration_mode": scope["calibration_mode"],
        "calibration_frame_excluded": exclude,
        "excluded_leading_rows": first,
        "first_exported_source_frame": first,
        "time_origin": (
            f"time_s = 0.0 at source_frame {first} (first motion row)"
            if exclude
            else "time_s = 0.0 at source_frame 0"
        ),
        **{k: v for k, v in scope.items() if k not in ("first", "excluded_count", "calibration_mode", "note")},
    }
    if "note" in scope:
        meta["note"] = scope["note"]
    return records, meta


def _r2(x: float) -> float:
    """Round to 2 decimals and normalise -0.0 to 0.0."""
    v = round(float(x), 2)
    return 0.0 if v == 0 else v


def raw_euler_range_summary(motion: BVHMotion) -> list:
    """Raw Euler channel ranges for all rows and for motion rows (detected leading rows excluded)."""
    start = detect_leading_calibration_frames(motion)["auto_detected_leading_calibration_frames"]
    out = []
    for k, name in enumerate(motion.channels):
        if not _is_rotation(name):
            continue
        joint, channel = name.rsplit(".", 1)
        allv = [r[k] for r in motion.rows]
        motv = [r[k] for r in motion.rows[start:]]
        a_min, a_max = min(allv), max(allv)
        m_min, m_max = min(motv), max(motv)
        out.append(
            {
                "joint": joint,
                "channel": channel,
                "value_type": "raw_euler_channel_deg",
                "all_rows_count": len(allv),
                "all_rows_min_deg": _r2(a_min),
                "all_rows_max_deg": _r2(a_max),
                "all_rows_range_deg": _r2(a_max - a_min),
                "motion_rows_count": len(motv),
                "motion_rows_first_source_frame": start,
                "motion_rows_min_deg": _r2(m_min),
                "motion_rows_max_deg": _r2(m_max),
                "motion_rows_range_deg": _r2(m_max - m_min),
                "range_changes_without_row0": _r2(a_max - a_min) != _r2(m_max - m_min),
            }
        )
    return out


def vertical_rise_events(
    motion: BVHMotion,
    channel: str = "Hips.Yposition",
    unit_scale: float = 0.056444,
    baseline_frames: int = 60,
    start_threshold_m: float = 0.05,
    end_threshold_m: float = 0.02,
    smooth_window_s: float = 0.2,
    exclude_calibration_frame: bool = False,
    first_source_frame=None,
) -> dict:
    """Rise-and-return events on one vertical channel (descriptive only).

    Same method as the published jump example: Gaussian smoothing (0.2 s window),
    baseline = median of the first ``baseline_frames`` rows of the analysed scope,
    event starts above baseline + 0.05 m and ends below baseline + 0.02 m.
    Frame numbers are reported as the original BVH source row index; seconds are
    counted from the first analysed row (0.0 at source row 0, or at source row 1
    when the flagged calibration frame is excluded). ``first_source_frame``
    overrides the start row, for example with the automatically detected count.
    """
    det = detect_calibration_frame(motion)
    exclude = bool(exclude_calibration_frame and det["row0_likely_prepended_calibration_frame"])
    first = 1 if exclude else 0
    if first_source_frame is not None:
        # Explicit start row (used for the automatically detected leading block).
        first = int(first_source_frame)
        exclude = first > 0
    k = motion.channels.index(channel)
    values = [r[k] * unit_scale for r in motion.rows[first:]]
    fps = 1.0 / motion.frame_time
    window = int(smooth_window_s * fps / 2) * 2 + 1
    half = window // 2
    smooth = values.copy()
    if window > 1 and len(values) >= window:
        weights = [math.exp(-(i * i) / (window / 4)) for i in range(-half, half + 1)]
        wsum = sum(weights)
        for i in range(half, len(values) - half):
            smooth[i] = sum(v * w for v, w in zip(values[i - half : i + half + 1], weights)) / wsum
    baseline = statistics.median(smooth[:baseline_frames])
    start = peak = None
    events = []
    for i, value in enumerate(smooth[baseline_frames:], start=baseline_frames):
        if start is None and value > baseline + start_threshold_m:
            start = peak = i
        elif start is not None:
            if value > smooth[peak]:
                peak = i
            if value < baseline + end_threshold_m:
                events.append((start, peak, i, (smooth[peak] - baseline) * 100.0))
                start = peak = None
    ft = motion.frame_time
    return {
        "channel": channel,
        "unit_scale_m_per_unit": unit_scale,
        "calibration_frame_excluded": exclude,
        "analysed_rows": len(values),
        "first_analysed_source_frame": first,
        "baseline_m": round(baseline, 4),
        "events": [
            {
                "event": n,
                "start_source_frame": s + first,
                "peak_source_frame": p + first,
                "end_source_frame": e + first,
                "start_seconds": round(s * ft, 4),
                "peak_seconds": round(p * ft, 4),
                "end_seconds": round(e * ft, 4),
                "duration_seconds": round((e - s) * ft, 4),
                "displacement_cm": round(rise, 3),
            }
            for n, (s, p, e, rise) in enumerate(events, start=1)
        ],
    }


def write_channels_csv(path, motion: BVHMotion, records: list) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["frame", "source_frame", "time_s", *motion.channels])
        for rec in records:
            w.writerow([rec["source_frame"], rec["source_frame"], rec["time_s"], *rec["values"]])


def write_summary_csv(path, summary: list) -> None:
    with open(path, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(summary[0].keys()))
        w.writeheader()
        w.writerows(summary)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("bvh", type=Path)
    ap.add_argument("--out-dir", type=Path, required=True)
    ap.add_argument("--prefix", default=None, help="output file prefix (default: BVH stem)")
    ap.add_argument(
        "--events-channel",
        default=None,
        help="also report rise-and-return events on this vertical channel (e.g. Hips.Yposition), "
        "for all rows and, if row 0 is flagged, for motion rows",
    )
    ap.add_argument("--unit-scale", type=float, default=0.056444, help="metres per position unit")
    ap.add_argument(
        "--skip-calibration-frame",
        action="store_true",
        help="legacy manual option: exclude row 0 if it is flagged as a likely prepended "
        "calibration frame; time_s then starts at 0.0 on source_frame 1",
    )
    ap.add_argument(
        "--keep-calibration-frames",
        action="store_true",
        help="disable automatic detection and keep every row (the default before automatic detection)",
    )
    args = ap.parse_args(argv)
    if args.skip_calibration_frame and args.keep_calibration_frames:
        ap.error("--skip-calibration-frame and --keep-calibration-frames cannot be combined")
    motion = parse_bvh(args.bvh)
    prefix = args.prefix or args.bvh.stem
    args.out_dir.mkdir(parents=True, exist_ok=True)
    records, meta = export_rows(motion, args.skip_calibration_frame, args.keep_calibration_frames)
    meta["input_file"] = args.bvh.name
    mode = meta["calibration_mode"]
    if mode == "keep_all_rows":
        suffix = "all_rows"
    elif mode == "manual_skip_row0":
        suffix = "motion_rows" if meta["calibration_frame_excluded"] else "all_rows"
    else:
        suffix = "auto"
    if meta["calibration_frame_excluded"] and mode != "auto":
        write_channels_csv(args.out_dir / f"{prefix}_channels_motion_rows.csv", motion, records)
    if mode == "auto":
        write_channels_csv(args.out_dir / f"{prefix}_channels_auto.csv", motion, records)
    write_summary_csv(args.out_dir / f"{prefix}_raw_euler_ranges.csv", raw_euler_range_summary(motion))
    (args.out_dir / f"{prefix}_calibration_frame_{suffix}.json").write_text(
        json.dumps(meta, indent=2) + "\n", encoding="utf-8"
    )
    if args.events_channel:
        ev = {"all_rows": vertical_rise_events(motion, args.events_channel, args.unit_scale)}
        if meta["row0_likely_prepended_calibration_frame"]:
            ev["motion_rows"] = vertical_rise_events(
                motion, args.events_channel, args.unit_scale, exclude_calibration_frame=True
            )
        detected = meta["auto_detected_leading_calibration_frames"]
        ev["auto_detected_motion_rows"] = vertical_rise_events(
            motion, args.events_channel, args.unit_scale, first_source_frame=detected
        )
        (args.out_dir / f"{prefix}_vertical_rise_events_both_scopes.json").write_text(
            json.dumps(ev, indent=2) + "\n", encoding="utf-8"
        )
        meta["vertical_rise_events"] = ev
    print(
        f"Automatic detection: {meta['auto_detected_leading_calibration_frames']} leading calibration "
        f"frame(s) ({meta['auto_detection']}). Mode: {meta['calibration_mode']}; "
        f"excluded leading rows: {meta['excluded_leading_rows']}; analysed rows: {meta['exported_rows']} "
        f"of {meta['source_rows']}; first analysed source_frame: {meta['first_exported_source_frame']}.",
        file=sys.stderr,
    )
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

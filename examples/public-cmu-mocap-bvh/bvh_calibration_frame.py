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
  * exports the raw motion channels with the original source row index (frame and source_frame, both equal to the 0-based row index in the BVH MOTION block)
    (source_frame) preserved;
  * by default keeps every row (same rows as a plain export); with
    --skip-calibration-frame it drops row 0 when it was flagged and starts
    time_s at 0.0 on the first motion row;
  * writes a raw-Euler-channel range summary that reports both scopes
    (all rows, and motion rows excluding a flagged row 0).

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


def export_rows(motion: BVHMotion, skip_calibration_frame: bool = False):
    """Return (records, metadata). Each record keeps the original source row index."""
    det = detect_calibration_frame(motion)
    flagged = det["row0_likely_prepended_calibration_frame"]
    exclude = bool(skip_calibration_frame and flagged)
    first = 1 if exclude else 0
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
        "calibration_frame_excluded": exclude,
        "first_exported_source_frame": first,
        "time_origin": (
            f"time_s = 0.0 at source_frame {first} (first motion row)"
            if exclude
            else "time_s = 0.0 at source_frame 0"
        ),
        **det,
    }
    if skip_calibration_frame and not flagged:
        meta["note"] = "--skip-calibration-frame requested but row 0 was not flagged; no row removed"
    return records, meta


def _r2(x: float) -> float:
    """Round to 2 decimals and normalise -0.0 to 0.0."""
    v = round(float(x), 2)
    return 0.0 if v == 0 else v


def raw_euler_range_summary(motion: BVHMotion) -> list:
    """Raw Euler channel ranges for all rows and for motion rows (row 0 excluded if flagged)."""
    det = detect_calibration_frame(motion)
    start = 1 if det["row0_likely_prepended_calibration_frame"] else 0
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
) -> dict:
    """Rise-and-return events on one vertical channel (descriptive only).

    Same method as the published jump example: Gaussian smoothing (0.2 s window),
    baseline = median of the first ``baseline_frames`` rows of the analysed scope,
    event starts above baseline + 0.05 m and ends below baseline + 0.02 m.
    Frame numbers are reported as the original BVH source row index; seconds are
    counted from the first analysed row (0.0 at source row 0, or at source row 1
    when the flagged calibration frame is excluded).
    """
    det = detect_calibration_frame(motion)
    exclude = bool(exclude_calibration_frame and det["row0_likely_prepended_calibration_frame"])
    first = 1 if exclude else 0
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
        help="exclude row 0 if it is flagged as a likely prepended calibration frame; "
        "time_s then starts at 0.0 on source_frame 1",
    )
    args = ap.parse_args(argv)
    motion = parse_bvh(args.bvh)
    prefix = args.prefix or args.bvh.stem
    args.out_dir.mkdir(parents=True, exist_ok=True)
    records, meta = export_rows(motion, args.skip_calibration_frame)
    meta["input_file"] = args.bvh.name
    suffix = "motion_rows" if meta["calibration_frame_excluded"] else "all_rows"
    if meta["calibration_frame_excluded"]:
        write_channels_csv(args.out_dir / f"{prefix}_channels_motion_rows.csv", motion, records)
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
        (args.out_dir / f"{prefix}_vertical_rise_events_both_scopes.json").write_text(
            json.dumps(ev, indent=2) + "\n", encoding="utf-8"
        )
        meta["vertical_rise_events"] = ev
    print(json.dumps(meta, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())

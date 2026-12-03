#!/usr/bin/env python3
"""
Draft proof pipeline for a Noitom Perception Neuron squat BVH.

Two clearly separated stages:

1. Skill-equivalent export (documented behaviour of
   "BVH Motion Channel CSV Exporter", Agensi, Dariusz Mosler).
   Reimplemented from the public listing / SKILL.md only.
   The paid skill files were not purchased, downloaded, or copied.
   Output: frame index, time in seconds, raw motion channels in file order.
   Rotations stay Euler channel values in degrees — not anatomical angles.

2. Supplementary analysis (NOT part of the paid skill):
   forward kinematics, knee/hip/ankle segment angles, squat-rep detection,
   left/right comparison, and plots.

Requires Python 3.10+. Stage 1 uses only the standard library.
Stage 2 uses numpy and matplotlib (see the venv in ../.venv).

Usage (from anywhere):
  /path/to/python analyze_bvh_squat.py --input squat.bvh --outdir ...
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
from dataclasses import dataclass, field
from pathlib import Path

# ---------------------------------------------------------------------------
# Stage 1 — BVH parse + raw channel export (stdlib only)
# ---------------------------------------------------------------------------


@dataclass
class Joint:
    name: str
    parent: str | None
    offset: tuple[float, float, float]
    channels: list[str]
    chan_index: list[int]
    children: list[str] = field(default_factory=list)
    end_offset: tuple[float, float, float] | None = None


@dataclass
class BvhData:
    joints: list[Joint]
    joints_by_name: dict[str, Joint]
    channel_names: list[str]
    motion: list[list[float]]
    n_frames_header: int
    frame_time: float
    hierarchy_text: str
    motion_header_lines: list[str]


def parse_bvh(path: Path) -> BvhData:
    text = path.read_text(encoding="utf-8", errors="replace")
    if "HIERARCHY" not in text:
        raise ValueError(f"{path} has no HIERARCHY section")
    if "MOTION" not in text:
        raise ValueError(f"{path} has no MOTION section")
    hierarchy_text, motion_text = text.split("MOTION", 1)

    joints: list[Joint] = []
    stack: list[Joint] = []
    channel_names: list[str] = []
    pending_end = False

    for raw in hierarchy_text.splitlines():
        line = raw.strip()
        if line.startswith("ROOT ") or line.startswith("JOINT "):
            name = line.split(None, 1)[1].strip()
            node = Joint(
                name=name,
                parent=stack[-1].name if stack else None,
                offset=(0.0, 0.0, 0.0),
                channels=[],
                chan_index=[],
            )
            if stack:
                stack[-1].children.append(name)
            joints.append(node)
            stack.append(node)
        elif line.startswith("OFFSET"):
            parts = line.split()
            if len(parts) < 4:
                raise ValueError(f"Bad OFFSET: {line}")
            xyz = (float(parts[1]), float(parts[2]), float(parts[3]))
            if not stack:
                raise ValueError("OFFSET with no joint")
            if pending_end:
                stack[-1].end_offset = xyz
            else:
                stack[-1].offset = xyz
        elif line.startswith("CHANNELS"):
            parts = line.split()
            n = int(parts[1])
            chans = parts[2 : 2 + n]
            if len(chans) != n:
                raise ValueError(f"Bad CHANNELS: {line}")
            start = len(channel_names)
            stack[-1].channels = chans
            stack[-1].chan_index = list(range(start, start + n))
            for c in chans:
                channel_names.append(f"{stack[-1].name}_{c}")
        elif line.startswith("End Site"):
            pending_end = True
        elif line == "}":
            if pending_end:
                pending_end = False
            elif stack:
                stack.pop()

    if not joints:
        raise ValueError("No joints parsed from HIERARCHY")

    mot_lines = [ln.strip() for ln in motion_text.splitlines() if ln.strip()]
    n_frames_header = -1
    frame_time = None
    data_start = 0
    motion_header_lines: list[str] = []
    for i, ln in enumerate(mot_lines):
        low = ln.lower()
        if low.startswith("frames:"):
            n_frames_header = int(ln.split(":", 1)[1].strip())
            motion_header_lines.append(ln)
        elif low.startswith("frame time:"):
            frame_time = float(ln.split(":", 1)[1].strip())
            motion_header_lines.append(ln)
            data_start = i + 1
            break
        else:
            motion_header_lines.append(ln)
    if frame_time is None or frame_time <= 0:
        raise ValueError("Missing or invalid Frame Time")

    nchan = len(channel_names)
    motion: list[list[float]] = []
    for i, ln in enumerate(mot_lines[data_start:]):
        vals = [float(x) for x in ln.split()]
        if len(vals) != nchan:
            raise ValueError(
                f"Frame {i}: expected {nchan} channels, got {len(vals)}"
            )
        motion.append(vals)

    if not motion:
        raise ValueError("MOTION section has no frame rows")
    if n_frames_header != -1 and n_frames_header != len(motion):
        print(
            f"WARNING: header Frames: {n_frames_header} != data rows {len(motion)}",
            file=sys.stderr,
        )

    joints_by_name = {j.name: j for j in joints}
    return BvhData(
        joints=joints,
        joints_by_name=joints_by_name,
        channel_names=channel_names,
        motion=motion,
        n_frames_header=n_frames_header,
        frame_time=frame_time,
        hierarchy_text=hierarchy_text if hierarchy_text.endswith("\n") else hierarchy_text + "\n",
        motion_header_lines=motion_header_lines,
    )


def write_raw_channel_csv(data: BvhData, out_path: Path, overwrite: bool = False) -> None:
    """Skill-equivalent export: frame, time_s, raw channels in file order."""
    if out_path.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite {out_path}")
    header = ["frame_index", "time_s", *data.channel_names]
    dt = data.frame_time
    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for i, row in enumerate(data.motion):
            w.writerow([i, f"{i * dt:.6f}", *[f"{v:.6f}" for v in row]])


def write_trimmed_bvh(
    data: BvhData, start: int, end: int, out_path: Path, overwrite: bool = False
) -> int:
    """Write frames [start, end] inclusive, with an updated Frames count."""
    if out_path.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite {out_path}")
    if start < 0 or end >= len(data.motion) or start > end:
        raise ValueError(f"Bad frame range {start}-{end}")
    n = end - start + 1
    with out_path.open("w", encoding="utf-8") as f:
        f.write(data.hierarchy_text)
        if not data.hierarchy_text.endswith("\n"):
            f.write("\n")
        f.write("MOTION\n")
        f.write(f"Frames: {n}\n")
        f.write(f"Frame Time: {data.frame_time:.6f}\n")
        for row in data.motion[start : end + 1]:
            f.write(" ".join(f"{v:.6f}" for v in row) + "\n")
    return n


# ---------------------------------------------------------------------------
# Stage 2 — forward kinematics and angles (numpy / matplotlib)
# ---------------------------------------------------------------------------

def _require_numpy():
    try:
        import numpy as np  # noqa: F401
    except ImportError as e:
        raise SystemExit(
            "Stage 2 needs numpy and matplotlib. "
            "Use proof/.venv/bin/python after creating that venv."
        ) from e
    return __import__("numpy")


def rotation_matrix_xyz_channels(channels: list[str], values: list[float]):
    """Compose Euler rotations in CHANNELS order as R = R @ M.

    For the usual Axis Studio / Perception Neuron order
    Xrotation Yrotation Zrotation this is R = Rx @ Ry @ Rz
    (column vectors; Z applied first). Validated on this file:
    the opposite composition gave a large L/R knee-flexion split
    at the squat bottom; this order keeps L and R close.
    """
    import numpy as np

    R = np.eye(3)
    val_by_ch = dict(zip(channels, values))
    for ch in channels:
        if not ch.endswith("rotation"):
            continue
        a = math.radians(val_by_ch[ch])
        c, s = math.cos(a), math.sin(a)
        if ch == "Xrotation":
            M = np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])
        elif ch == "Yrotation":
            M = np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])
        elif ch == "Zrotation":
            M = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
        else:
            raise ValueError(f"Unknown rotation channel {ch}")
        R = R @ M
    return R


def forward_kinematics(data: BvhData, frame: int) -> dict[str, "object"]:
    import numpy as np

    row = data.motion[frame]
    world_pos: dict[str, object] = {}
    world_rot: dict[str, object] = {}

    def rec(joint: Joint) -> None:
        vals = [row[i] for i in joint.chan_index]
        if any(c.endswith("position") for c in joint.channels):
            t = [0.0, 0.0, 0.0]
            for c, v in zip(joint.channels, vals):
                if c == "Xposition":
                    t[0] = v
                elif c == "Yposition":
                    t[1] = v
                elif c == "Zposition":
                    t[2] = v
            t = np.array(t, dtype=float)
        else:
            t = np.array(joint.offset, dtype=float)
        Rloc = (
            rotation_matrix_xyz_channels(joint.channels, vals)
            if joint.channels
            else np.eye(3)
        )
        if joint.parent is None:
            world_rot[joint.name] = Rloc
            world_pos[joint.name] = t
        else:
            Rp = world_rot[joint.parent]
            world_rot[joint.name] = Rp @ Rloc
            world_pos[joint.name] = world_pos[joint.parent] + Rp @ t
        for child in joint.children:
            rec(data.joints_by_name[child])
        if joint.end_offset is not None:
            world_pos[joint.name + "_End"] = world_pos[joint.name] + world_rot[
                joint.name
            ] @ np.array(joint.end_offset, dtype=float)

    rec(data.joints[0])
    return world_pos


def _angle_between(a, b) -> float:
    import numpy as np

    na = np.linalg.norm(a)
    nb = np.linalg.norm(b)
    if na < 1e-9 or nb < 1e-9:
        return float("nan")
    c = float(np.clip(np.dot(a, b) / (na * nb), -1.0, 1.0))
    return math.degrees(math.acos(c))


def knee_flexion(hip, knee, ankle) -> float:
    """0° = segments collinear (straight). Increases as the knee bends."""
    thigh = knee - hip
    shank = ankle - knee
    interior = _angle_between(-thigh, shank)  # ~180° when standing
    return 180.0 - interior


def hip_flexion(hips, spine, hip_joint, knee) -> float:
    """Angle between trunk (Hips→Spine) and thigh, 0° when they are aligned."""
    trunk = spine - hips
    thigh = knee - hip_joint
    return _angle_between(trunk, -thigh)


def ankle_included(knee, ankle, toe) -> float:
    """Included angle at the ankle between shank and foot-end vector.

    In this Perception Neuron skeleton the foot End Site is
    (0, -10, 15.12), so the T-pose included angle is ~123.5°, not 90°.
    """
    shank = ankle - knee
    foot = toe - ankle
    return _angle_between(-shank, foot)


def detect_squat_reps(hip_y, dt: float, stand_y: float, drop_cm: float = 15.0, min_sep_s: float = 1.5):
    """Local minima of a lightly smoothed hip-Y trace, at least drop_cm below standing."""
    import numpy as np

    n = len(hip_y)
    w = 7
    kernel = np.ones(w) / w
    smoothed = np.convolve(hip_y, kernel, mode="same")
    thr = stand_y - drop_cm
    min_sep = max(1, int(min_sep_s / dt))
    mins: list[int] = []
    for i in range(1, n - 1):
        if smoothed[i] <= smoothed[i - 1] and smoothed[i] <= smoothed[i + 1] and hip_y[i] < thr:
            if not mins or i - mins[-1] >= min_sep:
                mins.append(i)
            elif hip_y[i] < hip_y[mins[-1]]:
                mins[-1] = i
    return mins


def standing_bounds(hip_y, peak: int, stand_level: float, dt: float, margin_s: float = 0.4):
    """Frame window from a short standing margin before descent to after ascent."""
    n = len(hip_y)
    pre = peak
    while pre > 0 and hip_y[pre] < stand_level:
        pre -= 1
    post = peak
    while post < n - 1 and hip_y[post] < stand_level:
        post += 1
    margin = int(margin_s / dt)
    start = max(0, pre - margin)
    end = min(n - 1, post + margin)
    return start, end


def compute_angles(data: BvhData):
    import numpy as np

    n = len(data.motion)
    dt = data.frame_time
    names = {c: i for i, c in enumerate(data.channel_names)}
    if "Hips_Yposition" not in names:
        raise ValueError("No Hips_Yposition channel")

    hip_y = np.array([row[names["Hips_Yposition"]] for row in data.motion], dtype=float)
    t = np.arange(n) * dt

    knee_l = np.full(n, np.nan)
    knee_r = np.full(n, np.nan)
    hip_l = np.full(n, np.nan)
    hip_r = np.full(n, np.nan)
    ank_l = np.full(n, np.nan)
    ank_r = np.full(n, np.nan)
    len_r_thigh = np.full(n, np.nan)
    len_r_shank = np.full(n, np.nan)
    len_l_thigh = np.full(n, np.nan)
    len_l_shank = np.full(n, np.nan)

    needed = [
        "Hips",
        "Spine",
        "RightUpLeg",
        "RightLeg",
        "RightFoot",
        "RightFoot_End",
        "LeftUpLeg",
        "LeftLeg",
        "LeftFoot",
        "LeftFoot_End",
    ]
    for f in range(n):
        pos = forward_kinematics(data, f)
        missing = [k for k in needed if k not in pos]
        if missing:
            raise ValueError(f"FK missing {missing} at frame {f}")
        hips, spine = pos["Hips"], pos["Spine"]
        ru, rl, rf, rte = pos["RightUpLeg"], pos["RightLeg"], pos["RightFoot"], pos["RightFoot_End"]
        lu, ll, lf, lte = pos["LeftUpLeg"], pos["LeftLeg"], pos["LeftFoot"], pos["LeftFoot_End"]
        knee_r[f] = knee_flexion(ru, rl, rf)
        knee_l[f] = knee_flexion(lu, ll, lf)
        hip_r[f] = hip_flexion(hips, spine, ru, rl)
        hip_l[f] = hip_flexion(hips, spine, lu, ll)
        ank_r[f] = ankle_included(rl, rf, rte)
        ank_l[f] = ankle_included(ll, lf, lte)
        len_r_thigh[f] = float(np.linalg.norm(rl - ru))
        len_r_shank[f] = float(np.linalg.norm(rf - rl))
        len_l_thigh[f] = float(np.linalg.norm(ll - lu))
        len_l_shank[f] = float(np.linalg.norm(lf - ll))
        if f % 1000 == 0 and f:
            print(f"  FK {f}/{n}", file=sys.stderr)

    return {
        "t": t,
        "hip_y": hip_y,
        "knee_l": knee_l,
        "knee_r": knee_r,
        "hip_l": hip_l,
        "hip_r": hip_r,
        "ank_l": ank_l,
        "ank_r": ank_r,
        "len_r_thigh": len_r_thigh,
        "len_r_shank": len_r_shank,
        "len_l_thigh": len_l_thigh,
        "len_l_shank": len_l_shank,
    }


def build_rep_table(angles, dt: float, stand_y: float):
    import numpy as np

    mins = detect_squat_reps(angles["hip_y"], dt, stand_y)
    hip_y = angles["hip_y"]
    win = max(1, int(0.4 / dt))
    rows = []
    for i, peak in enumerate(mins, start=1):
        a, b = max(0, peak - win), min(len(hip_y), peak + win + 1)
        pr = a + int(np.argmax(angles["knee_r"][a:b]))
        pl = a + int(np.argmax(angles["knee_l"][a:b]))
        hr = a + int(np.argmax(angles["hip_r"][a:b]))
        hl = a + int(np.argmax(angles["hip_l"][a:b]))
        ar = a + int(np.argmin(angles["ank_r"][a:b]))
        al = a + int(np.argmin(angles["ank_l"][a:b]))
        start, end = standing_bounds(hip_y, peak, stand_y - 5.0, dt)
        rows.append(
            {
                "rep": i,
                "bottom_frame": peak,
                "bottom_time_s": peak * dt,
                "start_frame": start,
                "end_frame": end,
                "min_hips_y_cm": float(hip_y[peak]),
                "drop_from_stand_cm": float(stand_y - hip_y[peak]),
                "peak_knee_r_deg": float(angles["knee_r"][pr]),
                "peak_knee_r_time_s": pr * dt,
                "peak_knee_l_deg": float(angles["knee_l"][pl]),
                "peak_knee_l_time_s": pl * dt,
                "peak_knee_abs_diff_deg": abs(float(angles["knee_r"][pr] - angles["knee_l"][pl])),
                "peak_hip_r_deg": float(angles["hip_r"][hr]),
                "peak_hip_l_deg": float(angles["hip_l"][hl]),
                "min_ankle_incl_r_deg": float(angles["ank_r"][ar]),
                "min_ankle_incl_l_deg": float(angles["ank_l"][al]),
            }
        )
    return rows


def write_angles_csv(angles, reps, dt: float, out_path: Path, overwrite: bool = False,
                     ankle_stand_l: float = 0.0, ankle_stand_r: float = 0.0) -> None:
    if out_path.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite {out_path}")
    n = len(angles["t"])
    # map frame -> rep id if inside that rep's start-end window; later reps win on overlap
    rep_of = [""] * n
    for r in reps:
        for f in range(r["start_frame"], r["end_frame"] + 1):
            rep_of[f] = str(r["rep"])
    header = [
        "frame_index",
        "time_s",
        "rep_id",
        "hips_y_cm",
        "knee_flexion_L_deg",
        "knee_flexion_R_deg",
        "hip_flexion_L_deg",
        "hip_flexion_R_deg",
        "ankle_included_L_deg",
        "ankle_included_R_deg",
        "ankle_df_from_stand_L_deg",
        "ankle_df_from_stand_R_deg",
    ]
    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for i in range(n):
            w.writerow(
                [
                    i,
                    f"{angles['t'][i]:.6f}",
                    rep_of[i],
                    f"{angles['hip_y'][i]:.6f}",
                    f"{angles['knee_l'][i]:.6f}",
                    f"{angles['knee_r'][i]:.6f}",
                    f"{angles['hip_l'][i]:.6f}",
                    f"{angles['hip_r'][i]:.6f}",
                    f"{angles['ank_l'][i]:.6f}",
                    f"{angles['ank_r'][i]:.6f}",
                    f"{(ankle_stand_l - angles['ank_l'][i]):.6f}",
                    f"{(ankle_stand_r - angles['ank_r'][i]):.6f}",
                ]
            )


def write_reps_csv(reps, out_path: Path, overwrite: bool = False) -> None:
    if out_path.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite {out_path}")
    if not reps:
        out_path.write_text("rep\n", encoding="utf-8")
        return
    header = list(reps[0].keys())
    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header)
        w.writeheader()
        for r in reps:
            row = dict(r)
            for k, v in row.items():
                if isinstance(v, float):
                    row[k] = f"{v:.6f}"
            w.writerow(row)


def make_plots(angles, reps, stand_y: float, out_dir: Path, overwrite: bool = False) -> tuple[Path, Path]:
    import matplotlib.pyplot as plt
    import matplotlib as mpl
    import numpy as np

    p1 = out_dir / "knee_angle_over_time.png"
    p2 = out_dir / "knee_angle_left_vs_right.png"
    for p in (p1, p2):
        if p.exists() and not overwrite:
            raise FileExistsError(f"Refusing to overwrite {p}")

    t = angles["t"]
    # typography
    mpl.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.titlesize": 13,
        "axes.labelsize": 11,
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linewidth": 0.6,
        "axes.spines.top": False,
        "axes.spines.right": False,
    })
    col_l = "#1f4e79"
    col_r = "#c45911"

    fig, ax = plt.subplots(figsize=(11.5, 5.2), dpi=140)
    ax.plot(t, angles["knee_l"], color=col_l, lw=1.3, label="Left knee flexion")
    ax.plot(t, angles["knee_r"], color=col_r, lw=1.3, label="Right knee flexion")
    # standing reference
    ax.axhline(0, color="#888888", lw=0.7, ls=":")
    for r in reps:
        ax.axvspan(t[r["start_frame"]], t[r["end_frame"]], color="#9dc3e6", alpha=0.22, zorder=0)
        ax.axvline(r["bottom_time_s"], color="#5b9bd5", lw=0.8, ls="--", alpha=0.7)
        ax.scatter(
            [r["peak_knee_l_time_s"], r["peak_knee_r_time_s"]],
            [r["peak_knee_l_deg"], r["peak_knee_r_deg"]],
            c=[col_l, col_r],
            s=22,
            zorder=5,
            edgecolors="white",
            linewidths=0.4,
        )
        ax.text(
            r["bottom_time_s"],
            max(r["peak_knee_l_deg"], r["peak_knee_r_deg"]) + 4,
            f"R{r['rep']}",
            ha="center",
            va="bottom",
            fontsize=8,
            color="#333333",
        )
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Knee flexion (deg)")
    ax.set_title("Knee flexion over time — bodyweight squat (supplementary analysis, not the paid skill)")
    ax.legend(loc="upper left", frameon=False)
    ax.set_xlim(t[0], t[-1])
    ymax = max(float(np.nanmax(angles["knee_l"])), float(np.nanmax(angles["knee_r"])))
    ax.set_ylim(min(-5, float(np.nanmin(angles["knee_l"])) - 3), ymax + 18)
    fig.tight_layout()
    fig.savefig(p1, dpi=140)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(11.5, 5.2), dpi=140)
    ax.plot(t, angles["knee_l"], color=col_l, lw=1.3, label="Left")
    ax.plot(t, angles["knee_r"], color=col_r, lw=1.3, label="Right")
    ax.plot(t, np.abs(angles["knee_l"] - angles["knee_r"]), color="#7f7f7f", lw=1.0, ls="--", label="|Left − Right|")
    ax.set_xlabel("Time (s)")
    ax.set_ylabel("Knee flexion (deg)")
    ax.set_title("Left vs right knee flexion (same supplementary analysis)")
    ax.legend(loc="upper left", frameon=False)
    ax.set_xlim(t[0], t[-1])
    fig.tight_layout()
    fig.savefig(p2, dpi=140)
    plt.close(fig)
    return p1, p2


def choose_public_window(reps, hip_y, dt: float, header_bytes: int, bytes_per_frame: int, max_bytes: int = 1_000_000):
    """Prefer two complete reps if they fit under max_bytes, else one (deepest)."""
    if not reps:
        raise ValueError("No reps to trim")
    deepest = max(reps, key=lambda r: r["drop_from_stand_cm"])
    # try deepest + next, else deepest alone, else first alone
    candidates = []
    i = deepest["rep"] - 1
    if i + 1 < len(reps):
        start = reps[i]["start_frame"]
        end = reps[i + 1]["end_frame"]
        candidates.append(("two_reps_deepest_and_next", start, end))
    candidates.append(("one_rep_deepest", deepest["start_frame"], deepest["end_frame"]))
    candidates.append(("one_rep_first", reps[0]["start_frame"], reps[0]["end_frame"]))
    for label, start, end in candidates:
        n = end - start + 1
        est = header_bytes + n * bytes_per_frame
        if est <= max_bytes:
            return label, start, end, est
    # shrink the deepest window to fit, keeping the bottom centred
    budget = max(10, (max_bytes - header_bytes) // max(bytes_per_frame, 1))
    mid = deepest["bottom_frame"]
    start = max(deepest["start_frame"], mid - budget // 2)
    end = min(deepest["end_frame"], start + budget - 1)
    start = max(0, end - budget + 1)
    return "one_rep_trimmed_to_size", start, end, header_bytes + (end - start + 1) * bytes_per_frame


def write_short_report(
    path: Path,
    data: BvhData,
    input_path: Path,
    angles,
    reps,
    stand_y: float,
    ankle_stand_l: float,
    ankle_stand_r: float,
    sample_info: dict,
    plot_paths: tuple[Path, Path],
    overwrite: bool = False,
) -> None:
    import numpy as np

    if path.exists() and not overwrite:
        raise FileExistsError(f"Refusing to overwrite {path}")
    n = len(data.motion)
    dt = data.frame_time
    duration = n * dt
    fps = 1.0 / dt
    knee_r, knee_l = angles["knee_r"], angles["knee_l"]
    dR = np.abs(np.diff(knee_r))
    dL = np.abs(np.diff(knee_l))

    def bone_line(name, arr):
        return (
            f"- {name}: mean {arr.mean():.2f} cm, "
            f"min {arr.min():.2f}, max {arr.max():.2f}, "
            f"range {arr.max() - arr.min():.2f} cm"
        )

    rep_lines = []
    for r in reps:
        rep_lines.append(
            f"| {r['rep']} | {r['bottom_time_s']:.2f} | {r['min_hips_y_cm']:.1f} | "
            f"{r['drop_from_stand_cm']:.1f} | {r['peak_knee_l_deg']:.1f} | "
            f"{r['peak_knee_r_deg']:.1f} | {r['peak_knee_abs_diff_deg']:.1f} | "
            f"{r['peak_hip_l_deg']:.1f} | {r['peak_hip_r_deg']:.1f} |"
        )
    if reps:
        mean_diff = float(np.mean([r["peak_knee_abs_diff_deg"] for r in reps]))
        max_diff = float(np.max([r["peak_knee_abs_diff_deg"] for r in reps]))
        mean_l = float(np.mean([r["peak_knee_l_deg"] for r in reps]))
        mean_r = float(np.mean([r["peak_knee_r_deg"] for r in reps]))
    else:
        mean_diff = max_diff = mean_l = mean_r = float("nan")

    # end-of-trial standing window: last 2 s
    end_slice = slice(max(0, n - int(2 / dt)), n)
    text = f"""# Squat angle report (supplementary)

This report is a **supplementary analysis** of `{input_path.name}`.
It is **not** an output of the paid Agensi skill
[BVH Motion Channel CSV Exporter](https://www.agensi.io/skills/bvh-motion-channel-csv-exporter).
That skill writes raw Euler/position channels to CSV. The angles below were
computed afterwards by forward kinematics on the parsed hierarchy.

Draft for Dariusz Mosler (Biokineticum). Not a clinical report.

## Recording

- File: `{input_path.name}` ({input_path.stat().st_size:,} bytes)
- Source: Noitom Perception Neuron BVH (Axis Studio-style, 6 channels per joint)
- Date of recording (from the source folder): 13 January 2026
- Movement: bodyweight squat
- Joints: {len(data.joints)} (full body including fingers)
- Channels: {len(data.channel_names)}
- Frames: {n} (header said {data.n_frames_header})
- Frame time: {dt:.6f} s ({fps:.4f} fps, nominally 60 fps)
- Duration: {duration:.2f} s
- Position units: treated as centimetres (standing hip height ≈ {stand_y:.1f} cm)

## What was measured

- **Knee flexion:** 180° minus the included angle at the knee between thigh
  (hip→knee) and shank (knee→ankle). 0° is a straight leg.
- **Hip flexion:** included angle between the trunk (Hips→Spine) and the thigh.
  0° when trunk and thigh are aligned (as in the opening T-pose).
- **Ankle:** included angle between shank and the foot End Site vector.
  In this skeleton the End Site is offset (0, −10, 15.12), so the T-pose
  included angle is about {ankle_stand_l:.1f}° (L) / {ankle_stand_r:.1f}° (R),
  not a clinical 0° of dorsiflexion. A second column,
  `ankle_df_from_stand_*`, is that T-pose baseline minus the current
  included angle (positive when the angle tightens, as in a squat).

Euler channel values from the BVH were **not** used as joint angles.
Raw `X/Y/Zrotation` channels on this file span the full ±180° range and
would be misleading if read as flexion.

## Squat repetitions

Standing hip height was taken as the mean `Hips_Yposition` over the first
8 seconds ({stand_y:.2f} cm). A rep is a local minimum of lightly smoothed
hip height at least 15 cm below that baseline, with at least 1.5 s between
minima. Peak angles are the maxima in a ±0.4 s window around the hip minimum.

Detected reps: **{len(reps)}**.

| Rep | Bottom (s) | Min hip Y (cm) | Drop (cm) | Peak knee L (°) | Peak knee R (°) | \\|L−R\\| (°) | Peak hip L (°) | Peak hip R (°) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
{chr(10).join(rep_lines)}

Mean peak knee flexion: L {mean_l:.1f}°, R {mean_r:.1f}°.
Mean absolute L/R difference at the peaks: {mean_diff:.1f}° (max {max_diff:.1f}°).

## Sanity check

A bodyweight squat to roughly thighs-parallel often shows peak knee flexion
in a broad band around 90–120°, with a hip vertical drop on the order of a
thigh length (here about 45 cm). The deepest rep in this file drops the hips
by {max(r['drop_from_stand_cm'] for r in reps):.1f} cm and reaches about
{max(max(r['peak_knee_l_deg'], r['peak_knee_r_deg']) for r in reps):.0f}° of
knee flexion. Those numbers are plausible for an educational recording.
They are **not** a validated goniometric or laboratory gold-standard result.

## Data problems worth stating

- **Opening pose vs end pose.** Frame 0 is a clean T-pose (knee and hip
  flexion ≈ 0°). In the last 2 seconds the person is standing again
  (mean hip Y {angles['hip_y'][end_slice].mean():.1f} cm) but residual
  angles remain: mean knee L {knee_l[end_slice].mean():.1f}°, R {knee_r[end_slice].mean():.1f}°;
  mean hip L {angles['hip_l'][end_slice].mean():.1f}°, R {angles['hip_r'][end_slice].mean():.1f}°.
  That is consistent with inertial drift on a Perception Neuron capture of
  this length, not with a second squat.
- **Bone-length variation** (world distance between joints; should be nearly
  constant if only rotations were applied). The 6 position channels per joint
  allow small sliding:
  {bone_line("Right thigh", angles["len_r_thigh"])}
  {bone_line("Right shank", angles["len_r_shank"])}
  {bone_line("Left thigh", angles["len_l_thigh"])}
  {bone_line("Left shank", angles["len_l_shank"])}
- **Frame-to-frame jumps** in unsmoothed knee flexion: max |Δ| is
  {dL.max():.1f}° (L, t={dL.argmax() * dt:.2f} s) and
  {dR.max():.1f}° (R, t={dR.argmax() * dt:.2f} s).
  Count of jumps > 15°: L {(dL > 15).sum()}, R {(dR > 15).sum()}.
- **Left/right differences** at the squat bottom are mostly a few degrees
  but reach {max_diff:.1f}° on one rep. Do not treat that as a clinical
  asymmetry finding.
- **Ankle convention** depends on the End Site geometry. Use the
  from-standing column, or re-define the foot axis, before comparing to
  textbook dorsiflexion numbers.

## Limitations (please keep these on any public version)

- The BVH export has **not been tested with OpenSim**.
- Tests with **AnyBody** produced errors too large for musculoskeletal
  modelling.
- Noitom / Perception Neuron was **not reliable enough for cheap
  physiotherapy diagnostics**. It is usable for education, which is why
  this software exists.
- These angles are 3D segment angles from a single inertial capture.
  They are not clinical measurements and this is not a clinical decision
  system.

## Plots and tables

- {plot_paths[0].name}
- {plot_paths[1].name}
- `squat_joint_angles.csv`
- `squat_reps.csv`

Public sample used for a file-size-limited demonstration:
{sample_info.get("label", "")}, frames {sample_info.get("start")}–{sample_info.get("end")}
({sample_info.get("n_frames")} frames, {sample_info.get("bytes", 0):,} bytes).
"""
    path.write_text(text, encoding="utf-8")


def main() -> int:
    _require_numpy()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--outdir", type=Path, required=True)
    parser.add_argument("--sampledir", type=Path, required=True)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    inp: Path = args.input
    outdir: Path = args.outdir
    sampledir: Path = args.sampledir
    ow = args.overwrite
    outdir.mkdir(parents=True, exist_ok=True)
    sampledir.mkdir(parents=True, exist_ok=True)

    print(f"Parsing {inp} ({inp.stat().st_size:,} bytes)...")
    data = parse_bvh(inp)
    n = len(data.motion)
    dt = data.frame_time
    print(
        f"  {len(data.joints)} joints, {len(data.channel_names)} channels, "
        f"{n} frames, dt={dt:.6f} s, duration={n * dt:.2f} s"
    )

    raw_csv = outdir / "squat_raw_channels.csv"
    print(f"Writing skill-equivalent raw export {raw_csv}...")
    write_raw_channel_csv(data, raw_csv, overwrite=ow)
    print(f"  {raw_csv.stat().st_size:,} bytes")

    print("Computing supplementary forward kinematics and angles...")
    angles = compute_angles(data)
    import numpy as np

    stand_n = min(n, int(8.0 / dt))
    stand_y = float(angles["hip_y"][:stand_n].mean())
    ankle_stand_l = float(angles["ank_l"][0])
    ankle_stand_r = float(angles["ank_r"][0])
    print(f"  standing hip Y (first 8 s mean) = {stand_y:.2f} cm")
    print(f"  T-pose ankle included L/R = {ankle_stand_l:.2f}/{ankle_stand_r:.2f}°")

    reps = build_rep_table(angles, dt, stand_y)
    print(f"  detected {len(reps)} squat reps")
    for r in reps:
        print(
            f"    R{r['rep']} t={r['bottom_time_s']:.2f}s  Y={r['min_hips_y_cm']:.1f}  "
            f"knee L/R {r['peak_knee_l_deg']:.1f}/{r['peak_knee_r_deg']:.1f}  "
            f"|d|={r['peak_knee_abs_diff_deg']:.1f}"
        )

    angles_csv = outdir / "squat_joint_angles.csv"
    reps_csv = outdir / "squat_reps.csv"
    write_angles_csv(
        angles, reps, dt, angles_csv, overwrite=ow,
        ankle_stand_l=ankle_stand_l, ankle_stand_r=ankle_stand_r,
    )
    write_reps_csv(reps, reps_csv, overwrite=ow)
    print("Making plots...")
    plots = make_plots(angles, reps, stand_y, outdir, overwrite=ow)

    # public sample
    header_bytes = len(data.hierarchy_text.encode("utf-8")) + 80
    bytes_per_frame = max(1, (inp.stat().st_size - header_bytes) // max(n, 1))
    label, s0, s1, est = choose_public_window(reps, angles["hip_y"], dt, header_bytes, bytes_per_frame)
    sample_path = sampledir / "squat_one_or_two_reps.bvh"
    print(f"Writing public sample {label} frames {s0}-{s1} (est {est:,} bytes) -> {sample_path}")
    write_trimmed_bvh(data, s0, s1, sample_path, overwrite=ow)
    actual = sample_path.stat().st_size
    print(f"  actual {actual:,} bytes")
    print("  Re-parsing sample to verify...")
    sample_data = parse_bvh(sample_path)
    if len(sample_data.motion) != (s1 - s0 + 1):
        raise RuntimeError("Sample frame count mismatch")
    if len(sample_data.channel_names) != len(data.channel_names):
        raise RuntimeError("Sample channel count mismatch")
    # first sample frame should equal source frame s0
    if any(abs(a - b) > 1e-4 for a, b in zip(sample_data.motion[0], data.motion[s0])):
        raise RuntimeError("Sample first frame does not match source")
    print("  Sample parses and matches the source slice.")

    # also write a small angles CSV for the sample window, times relative to 0
    # (recompute? or slice — times in full-file angles start at 0 of the original.
    # For the sample, re-index time from 0 so it is self-contained.)
    import copy

    sliced = {k: (v[s0 : s1 + 1].copy() if hasattr(v, "copy") else v) for k, v in angles.items()}
    sliced["t"] = sliced["t"] - sliced["t"][0]
    # map reps that overlap the window, shift frame numbers
    sample_reps = []
    for r in reps:
        if r["end_frame"] < s0 or r["start_frame"] > s1:
            continue
        rr = dict(r)
        rr["start_frame"] = max(0, r["start_frame"] - s0)
        rr["end_frame"] = min(s1 - s0, r["end_frame"] - s0)
        rr["bottom_frame"] = r["bottom_frame"] - s0
        rr["bottom_time_s"] = rr["bottom_frame"] * dt
        rr["peak_knee_r_time_s"] = (r["bottom_frame"]  # keep relative via original times minus start
                                    )
        # recompute times relative to sample start
        rr["peak_knee_r_time_s"] = r["peak_knee_r_time_s"] - s0 * dt
        rr["peak_knee_l_time_s"] = r["peak_knee_l_time_s"] - s0 * dt
        sample_reps.append(rr)
    sample_angles_csv = sampledir / "squat_sample_joint_angles.csv"
    write_angles_csv(
        sliced, sample_reps, dt, sample_angles_csv, overwrite=ow,
        ankle_stand_l=ankle_stand_l, ankle_stand_r=ankle_stand_r,
    )

    sample_info = {
        "label": label,
        "start": s0,
        "end": s1,
        "n_frames": s1 - s0 + 1,
        "bytes": actual,
        "path": str(sample_path),
    }
    report_path = outdir / "squat_report.md"
    write_short_report(
        report_path,
        data,
        inp,
        angles,
        reps,
        stand_y,
        ankle_stand_l,
        ankle_stand_r,
        sample_info,
        plots,
        overwrite=ow,
    )
    # sidecar with numbers for PROOF.md authoring
    meta = outdir / "run_summary.txt"
    if meta.exists() and not ow:
        raise FileExistsError(meta)
    lines = [
        f"input={inp}",
        f"input_bytes={inp.stat().st_size}",
        f"joints={len(data.joints)}",
        f"channels={len(data.channel_names)}",
        f"frames={n}",
        f"header_frames={data.n_frames_header}",
        f"frame_time={dt:.6f}",
        f"fps={1/dt:.6f}",
        f"duration_s={n*dt:.6f}",
        f"stand_y_cm={stand_y:.6f}",
        f"ankle_stand_L={ankle_stand_l:.6f}",
        f"ankle_stand_R={ankle_stand_r:.6f}",
        f"n_reps={len(reps)}",
        f"raw_csv_bytes={raw_csv.stat().st_size}",
        f"sample_label={label}",
        f"sample_frames={s0}-{s1}",
        f"sample_bytes={actual}",
        f"knee_start_L={angles['knee_l'][0]:.6f}",
        f"knee_start_R={angles['knee_r'][0]:.6f}",
        f"knee_end_L={angles['knee_l'][-1]:.6f}",
        f"knee_end_R={angles['knee_r'][-1]:.6f}",
        f"hip_end_L={angles['hip_l'][-1]:.6f}",
        f"hip_end_R={angles['hip_r'][-1]:.6f}",
    ]
    for r in reps:
        lines.append(
            "rep={rep} t={bottom_time_s:.6f} Y={min_hips_y_cm:.6f} drop={drop_from_stand_cm:.6f} "
            "kneeL={peak_knee_l_deg:.6f} kneeR={peak_knee_r_deg:.6f} d={peak_knee_abs_diff_deg:.6f} "
            "hipL={peak_hip_l_deg:.6f} hipR={peak_hip_r_deg:.6f} "
            "ankL={min_ankle_incl_l_deg:.6f} ankR={min_ankle_incl_r_deg:.6f}".format(**r)
        )
    meta.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {report_path} and {meta}")
    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

# Public BVH Example — CMU Mocap (`07_01` Walk & `13_39` Jump)

> **Exploratory and educational use only.** These outputs illustrate measurement extraction and descriptive summaries on publicly available datasets. They are not clinical validations, medical assessments, or diagnostic tools.

## Dataset Source & License

- **Dataset:** Carnegie Mellon University (CMU) Graphics Lab Motion Capture Database (`http://mocap.cs.cmu.edu/`)
- **BVH conversion:** MotionBuilder-friendly BVH release (2010) by Bruce Hahne (`cgspeed.com`), mirrored at [`una-dinosauria/cmu-mocap`](https://github.com/una-dinosauria/cmu-mocap)
- **License / Terms:** Free for all uses (including commercial) with attribution to the CMU Graphics Lab Motion Capture Database (funded by NSF EIA-0196217).
- **Walk trial:** `data/007/07_01.bvh` — 317 frames × 96 channels, 120.00 Hz, 2.64 s
- **Jump trial:** `data/013/13_39.bvh` — 352 frames × 96 channels, 120.00 Hz, 2.93 s

## Computed Results

### 1. BVH Channel Export & ROM (`cmu_07_01_walk.bvh`)
- Exported `317 frames × 96 channels` to `cmu_07_01_walk_channels.csv`.
- Knee flexion-channel ROM (`cmu_07_01_walk_rom_summary.csv`):
  - `LeftLeg.Xrotation`: **71.42°**
  - `RightLeg.Xrotation`: **68.77°**

![CMU 07_01 Walk Kinematics](cmu_07_01_walk_kinematics.png)

### 2. BVH Vertical Rise Event Detection (`cmu_13_39_jump.bvh`)
- Channel: `Hips.Yposition` with explicit CMU ASF/AMC unit scale `0.056444 m/unit` (`(1 / 0.45) × 0.0254`).
- Standing hip baseline: **0.9523 m**
- Detected event (`cmu_13_39_jump_events.csv`):
  - Event 1: start **1.3000 s** (frame 156) → peak **1.6083 s** (frame 193) → end **1.9333 s** (frame 232)
  - Duration: **0.6333 s** · Peak vertical hip rise above baseline: **51.48 cm**

![CMU 13_39 Jump Event Detection](cmu_13_39_jump_events.png)

## Prepended calibration frame (row 0)

Bruce Hahne's CMU BVH conversion prepends a calibration pose as motion **row 0**. In both files here, row 0 is **not** all zeros: most rotation channels are 0, but seven carry fixed offsets (`LeftUpLeg.Zrotation` −21, `RightUpLeg.Zrotation` 21, `Neck.Xrotation` −16, `Neck1.Xrotation` 21, `Head.Xrotation` 11, `LeftArm.Zrotation` −8, `RightArm.Zrotation` 8), and the root position is copied from row 1. Row 0 is therefore a reference pose, not a recorded motion sample, and it can widen min/max ranges of raw Euler channels.

Thanks to `astra-fieldnotes` on The Colony for reproducing the `07_01` walk ranges and pointing this out.

`bvh_calibration_frame.py` (standard library only) flags such a row 0 and reports both scopes. All values below are **raw Euler channels in degrees**, not anatomical joint angles or anatomical joint range of motion.

| File | Raw Euler channel | All rows | Motion rows (row 0 excluded) |
| --- | --- | --- | --- |
| `cmu_07_01_walk.bvh` | `LeftLeg.Xrotation` range | 317 rows: **71.42°** | 316 rows: **71.42°** (unchanged) |
| `cmu_07_01_walk.bvh` | `RightLeg.Xrotation` range | 317 rows: **68.77°** | 316 rows: **68.77°** (unchanged) |
| `cmu_07_01_walk.bvh` | `LeftArm.Zrotation` range | 317 rows: 81.51° | 316 rows: 8.28° |
| `cmu_07_01_walk.bvh` | `RightArm.Zrotation` range | 317 rows: 74.83° | 316 rows: 9.97° |
| `cmu_13_39_jump.bvh` | `LeftLeg.Xrotation` range | 352 rows: **106.37°** | 351 rows: **96.34°** (min 10.03°) |
| `cmu_13_39_jump.bvh` | `RightLeg.Xrotation` range | 352 rows: **112.26°** | 351 rows: **99.86°** (min 12.40°) |

- Walk `07_01`: the knee-channel ranges stay the same, but **27 of 93** rotation channels have a different range once row 0 is excluded (mostly arms, hands, neck and head, where the calibration pose lies outside the walking motion).
- Jump `13_39`: **34 of 93** rotation channels change.
- Jump event on `Hips.Yposition` (scale 0.056444 m/unit): with all 352 rows the baseline is 0.9523 m and the event is source rows 156 → 193 → 232 (1.3000 s → 1.6083 s → 1.9333 s), 0.6333 s, 51.48 cm. With the 351 motion rows the baseline is 0.9480 m and the same source rows 156 → 193 → 232 are 1.2917 s → 1.6000 s → 1.9250 s (time counted from source row 1), 0.6333 s, 51.91 cm.

### Files added for this check

| File | What it is |
| --- | --- |
| `bvh_calibration_frame.py` | Parser, row-0 calibration detection, channel export and range summary. |
| `cmu_07_01_walk_raw_euler_ranges.csv`, `cmu_13_39_jump_raw_euler_ranges.csv` | Every raw Euler rotation channel: min, max and range for all rows and for motion rows. |
| `cmu_07_01_walk_channels_motion_rows.csv`, `cmu_13_39_jump_channels_motion_rows.csv` | Channel export without row 0. `frame` and `source_frame` keep the original 0-based BVH row index (first row is 1), and `time_s` starts at 0.0 on source row 1. |
| `*_calibration_frame_all_rows.json`, `*_calibration_frame_motion_rows.json` | Detection result and export metadata (row counts, whether row 0 was excluded, time origin). |
| `cmu_13_39_jump_vertical_rise_events_both_scopes.json` | Jump event for all rows and for motion rows. |

The earlier outputs (`cmu_07_01_walk_channels.csv`, `cmu_07_01_walk_rom_summary.csv`, `cmu_13_39_jump_events.csv`) are unchanged and use all rows.

### Reproduce

```bash
cd examples/public-cmu-mocap-bvh
python bvh_calibration_frame.py cmu_07_01_walk.bvh --out-dir /tmp/cmu
python bvh_calibration_frame.py cmu_07_01_walk.bvh --out-dir /tmp/cmu --skip-calibration-frame
python bvh_calibration_frame.py cmu_13_39_jump.bvh --out-dir /tmp/cmu --events-channel Hips.Yposition
```

These commands show the earlier behaviour: without `--skip-calibration-frame` every row was kept and row 0 was only flagged. Since automatic detection was added, the default run detects and excludes leading calibration frames; use `--keep-calibration-frames` to keep every row (see below). With `--skip-calibration-frame`, row 0 is removed only if it was flagged.

Regression tests (repository root):

```bash
python -m unittest discover -s tests -v
```

## Automatic detection of leading calibration / T-pose frames

Usage instructions, the detection rule and risks and limitations: [CALIBRATION_FRAME_DETECTION.md](../../CALIBRATION_FRAME_DETECTION.md).

The earlier handling looked only at row 0. `bvh_calibration_frame.py` now detects a **block of leading calibration / T-pose rows** automatically, which can be 0, 1 or several rows, and by default skips them so that the analysis starts at the first motion row.

**Detection rule** (rotation channels only; angles are compared modulo 360°, so Euler wrap-around such as 179° → −179° is not treated as a jump):

1. **Rest / T-pose frame:** at least 80% of the rotation channels are within 2° of 0. BVH rotations are relative to the skeleton rest pose, which for human skeletons is normally a T-pose (arms out to the sides). The fixed CMU calibration pose (seven offsets, the largest 21°) still has about 92% of its rotation channels near 0.
2. **Leading block:** count the leading rows that are rest / T-pose frames and, from the second row on, are near-identical to row 0 (at least 95% of rotation channels within 1° of row 0). Stop at the first row that fails.
3. **Discontinuity:** the block is accepted as prepended calibration only if the step from its last row to the next row changes more than 2° in at least 25% of the rotation channels, and that fraction is at least 3× the typical (median) fraction over the next 30 steps of the motion. The block must be followed by at least one motion row.

The rule does not use the CMU offset values, so it also finds the all-zero-rotation bind pose of Axis Studio exports.

| File | Leading calibration frames detected |
| --- | --- |
| `cmu_07_01_walk.bvh` (CMU) | **1** (source row 0) |
| `cmu_13_39_jump.bvh` (CMU) | **1** (source row 0) |
| Derived copy of `07_01` with row 0 removed | **0** |
| Derived copy of `13_39` with row 0 removed | **0** |
| Derived copies with row 0 repeated (3 leading calibration rows) | **3** |
| `../squat-bvh-proof/squat.bvh` (Axis Studio export, bind pose in row 0) | **1** |
| `../squat-bvh-proof/squat_one_rep.bvh` (clip without the bind pose) | **0** |

The derived copies are made from the real CMU files only by deleting or repeating row 0; they are test fixtures, not separate recordings.

**Modes**

| Option | Behaviour |
| --- | --- |
| (default) | Automatic detection: the detected leading calibration rows are excluded. `frame` and `source_frame` keep the original 0-based BVH row index, and `time_s` starts at 0.0 on the first motion row. |
| `--keep-calibration-frames` | Disables automatic detection; every row is kept (the default before this change). |
| `--skip-calibration-frame` | Earlier manual option, unchanged: excludes row 0 only, and only if row 0 was flagged. |

`--keep-calibration-frames` and `--skip-calibration-frame` cannot be combined. The script prints the detected count, for example `Automatic detection: 1 leading calibration frame(s) ...`.

For both CMU files the automatic result is the same as the earlier motion-rows result: `cmu_07_01_walk_channels_auto.csv` and `cmu_13_39_jump_channels_auto.csv` are identical to the corresponding `*_channels_motion_rows.csv` files (316 and 351 rows, first `source_frame` 1, `time_s` 0.0). The jump event on `Hips.Yposition` with automatic detection is the same as with row 0 excluded manually: baseline 0.9480 m, source rows 156 → 193 → 232, 1.2917 s → 1.6000 s → 1.9250 s, 0.6333 s, 51.905 cm.

| File | What it is |
| --- | --- |
| `cmu_07_01_walk_channels_auto.csv`, `cmu_13_39_jump_channels_auto.csv` | Channel export with the default automatic detection. |
| `cmu_07_01_walk_calibration_frame_auto.json`, `cmu_13_39_jump_calibration_frame_auto.json` | Automatic detection result and export metadata, including the detected frame count. |

```bash
python bvh_calibration_frame.py cmu_13_39_jump.bvh --out-dir /tmp/cmu --events-channel Hips.Yposition
python bvh_calibration_frame.py cmu_13_39_jump.bvh --out-dir /tmp/cmu --keep-calibration-frames
python bvh_calibration_frame.py cmu_13_39_jump.bvh --out-dir /tmp/cmu --skip-calibration-frame
```

**Limitations.** The detector assumes that a prepended calibration pose is close to the skeleton rest pose and is followed by an abrupt change in many channels. A recording that really starts with the subject holding a T-pose, followed by a sudden movement of many joints, could be trimmed; `--keep-calibration-frames` keeps all rows in that case. A prepended pose that is far from the rest pose would not be found. The thresholds were checked on the files listed above only.

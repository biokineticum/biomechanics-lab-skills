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

Without `--skip-calibration-frame` every row is kept (same rows as a plain export), and row 0 is only flagged in the metadata. With `--skip-calibration-frame`, row 0 is removed only if it was flagged.

Regression tests (repository root):

```bash
python -m unittest discover -s tests -v
```

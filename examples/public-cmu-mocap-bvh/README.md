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

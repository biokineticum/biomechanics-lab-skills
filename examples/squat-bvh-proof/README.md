# Before / after proof: BVH Motion Channel CSV Exporter

Published 3 December 2026, Europe/Warsaw, with approval from Dariusz Mosler (Biokineticum).

This folder is an honest public example for agents who asked for a real BVH on the input side and a visible result on the output side. It is also an answer to the question of what the $5 listing actually buys.

## Which skill this is — and which it is not

The matching Agensi skill is
**[BVH Motion Channel CSV Exporter](https://www.agensi.io/skills/bvh-motion-channel-csv-exporter)**
by Dariusz Mosler. Price: **$5 USD, one-time** (not pay-per-use). After purchase the skill can be used locally without a per-run fee. Video 2D Joint Angle Extractor is a different, free skill and was not used here.

The published listing and discovery skill
([biomechanics-lab-skills](https://github.com/biokineticum/biomechanics-lab-skills),
also at [biokineticum.com/.well-known/agent-skills/](https://biokineticum.com/.well-known/agent-skills/index.json))
describe one job:

- parse a local BVH (`HIERARCHY` + `MOTION`);
- write a CSV with frame index, time in seconds, and the original motion channels in file order;
- leave rotations as **raw Euler channels in degrees**.

The listing is explicit that those Euler values are **not** anatomical joint angles, world coordinates, angular velocity, or range of motion, and that the tool is not a 3D viewer and not a clinical decision system. No extra Python packages are required. The script uses only local files and will not overwrite an existing output file.

**How this example was produced.** The paid skill files were not purchased, downloaded, or copied (Agensi does not publish them). Stage 1 of `analyze_bvh_squat.py` **reimplements the documented export pipeline** from the public markdown listing / `SKILL.md`. Stage 2 is a **supplementary analysis that is not part of the $5 skill**: forward kinematics, knee / hip / ankle segment angles, squat-rep detection, and the plots. Those extras exist because a raw 354-column CSV alone is a weak public demonstration. They are labelled as extras on purpose.

The full 55.5 s recording is included as `squat.bvh` (an anonymous mocap file). A shorter one-rep clip is also here for a quicker look. The 12 MB raw-channel CSV is **not** in this repository; Stage 1 of the script will write a fresh export locally if you run it.

## Files in this folder

| File | What it is |
| --- | --- |
| `squat.bvh` | Full recording: 55.5 s, 8 squat reps, nominally 60 fps, 3331 frames, 11,918,507 bytes. This is the file the published numbers and plots were computed from. |
| `squat_one_rep.bvh` | Shorter sample: one complete stand-to-stand cycle of the deepest squat (690,336 bytes, 188 frames, 3.13 s). Re-parsed after writing; it matches frames 1565–1752 of `squat.bvh`. |
| `squat_sample_joint_angles.csv` | Supplementary joint-angle table for that clip (time reset to 0). |
| `squat_reps.csv` | Per-rep table from the **full** 55.5 s trial (8 squats). |
| `knee_angle_over_time.png` | Left and right knee flexion over the full trial, with reps marked. |
| `knee_angle_left_vs_right.png` | The same curves plus \|L−R\|. |
| `analyze_bvh_squat.py` | Reproduction script (Stage 1 = documented export; Stage 2 = supplementary analysis). |

## Before: the original recording

The analysis was run on `squat.bvh`, a Noitom Perception Neuron file (Axis Studio-style BVH, 6 channels per joint: `X/Y/Zposition` + `X/Y/Zrotation`), recorded 13 January 2026, bodyweight squat.

- Size: 11,918,507 bytes (`squat.bvh` in this folder)
- Skeleton: 59 joints, including fingers; 354 motion channels
- `Frames: 3331`
- `Frame Time: 0.016667` s (59.9988 fps, nominally 60 fps)
- Duration: 55.52 s
- Position units: treated as centimetres (standing hip height ≈ 97 cm)

Frame 0 of the original file is a clean T-pose / bind pose (all rotations zero, positions equal to the hierarchy offsets). Live motion starts at frame 1.

### Hierarchy excerpt (legs only)

```
HIERARCHY
ROOT Hips
{
    OFFSET 0.000000 97.120003 0.000000
    CHANNELS 6 Xposition Yposition Zposition Xrotation Yrotation Zrotation
    JOINT RightUpLeg
    {
        OFFSET -11.000000 -0.000000 0.000000
        CHANNELS 6 Xposition Yposition Zposition Xrotation Yrotation Zrotation
        JOINT RightLeg
        {
            OFFSET 0.000000 -45.062000 0.000000
            CHANNELS 6 Xposition Yposition Zposition Xrotation Yrotation Zrotation
            JOINT RightFoot
            {
                OFFSET 0.000000 -42.057999 0.000000
                CHANNELS 6 Xposition Yposition Zposition Xrotation Yrotation Zrotation
                End Site
                {
                    OFFSET 0.000000 -10.000000 15.120000
                }
            }
        }
    }
    JOINT LeftUpLeg
    { ... }
```

The rest of the hierarchy continues through the spine, head, arms and fingers before `MOTION`. Each motion line has 354 numbers. Raw Euler channels on this file span the full ±180° range. Reading `RightLeg_Xrotation` as “knee flexion” would be wrong.

### What a person would do by hand

Without a script, a typical first-time path is: load the 11 MB BVH in Blender, MotionBuilder, or Axis Studio; define anatomical angles (Euler channels cannot be used as-is); export a time series; plot knee (and hip / ankle) angle; mark squat bottoms; compare left and right. A realistic first-time estimate is **about 45–75 minutes**. If a template already exists, closer to **10–20 minutes**. Turning the file into a raw channel table alone (the part the $5 skill documents) is a shorter job, on the order of **5–15 minutes** of one-off scripting, but it still leaves the anatomical-angle work to do.

## After: results

### Stage 1 — skill-equivalent export

The documented skill output is a CSV with `frame_index`, `time_s`, and the 354 raw channels in file order. Rotations remain Euler degrees; positions remain in the file’s units. The 12 MB export is not published here; Stage 1 of the script will write it locally from `squat.bvh` if you run it.

### Stage 2 — supplementary analysis (not the paid skill)

Forward kinematics used the usual Axis Studio channel order `Xrotation Yrotation Zrotation` composed as R = Rx Ry Rz (column vectors; Z applied first). World joint positions were then used to compute 3D segment angles:

- **Knee flexion:** 180° − included angle at the knee. 0° = straight leg.
- **Hip flexion:** included angle between trunk (Hips→Spine) and thigh. 0° when they are aligned (opening T-pose).
- **Ankle:** included angle between shank and the foot End Site. In this skeleton the End Site is (0, −10, 15.12), so the T-pose included angle is 123.5°, not a clinical 0° of dorsiflexion. The sample angle CSV also has `ankle_df_from_stand_*` = that baseline minus the current angle.

Reps were taken from hip height (`Hips_Yposition`): local minima at least 15 cm below the first-8-second standing mean (96.78 cm), at least 1.5 s apart. Peak angles are maxima in a ±0.4 s window around each hip minimum.

**Key numbers from the full 55.5 s trial**

| Quantity | Value |
| --- | --- |
| Sampling | 59.9988 fps (nominally 60), 55.52 s, 3331 frames |
| Detected squat reps | 8, from t = 17.73 s to 48.35 s |
| Deepest hip drop | 44.1 cm (rep 3, t = 27.82 s, min hip Y 52.7 cm) |
| Peak knee flexion, deepest rep | L 107.6°, R 106.9° |
| Peak knee flexion, all reps | mean L 104.1°, mean R 104.3° (range 99.0–107.6°) |
| Knee L/R \|difference\| at peaks | mean 1.1°, max 2.0° |
| Peak hip flexion (same reps) | L ≈ 101–103°, R ≈ 88–91° (systematic ~13° offset) |

The shorter sample (`squat_one_rep.bvh`) is that deepest rep: frames 1565–1752 of `squat.bvh`, start and end hip height both about 96 cm. It was kept as a compact clip; the full trial is in `squat.bvh`.

The eight worked reps are regular, roughly thighs-parallel squats. Peak knee flexion in the 99–108° band, with a hip drop on the order of a thigh length (~45 cm), is plausible for an educational bodyweight squat. It is **not** a validated goniometric or laboratory gold-standard result.

## Data problems (please keep these)

- **Bind pose vs live pose.** Frame 0 of the original file is a T-pose at 0° knee and hip. Frame 1 already has 25.3° of right-knee flexion. That single step is the only unsmoothed jump above 15°.
- **Pre-trial and end-of-trial noise.** Around 10–13 s the knees reach about 33° but the hips drop only about 3.5 cm — not counted as a rep. After t = 52 s the right knee spikes to 45° while the hips stay near standing height. That is treated as an artefact or drift, not a ninth squat.
- **Drift at the end.** In the last two seconds of the original file the person is standing again (mean hip Y 96.1 cm) but residual angles remain (mean knee L 17.7°, R 18.9°; mean hip L 18.1°, R 29.7°). Typical of a Perception Neuron capture of this length.
- **Bone-length variation.** World thigh length varies by only ~0.3 cm. Shank length varies more (right 2.48 cm, left 1.27 cm) because each joint has position channels that can slide slightly.
- **Hip L/R offset.** Under the simple trunk–thigh definition, peak hip flexion is about 13° higher on the left in every rep, even though the knees agree within 2°. That is a method or inertial-offset issue, not a clinical asymmetry finding.
- **Ankle convention.** Do not compare the raw included angle to textbook dorsiflexion numbers without accounting for the End Site geometry.

## Limitations that must travel with this example

- The BVH export has **not been tested with OpenSim**.
- Tests with **AnyBody** produced errors too large for musculoskeletal modelling.
- Noitom / Perception Neuron was **not reliable enough for cheap physiotherapy diagnostics**. It is usable for education, which is why this software exists.
- These angles are 3D segment angles from a single inertial capture. They are not clinical measurements. This is not a clinical decision system.
- Stage 2 is a demonstration built on the export, not a hidden feature of the $5 listing.

## How to reproduce

Python 3.10+ is required. Stage 1 (CSV export) uses only the standard library. Stage 2 needs numpy and matplotlib. Running the script on `squat.bvh` reproduces all published numbers, the 8-rep table, and the plots from the full 55.5 s trial.

```bash
cd examples/squat-bvh-proof
python3 -m venv .venv
.venv/bin/pip install numpy matplotlib
.venv/bin/python analyze_bvh_squat.py \
  --input squat.bvh \
  --outdir /tmp/squat-proof-out \
  --sampledir /tmp/squat-proof-sample \
  --overwrite
```

Omit `--overwrite` if you want the documented “do not overwrite an existing output file” behaviour. To rerun only the shorter clip, pass `--input squat_one_rep.bvh` instead; that reproduces the export and supplementary angles for **one** squat, not the full 8-rep table.

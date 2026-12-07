# video-2d-joint-angles

[![Verified by Sigistry](https://sigistry.com/badge/video-2d-joint-angles.svg)](https://sigistry.com/plugin/video-2d-joint-angles)

A Claude Code plugin (and portable `SKILL.md`) that exports **estimated
two-dimensional joint angles** from a local video to CSV with MediaPipe Pose.

- Free, MIT licensed, no account, no API key, no network calls.
- Self-contained: the full code is in
  [`skills/video-2d-joint-angles/scripts/video_angles.py`](skills/video-2d-joint-angles/scripts/video_angles.py)
  (about 100 lines).
- **Exploratory and educational only. Not a clinical tool.** Angles are measured
  in the image plane, so they carry perspective error and are not 3D.

By Dariusz Mosler (Biokineticum).

## Install

In Claude Code, once listed in a marketplace:

```
/plugin install video-2d-joint-angles@sigistry
```

Or use the folder directly: copy `skills/video-2d-joint-angles/` into your agent's
skills folder, or run the script from a checkout.

## Python setup

Python 3.9 to 3.12 is required: the pinned MediaPipe 0.10.21 has no wheels for 3.13,
and newer MediaPipe releases dropped the `mediapipe.solutions` API this script uses.

```bash
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python skills/video-2d-joint-angles/scripts/video_angles.py INPUT.mp4 \
    --joints left_knee right_knee --output angles.csv
python skills/video-2d-joint-angles/scripts/video_angles.py --help
```

Joints: `left_` or `right_` + `shoulder`, `elbow`, `hip`, `knee`, `wrist`, `ankle`.
The output path must be a new `.csv` file; existing files are never overwritten.

In Claude Code, just ask, for example: "estimate the left and right knee angles in
`squat.mp4` and save them to `squat_angles.csv`." The skill asks before installing
anything.

## Output

| Column | Meaning |
| --- | --- |
| `frame` | zero-based frame index |
| `time_seconds` | frame index divided by the video frame rate |
| `joint` | joint name as requested |
| `angle_degrees_2d` | angle between the two adjacent segments in the image plane; blank when a landmark's visibility is below 0.5 |

Each angle uses three landmarks (for `knee`: ankle, knee, hip). A straight leg is
close to 180 degrees.

## Limitations

- 2D image-plane angles only: no depth. Movement toward or away from the camera is
  foreshortened, and the far-side limb is often occluded.
- Results depend on camera position, lighting, clothing and pose-model error, and
  have not been validated against marker-based motion capture.
- Check every result against the video. Not for diagnosis or any clinical decision.
- The script has no annotated-video output and no angular velocity.

## What it touches

Reads the input video, writes one CSV. No network access, no credentials, no
telemetry, no model downloads (it uses the models bundled with MediaPipe and exits
if they are missing). Process only videos you are allowed to analyse.

## License

MIT, see [LICENSE](LICENSE). Copyright (c) 2026 Dariusz Mosler / Biokineticum.

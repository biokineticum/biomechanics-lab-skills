---
name: video-2d-joint-angles
description: Export estimated two-dimensional joint angles (shoulder, elbow, hip, knee, wrist, ankle; left or right) from a local video file into a CSV using MediaPipe Pose. Use when the user asks for exploratory joint angles from a video they have on disk. Not for clinical decisions or 3D kinematics.
license: MIT
---

# Video 2D joint angles

Exploratory, educational tool. It estimates **image-plane (2D) angles** from a
local video with MediaPipe Pose and writes a CSV. It is not a validated
measurement and not a clinical decision system.

## When to use

The user has a video file on disk and wants joint angles over time, for example
`left_knee` during a squat or `right_elbow` during a throw. Do not use it for
3D kinematics, force or moment estimates, injury or diagnosis decisions, or
for video the user has not agreed to process.

## Requirements

- Python 3.9 to 3.12 (the pinned MediaPipe has no wheels for 3.13).
- The packages in `requirements.txt` at the plugin root
  (`${CLAUDE_PLUGIN_ROOT}/requirements.txt`): `mediapipe==0.10.21`,
  `opencv-python-headless`, `numpy`. MediaPipe must provide
  `mediapipe.solutions.pose` with its bundled pose models.
- Ask the user before installing anything. Suggest a virtual environment.

## How to run

1. Ask the user for the input video path, a **new** output `.csv` path, and the
   joints. Valid joints are `left_` or `right_` plus `shoulder`, `elbow`, `hip`,
   `knee`, `wrist`, `ankle`.
2. Run, using the real script path:

```
python "${CLAUDE_PLUGIN_ROOT}/skills/video-2d-joint-angles/scripts/video_angles.py" INPUT.mp4 --joints left_knee right_knee --output OUTPUT.csv
```

3. Report the printed summary and where the CSV is. Show a few rows if useful.

## Output

CSV columns: `frame`, `time_seconds`, `joint`, `angle_degrees_2d`. An angle is
blank (never zero) when a landmark is missing or its visibility is below 0.5.
The script writes no annotated video and no angular velocity.

## Limits to state to the user

- 2D angles depend on camera placement and perspective. Movement toward or away
  from the camera is foreshortened; the far-side limb is often occluded.
- Pose-model error, occlusion and clothing affect the result. Check the values
  against the video before relying on them.
- Not validated against marker-based motion capture. Not for clinical use.

## Privacy and behaviour

The script reads the input video and writes one CSV locally. It makes no network
calls, uses no account or API key, never downloads models, and refuses to
overwrite an existing output file. Do not send video frames or extracted
measurements to external tools without the user's permission.

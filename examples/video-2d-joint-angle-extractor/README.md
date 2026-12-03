# Before / after: Video 2D Joint Angle Extractor (free)

The matching Agensi skill is
**[Video 2D Joint Angle Extractor](https://www.agensi.io/skills/video-2d-joint-angle-extractor)**
by Dariusz Mosler (Biokineticum). This skill is **free**. Not clinical, and not 3D.

The scripts in this folder reimplement the documented pipeline (OpenCV + MediaPipe `solutions.pose`, CSV of frame, time, joint and angle). `make_plots.py` is a supplementary step (plots, peak table, skeleton GIF). The skill itself does not produce an annotated video.

## Before

The source clip is a 19.1 s side-on shadow-boxing recording (720×1280, 29.96 fps, 573 frames; pose detected in 528). **The raw video is not published** — the face and a home interior are identifiable. Only skeleton-only figures are in this folder.

## After

| File | What it is |
| --- | --- |
| `output/joint_angles.csv` | 8 joints (elbow, shoulder, hip, knee × L/R); empty where landmark visibility was below 0.5. |
| `joint_angles_over_time.png` | Elbow and knee curves. |
| `strike_peaks_right_elbow.csv` | 6 strikes (3–15.5 s): right-elbow peak extension 159–165° (2D); between strikes the angle drops to about 52–70°. Times 4.6, 6.7, 8.7, 10.4, 12.5, 14.3 s. |
| `skeleton_only.gif`, `skeleton_peak_frame.png` | Skeleton on a blank white background; face landmarks are not drawn. |

## Limitations

- These are 2D image-plane angles: no depth, and a strike toward or away from the camera is foreshortened.
- The camera saw mainly the right arm, so the left side is mostly occluded (left elbow valid in 11% of frames, left knee in 25%). Treat only the right-side numbers as usable.
- A pose-model artefact at about 1.1 s and the walk-in / walk-out segments were excluded from the strike table.
- Not a clinical measurement, and not a clinical decision system.

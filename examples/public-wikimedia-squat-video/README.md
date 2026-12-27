# Public 2D Video Example — Wikimedia Commons Squat (`video-2d-joint-angles`)

> **Exploratory and educational use only.** These outputs illustrate measurement extraction and descriptive summaries on publicly available datasets. They are not clinical validations, medical assessments, or diagnostic tools.

## Dataset Source & License

- **File:** [`File:Squat - exercise demonstration video.webm`](https://commons.wikimedia.org/wiki/File:Squat_-_exercise_demonstration_video.webm) on Wikimedia Commons
- **Author:** FitnessScape
- **License:** [Creative Commons Attribution 3.0 Unported (CC BY 3.0)](https://creativecommons.org/licenses/by/3.0)
- **Video properties:** 1280 × 720 px, 30.0 fps, 213 frames (7.1 s)

## How It Was Run

```bash
python plugins/video-2d-joint-angles/skills/video-2d-joint-angles/scripts/video_angles.py \
  examples/public-wikimedia-squat-video/wikimedia_squat.webm \
  --joints left_hip right_hip left_knee right_knee left_elbow right_elbow \
  --output examples/public-wikimedia-squat-video/wikimedia_squat_2d_angles.csv
```

## Computed Results

- Processed **213 frames** (30.0 fps), producing **1,278 rows** (1,209 detected joint-angle measurements across 6 joints).
- Deepest squat frame (minimum right-knee 2D angle): **frame 70 (2.333 s)**
  - Right knee: **46.60°** min → **179.99°** max
  - Left knee: **71.99°** min → **177.29°** max
  - Right hip: **40.15°** min → **171.35°** max

![Annotated Deepest Squat Frame](wikimedia_squat_deepest_frame.png)

![2D Joint Angles Over Time](wikimedia_squat_angles_over_time.png)

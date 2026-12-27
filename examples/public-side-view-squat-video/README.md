# Public Side-View Squat Example — Wikimedia Commons (video-2d-joint-angles)

> **Exploratory and educational use only.** These outputs illustrate 2D joint-angle extraction on a publicly available side-view video. They are not clinical validations, medical assessments, or diagnostic tools.

## Dataset Source & License

- **File:** [File:Squat and Frontal Raise.webm](https://commons.wikimedia.org/wiki/File:Squat_and_Frontal_Raise.webm) on Wikimedia Commons
- **Direct source:** https://upload.wikimedia.org/wikipedia/commons/7/7f/Squat_and_Frontal_Raise.webm
- **Author:** Taco fleur (Cavemantraining)
- **License:** [Creative Commons Attribution-ShareAlike 4.0 International (CC BY-SA 4.0)](https://creativecommons.org/licenses/by-sa/4.0/)
- **View:** side view (sagittal plane). The person faces left, so the camera-facing side is the person's **left** side. The far (right) side is mostly occluded.
- **Excerpt used here:** the source clip is 28.2 s and also contains an earlier kettlebell hinge/swing. This example uses the later side-view squat segment, from **11.0 s to the end** (17.2 s, 516 frames, 640x480, 30 fps). The excerpt was re-encoded only to keep the file small; the movement itself is unchanged.


## How It Was Run

    python plugins/video-2d-joint-angles/skills/video-2d-joint-angles/scripts/video_angles.py       examples/public-side-view-squat-video/side_view_squat.webm       --joints left_hip right_hip left_knee right_knee left_ankle right_ankle left_elbow right_elbow       --output examples/public-side-view-squat-video/side_view_squat_2d_angles.csv

## Computed Results

- Processed **516 frames**. The long CSV has 4,128 joint rows, of which **2,324** contain a detected angle.
- Camera-facing **left knee** was detected in all 516 frames. The far-side **right knee** was detected in only 36 frames, which is expected for a side view.
- Deepest squat on the camera-facing side: **frame 436 (14.53 s)** of this excerpt.
  - Left knee: **38.49°**
  - Left hip: **49.50°**
- Left knee range: **38.49°** to **173.20°**
- Left hip range: **47.89°** to **179.97°**

The previous oblique/three-quarter Wikimedia squat clip was removed from this pull request because that camera angle is a poor fit for sagittal 2D joint angles.

![Annotated deepest side-view squat frame](side_view_squat_deepest_frame.png)

![2D joint angles over time](side_view_squat_angles_over_time.png)

#!/usr/bin/env python3
"""Export exploratory two-dimensional pose joint angles from a local video."""
import argparse
import csv
import math
import sys
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np


JOINTS = {
    "shoulder": ("ELBOW", "SHOULDER", "HIP"),
    "elbow": ("WRIST", "ELBOW", "SHOULDER"),
    "hip": ("KNEE", "HIP", "SHOULDER"),
    "knee": ("ANKLE", "KNEE", "HIP"),
    "wrist": ("PINKY", "WRIST", "ELBOW"),
    "ankle": ("FOOT_INDEX", "ANKLE", "KNEE"),
}
CHOICES = [f"{side}_{joint}" for side in ("left", "right") for joint in JOINTS]


def angle(a, b, c):
    ab, cb = np.asarray(a) - b, np.asarray(c) - b
    denominator = np.linalg.norm(ab) * np.linalg.norm(cb)
    if denominator <= 0:
        return None
    return float(np.degrees(np.arccos(np.clip(np.dot(ab, cb) / denominator, -1, 1))))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--joints", nargs="+", required=True, choices=CHOICES)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.suffix.lower() != ".csv" or args.output.exists():
        parser.error("output must be a new .csv file")
    if len(set(args.joints)) != len(args.joints):
        parser.error("joint names must be unique")
    if not hasattr(mp, "solutions"):
        parser.error("this MediaPipe version does not provide solutions.pose")
    model_root = Path(mp.__file__).parent / "modules"
    models = [model_root / "pose_detection" / "pose_detection.tflite",
              model_root / "pose_landmark" / "pose_landmark_full.tflite"]
    if any(not model.is_file() for model in models):
        parser.error("required local pose model files are missing; no model will be downloaded")
    capture = cv2.VideoCapture(str(args.input))
    if not capture.isOpened():
        print("Error: could not open video.", file=sys.stderr)
        capture.release()
        return 1
    fps = capture.get(cv2.CAP_PROP_FPS)
    if not math.isfinite(fps) or fps <= 0:
        print("Error: video has no valid frame rate.", file=sys.stderr)
        capture.release()
        return 1
    rows = []
    detected = 0
    frame_index = 0
    try:
        with mp.solutions.pose.Pose(model_complexity=1, smooth_landmarks=True) as pose:
            while True:
                ok, frame = capture.read()
                if not ok:
                    break
                height, width = frame.shape[:2]
                result = pose.process(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
                landmarks = result.pose_landmarks.landmark if result.pose_landmarks else None
                for joint in args.joints:
                    side, name = joint.split("_", 1)
                    value = None
                    if landmarks:
                        names = [f"{side.upper()}_{point}" for point in JOINTS[name]]
                        points = [landmarks[getattr(mp.solutions.pose.PoseLandmark, n).value] for n in names]
                        if all(point.visibility >= 0.5 for point in points):
                            coords = [np.array([point.x * width, point.y * height]) for point in points]
                            value = angle(*coords)
                    if value is not None and math.isfinite(value):
                        detected += 1
                    else:
                        value = ""
                    rows.append((frame_index, frame_index / fps, joint, value))
                frame_index += 1
        if not detected:
            raise ValueError("no sufficiently visible joint angles were detected")
        with args.output.open("x", encoding="utf-8-sig", newline="") as out:
            writer = csv.writer(out)
            writer.writerow(["frame", "time_seconds", "joint", "angle_degrees_2d"])
            writer.writerows(rows)
        print(f"Processed {frame_index} frames with {detected} detected angles; review against the video.")
        return 0
    except (OSError, ValueError, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    finally:
        capture.release()


if __name__ == "__main__":
    sys.exit(main())

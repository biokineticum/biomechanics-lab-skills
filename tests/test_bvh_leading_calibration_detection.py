"""Tests for automatic detection of leading calibration / T-pose frames.

Uses the real public BVH files committed in examples/. Derived fixtures (copies
of those real files with row 0 removed, or with row 0 repeated) are written to a
temporary directory at test time and are labelled as derived; they are not
synthetic motion data.

Run from the repository root:  python -m unittest discover -s tests -v
"""
import contextlib
import csv
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples" / "public-cmu-mocap-bvh"
sys.path.insert(0, str(EX))

import bvh_calibration_frame as bcf  # noqa: E402

WALK = EX / "cmu_07_01_walk.bvh"
JUMP = EX / "cmu_13_39_jump.bvh"
SQUAT = ROOT / "examples" / "squat-bvh-proof" / "squat.bvh"
CLIP = ROOT / "examples" / "squat-bvh-proof" / "squat_one_rep.bvh"


def derive(src: Path, dst: Path, remove_row0: bool = False, repeat_row0: int = 0) -> Path:
    """Write a derived copy of a real BVH file (row 0 removed or repeated)."""
    lines = src.read_text(encoding="utf-8").splitlines()
    i = next(j for j, ln in enumerate(lines) if ln.strip() == "MOTION")
    n = int(lines[i + 1].split()[1])
    if remove_row0:
        del lines[i + 3]
        n -= 1
    if repeat_row0:
        lines[i + 3 : i + 3] = [lines[i + 3]] * repeat_row0
        n += repeat_row0
    lines[i + 1] = f"Frames: {n}"
    dst.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return dst


def detected(path) -> int:
    return bcf.detect_leading_calibration_frames(bcf.parse_bvh(path))["auto_detected_leading_calibration_frames"]


class TestLeadingCalibrationDetection(unittest.TestCase):
    def test_cmu_files_have_one_leading_calibration_frame(self):
        for p in (WALK, JUMP):
            d = bcf.detect_leading_calibration_frames(bcf.parse_bvh(p))
            self.assertEqual(d["auto_detected_leading_calibration_frames"], 1, p.name)
            self.assertEqual(d["auto_detection"], "leading_rest_pose_block_followed_by_channel_jump")
            self.assertGreaterEqual(d["jump_changed_channel_fraction"], 0.25)

    def test_non_cmu_files(self):
        # Axis Studio style export with an all-zero-rotation bind pose as row 0.
        self.assertEqual(detected(SQUAT), 1)
        # Clip cut from the same recording without the bind pose.
        self.assertEqual(detected(CLIP), 0)

    def test_row0_removed_copies_have_no_leading_calibration_frame(self):
        with tempfile.TemporaryDirectory() as d:
            for p in (WALK, JUMP, SQUAT):
                q = derive(p, Path(d) / f"derived_row0_removed_{p.name}", remove_row0=True)
                self.assertEqual(detected(q), 0, p.name)
                m = bcf.parse_bvh(q)
                recs, meta = bcf.export_rows(m)
                self.assertEqual(len(recs), len(m.rows))
                self.assertEqual(recs[0]["source_frame"], 0)

    def test_several_leading_calibration_frames(self):
        with tempfile.TemporaryDirectory() as d:
            for p, n in ((WALK, 317), (JUMP, 352)):
                # derived fixture: row 0 repeated twice -> 3 leading calibration rows
                q = derive(p, Path(d) / f"derived_row0_repeated_{p.name}", repeat_row0=2)
                self.assertEqual(detected(q), 3, p.name)
                m = bcf.parse_bvh(q)
                recs, meta = bcf.export_rows(m)
                self.assertEqual(len(recs), n - 1)
                self.assertEqual(recs[0]["source_frame"], 3)
                self.assertEqual(recs[0]["time_s"], 0.0)
                self.assertEqual(recs[0]["values"], m.rows[3])
                self.assertEqual(recs[-1]["source_frame"], n + 1)
                # legacy manual option still removes row 0 only
                recs, meta = bcf.export_rows(m, skip_calibration_frame=True)
                self.assertEqual(meta["calibration_mode"], "manual_skip_row0")
                self.assertEqual(recs[0]["source_frame"], 1)
                # keep option keeps everything
                recs, meta = bcf.export_rows(m, keep_calibration_frames=True)
                self.assertEqual(len(recs), n + 2)

    def test_leading_rest_pose_without_discontinuity_is_not_trimmed(self):
        # Derived fixture: the first motion row copied in front of the motion rows
        # (no calibration pose). Leading rows are not rest-pose frames -> 0.
        with tempfile.TemporaryDirectory() as d:
            q = derive(WALK, Path(d) / "derived_row0_removed_walk.bvh", remove_row0=True)
            m = bcf.parse_bvh(q)
            m.rows = [list(m.rows[0]), list(m.rows[0])] + m.rows
            self.assertEqual(
                bcf.detect_leading_calibration_frames(m)["auto_detected_leading_calibration_frames"], 0
            )

    def test_modes_conflict(self):
        m = bcf.parse_bvh(WALK)
        with self.assertRaises(ValueError):
            bcf.export_rows(m, skip_calibration_frame=True, keep_calibration_frames=True)

    def test_jump_events_auto_match_motion_rows_reference(self):
        m = bcf.parse_bvh(JUMP)
        detected_n = bcf.detect_leading_calibration_frames(m)["auto_detected_leading_calibration_frames"]
        auto = bcf.vertical_rise_events(m, first_source_frame=detected_n)
        ref = bcf.vertical_rise_events(m, exclude_calibration_frame=True)
        self.assertEqual(auto, ref)
        e = auto["events"][0]
        self.assertEqual(auto["baseline_m"], 0.948)
        self.assertEqual((e["start_source_frame"], e["peak_source_frame"], e["end_source_frame"]), (156, 193, 232))
        self.assertEqual((e["start_seconds"], e["displacement_cm"]), (1.2917, 51.905))

    def test_cli_auto_default_and_options(self):
        with tempfile.TemporaryDirectory() as d:
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(bcf.main([str(JUMP), "--out-dir", d]), 0)
            meta = json.loads((Path(d) / "cmu_13_39_jump_calibration_frame_auto.json").read_text())
            self.assertEqual(meta["calibration_mode"], "auto")
            self.assertEqual(meta["auto_detected_leading_calibration_frames"], 1)
            self.assertEqual(meta["exported_rows"], 351)
            with open(Path(d) / "cmu_13_39_jump_channels_auto.csv") as fh:
                rows = list(csv.reader(fh))
            self.assertEqual(rows[1][:3], ["1", "1", "0.0"])
            with open(EX / "cmu_13_39_jump_channels_motion_rows.csv") as fh:
                committed = list(csv.reader(fh))
            self.assertEqual(rows, committed)
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(bcf.main([str(JUMP), "--out-dir", d, "--keep-calibration-frames"]), 0)
            meta = json.loads((Path(d) / "cmu_13_39_jump_calibration_frame_all_rows.json").read_text())
            self.assertEqual(meta["exported_rows"], 352)
            self.assertEqual(meta["calibration_mode"], "keep_all_rows")
            with contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                bcf.main([str(JUMP), "--out-dir", d, "--keep-calibration-frames", "--skip-calibration-frame"])


if __name__ == "__main__":
    unittest.main()

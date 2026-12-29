"""Regression tests for prepended calibration / T-pose frame handling in CMU BVH files.

Uses only the real public CMU files committed in examples/ and examples/squat-bvh-proof/.
Run from the repository root:  python -m unittest discover -s tests -v
"""
import csv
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


def ranges(path):
    m = bcf.parse_bvh(path)
    return m, {(r["joint"], r["channel"]): r for r in bcf.raw_euler_range_summary(m)}


class TestCalibrationDetection(unittest.TestCase):
    def test_cmu_files_flag_row0(self):
        for p, n in ((WALK, 317), (JUMP, 352)):
            m = bcf.parse_bvh(p)
            self.assertEqual(len(m.rows), n)
            self.assertEqual(len(m.channels), 96)
            det = bcf.detect_calibration_frame(m)
            self.assertTrue(det["row0_likely_prepended_calibration_frame"], p.name)
            self.assertEqual(det["detection"], "cmu_prepended_calibration_pose")

    def test_cmu_row0_is_not_all_zero(self):
        m = bcf.parse_bvh(WALK)
        row0 = dict(zip(m.channels, m.rows[0]))
        nonzero = {c: v for c, v in row0.items() if c.endswith("rotation") and v != 0}
        self.assertEqual(
            nonzero,
            {
                "LeftUpLeg.Zrotation": -21.0,
                "RightUpLeg.Zrotation": 21.0,
                "Neck.Xrotation": -16.0,
                "Neck1.Xrotation": 21.0,
                "Head.Xrotation": 11.0,
                "LeftArm.Zrotation": -8.0,
                "RightArm.Zrotation": 8.0,
            },
        )
        # root position of row 0 is copied from row 1
        for c in ("Hips.Xposition", "Hips.Yposition", "Hips.Zposition"):
            k = m.channels.index(c)
            self.assertEqual(m.rows[0][k], m.rows[1][k])

    def test_zero_rotation_bind_pose_detected_and_clip_not_flagged(self):
        squat = ROOT / "examples" / "squat-bvh-proof" / "squat.bvh"
        clip = ROOT / "examples" / "squat-bvh-proof" / "squat_one_rep.bvh"
        self.assertEqual(bcf.detect_calibration_frame(bcf.parse_bvh(squat))["detection"], "zero_rotation_bind_pose")
        self.assertFalse(
            bcf.detect_calibration_frame(bcf.parse_bvh(clip))["row0_likely_prepended_calibration_frame"]
        )


class TestWalk0701(unittest.TestCase):
    def test_knee_channel_ranges_unchanged_by_row0(self):
        _, r = ranges(WALK)
        left = r[("LeftLeg", "Xrotation")]
        right = r[("RightLeg", "Xrotation")]
        self.assertEqual((left["all_rows_count"], left["motion_rows_count"]), (317, 316))
        self.assertEqual(left["all_rows_range_deg"], 71.42)
        self.assertEqual(left["motion_rows_range_deg"], 71.42)
        self.assertEqual(right["all_rows_range_deg"], 68.77)
        self.assertEqual(right["motion_rows_range_deg"], 68.77)

    def test_other_channels_do_change_on_walk(self):
        _, r = ranges(WALK)
        changed = [k for k, v in r.items() if v["range_changes_without_row0"]]
        self.assertEqual(len(r), 93)
        self.assertEqual(len(changed), 27)
        self.assertEqual(r[("LeftArm", "Zrotation")]["all_rows_range_deg"], 81.51)
        self.assertEqual(r[("LeftArm", "Zrotation")]["motion_rows_range_deg"], 8.28)
        self.assertEqual(r[("RightArm", "Zrotation")]["all_rows_range_deg"], 74.83)
        self.assertEqual(r[("RightArm", "Zrotation")]["motion_rows_range_deg"], 9.97)

    def test_matches_published_rom_summary(self):
        _, r = ranges(WALK)
        with open(EX / "cmu_07_01_walk_rom_summary.csv", encoding="utf-8-sig") as fh:
            for row in csv.DictReader(fh):
                got = r[(row["joint"], row["channel"])]
                self.assertEqual(got["all_rows_range_deg"], float(row["rom_deg"]), row)


class TestJump1339(unittest.TestCase):
    def test_knee_channel_ranges_352_vs_351_rows(self):
        _, r = ranges(JUMP)
        left = r[("LeftLeg", "Xrotation")]
        right = r[("RightLeg", "Xrotation")]
        self.assertEqual((left["all_rows_count"], left["motion_rows_count"]), (352, 351))
        self.assertEqual((right["all_rows_count"], right["motion_rows_count"]), (352, 351))
        self.assertEqual(left["all_rows_range_deg"], 106.37)
        self.assertEqual(right["all_rows_range_deg"], 112.26)
        self.assertEqual(left["motion_rows_range_deg"], 96.34)
        self.assertEqual(right["motion_rows_range_deg"], 99.86)
        self.assertEqual(left["motion_rows_min_deg"], 10.03)
        self.assertEqual(right["motion_rows_min_deg"], 12.40)

    def test_vertical_rise_event_both_scopes(self):
        m = bcf.parse_bvh(JUMP)
        a = bcf.vertical_rise_events(m)
        b = bcf.vertical_rise_events(m, exclude_calibration_frame=True)
        ea, eb = a["events"][0], b["events"][0]
        self.assertEqual(a["analysed_rows"], 352)
        self.assertEqual(b["analysed_rows"], 351)
        self.assertEqual(a["baseline_m"], 0.9523)
        self.assertEqual(
            (ea["start_source_frame"], ea["peak_source_frame"], ea["end_source_frame"]), (156, 193, 232)
        )
        self.assertEqual((ea["start_seconds"], ea["duration_seconds"], ea["displacement_cm"]), (1.3, 0.6333, 51.476))
        self.assertEqual(b["baseline_m"], 0.948)
        # source rows are preserved; seconds restart at source row 1
        self.assertEqual(
            (eb["start_source_frame"], eb["peak_source_frame"], eb["end_source_frame"]), (156, 193, 232)
        )
        self.assertEqual((eb["start_seconds"], eb["duration_seconds"], eb["displacement_cm"]), (1.2917, 0.6333, 51.905))
        with open(EX / "cmu_13_39_jump_events.csv", encoding="utf-8-sig") as fh:
            pub = next(csv.DictReader(fh))
        self.assertEqual(int(pub["start_frame"]), ea["start_source_frame"])
        self.assertEqual(float(pub["displacement_cm"]), ea["displacement_cm"])


class TestExport(unittest.TestCase):
    def test_keep_calibration_frames_keeps_all_rows_and_matches_published_channels_csv(self):
        m = bcf.parse_bvh(WALK)
        recs, meta = bcf.export_rows(m, keep_calibration_frames=True)
        self.assertEqual(len(recs), 317)
        self.assertEqual(meta["calibration_mode"], "keep_all_rows")
        self.assertFalse(meta["calibration_frame_excluded"])
        self.assertTrue(meta["row0_likely_prepended_calibration_frame"])
        with open(EX / "cmu_07_01_walk_channels.csv", encoding="utf-8-sig") as fh:
            pub = list(csv.DictReader(fh))
        self.assertEqual(len(pub), len(recs))
        for p, rec in zip(pub, recs):
            self.assertEqual(int(p["frame"]), rec["source_frame"])
            self.assertAlmostEqual(float(p["time_s"]), rec["time_s"], places=6)
            for c, v in zip(m.channels, rec["values"]):
                self.assertEqual(float(p[c]), v)

    def test_default_is_auto_and_excludes_detected_leading_frame(self):
        for p, n in ((WALK, 317), (JUMP, 352)):
            m = bcf.parse_bvh(p)
            recs, meta = bcf.export_rows(m)
            self.assertEqual(meta["calibration_mode"], "auto")
            self.assertEqual(meta["auto_detected_leading_calibration_frames"], 1)
            self.assertEqual(len(recs), n - 1)
            self.assertEqual(recs[0]["source_frame"], 1)
            self.assertEqual(recs[0]["time_s"], 0.0)

    def test_skip_excludes_row0_preserves_source_frame_and_resets_time(self):
        for p, n in ((WALK, 317), (JUMP, 352)):
            m = bcf.parse_bvh(p)
            recs, meta = bcf.export_rows(m, skip_calibration_frame=True)
            self.assertTrue(meta["calibration_frame_excluded"])
            self.assertEqual(len(recs), n - 1)
            self.assertEqual(recs[0]["source_frame"], 1)
            self.assertEqual(recs[0]["time_s"], 0.0)
            self.assertEqual(recs[1]["source_frame"], 2)
            self.assertAlmostEqual(recs[1]["time_s"], round(m.frame_time, 6), places=6)
            self.assertEqual(recs[-1]["source_frame"], n - 1)
            self.assertEqual(recs[0]["values"], m.rows[1])

    def test_skip_does_nothing_when_row0_not_flagged(self):
        m = bcf.parse_bvh(ROOT / "examples" / "squat-bvh-proof" / "squat_one_rep.bvh")
        recs, meta = bcf.export_rows(m, skip_calibration_frame=True)
        self.assertFalse(meta["calibration_frame_excluded"])
        self.assertEqual(len(recs), len(m.rows))
        self.assertIn("note", meta)

    def test_cli_writes_metadata_and_motion_rows(self):
        with tempfile.TemporaryDirectory() as d:
            rc = bcf.main([str(JUMP), "--out-dir", d, "--skip-calibration-frame"])
            self.assertEqual(rc, 0)
            meta = json.loads((Path(d) / "cmu_13_39_jump_calibration_frame_motion_rows.json").read_text())
            self.assertEqual(meta["exported_rows"], 351)
            self.assertEqual(meta["source_rows"], 352)
            with open(Path(d) / "cmu_13_39_jump_channels_motion_rows.csv") as fh:
                rows = list(csv.reader(fh))
            self.assertEqual(rows[0][:3], ["frame", "source_frame", "time_s"])
            self.assertEqual(rows[1][:3], ["1", "1", "0.0"])
            self.assertEqual(len(rows) - 1, 351)


class TestCommittedExampleOutputs(unittest.TestCase):
    def test_committed_range_files_match_recomputation(self):
        for stem, p in (("cmu_07_01_walk", WALK), ("cmu_13_39_jump", JUMP)):
            _, r = ranges(p)
            with open(EX / f"{stem}_raw_euler_ranges.csv") as fh:
                rows = list(csv.DictReader(fh))
            self.assertEqual(len(rows), 93)
            for row in rows:
                got = r[(row["joint"], row["channel"])]
                self.assertEqual(row["value_type"], "raw_euler_channel_deg")
                for key in (
                    "all_rows_min_deg",
                    "all_rows_max_deg",
                    "all_rows_range_deg",
                    "motion_rows_min_deg",
                    "motion_rows_max_deg",
                    "motion_rows_range_deg",
                ):
                    self.assertEqual(float(row[key]), got[key], (stem, row["joint"], row["channel"], key))


if __name__ == "__main__":
    unittest.main()

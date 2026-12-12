"""Regression tests for the video export planner.

Each fixture row pairs input overrides (in 'vary' order) with the full
approved plan (in 'output' order). Add cases to the matching group using
values recorded from the approved version of evaluate.
"""
import json
from pathlib import Path
import unittest

from subject import evaluate


SNAPSHOTS = json.loads(Path(__file__).with_name("approved_plans.json").read_text("utf-8"))
BASE = SNAPSHOTS["base"]


class ExportTests(unittest.TestCase):
    def assert_plan(self, case, expected):
        actual = evaluate(case.copy())
        self.assertIsInstance(actual, dict)
        self.assertEqual(expected, actual)
        for key, value in expected.items():
            # Numeric equality alone would accept floats and booleans.
            self.assertIs(type(actual[key]), type(value), key)

    def test_approved_plans_in_both_orientations(self):
        for name, group in SNAPSHOTS["groups"].items():
            for inputs, outputs in group["plans"]:
                case = BASE.copy()
                case.update(zip(group["vary"], inputs))
                plan = dict(zip(SNAPSHOTS["output"], outputs))
                with self.subTest(group=name, case=case):
                    self.assert_plan(case, plan)
                if case["width"] != case["height"]:
                    rotated = dict(case, width=case["height"], height=case["width"])
                    expected = dict(plan, width=plan["height"], height=plan["width"])
                    with self.subTest(group=name, case=rotated):
                        self.assert_plan(rotated, expected)

    def test_frame_rate_transitions(self):
        source = (12, 29, 30, 31, 32, 48, 58, 59, 60, 61, 62, 90, 118, 119, 120)
        at_30 = (12, 29, 30, 30, 16, 24, 29, 30, 30, 30, 30, 30, 30, 30, 30)
        at_60 = (12, 29, 30, 31, 32, 48, 58, 59, 60, 60, 31, 45, 59, 60, 60)
        for platform, rates in (
            ("review", at_30), ("social", at_60), ("web", at_60), ("archive", source)
        ):
            for quality in ("draft", "standard", "high"):
                expected = at_30 if quality == "draft" and platform != "archive" else rates
                for fps, result in zip(source, expected):
                    case = dict(BASE, platform=platform, quality=quality, fps=fps)
                    with self.subTest(case=case):
                        self.assertEqual(result, evaluate(case)["fps"])

    def test_stereo_budget_transitions(self):
        # At 440 kbps the minimum video and reduced audio just fit.
        # At 785 kbps the full stereo rate leaves exactly 500 kbps.
        for uplink, audio, video, status in (
            (439, 96, 256, "over_budget"),
            (440, 96, 256, "limited"),
            (441, 96, 256, "limited"),
            (442, 96, 257, "limited"),
            (784, 96, 531, "limited"),
            (785, 128, 500, "limited"),
            (786, 128, 500, "limited"),
        ):
            with self.subTest(uplink=uplink):
                result = evaluate(dict(BASE, platform="social", uplink_kbps=uplink))
                self.assertEqual(audio, result["audio_kbps"])
                self.assertEqual(video, result["video_kbps"])
                self.assertEqual(status, result["status"])

    def test_competing_limits_and_status(self):
        # A 51 MB limit over 100 seconds allows exactly 4,000 kbps in total.
        for mb, seconds, up, source, video, size, status in (
            (51, 100, 4999, 3872, 3871, 50988, "limited"),
            (51, 100, 5000, 3872, 3872, 51000, "ready"),
            (51, 100, 5001, 3873, 3872, 51000, "limited"),
            (51, 99, 5002, 3873, 3873, 50503, "ready"),
            (51, 101, 5000, 3872, 3832, 50995, "limited"),
            (1, 10800, 439, 256, 256, 484704, "over_budget"),
            (1, 1, 440, 256, 256, 45, "ready"),
            (1, 1, 440, 257, 256, 45, "limited"),
            (1, 1, 442, 257, 257, 46, "ready"),
        ):
            case = dict(BASE, limit_mb=mb, seconds=seconds, uplink_kbps=up, source_kbps=source)
            with self.subTest(case=case):
                plan = evaluate(case)
                self.assertEqual(video, plan["video_kbps"])
                self.assertEqual(size, plan["size_kb"])
                self.assertEqual(status, plan["status"])

    def test_first_width_above_video_minimum(self):
        for codec, color, first in (
            ("h264", "sdr", 452),
            ("hevc", "sdr", 604),
            ("hevc", "hdr10", 482),
            ("vp9", "sdr", 568),
        ):
            for width, expected in ((first - 2, 256), (first - 1, 256), (first, 257)):
                case = dict(BASE, width=width, height=354, fps=20, codec=codec, color=color)
                with self.subTest(case=case):
                    self.assertEqual(expected, evaluate(case)["video_kbps"])

    def test_exact_and_fractional_kilobytes(self):
        # Unrounded sizes are 51, 69.9975 and 83.0025 kB.
        for source, expected in ((400, 51), (549, 70), (651, 84)):
            case = dict(BASE, source_kbps=source, audio="silent", seconds=1)
            with self.subTest(case=case):
                self.assertEqual(expected, evaluate(case)["size_kb"])


if __name__ == "__main__":
    unittest.main()

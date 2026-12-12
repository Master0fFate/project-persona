"""Full plans recorded from the approved planner. Each group follows its grid order."""
import json
import unittest
from itertools import product
from pathlib import Path

from subject import evaluate


BASE = dict(platform="web", width=3001, height=1103, fps=47, seconds=53,
            source_kbps=100000, color="sdr", audio="surround", captions="closed",
            codec="auto", quality="standard", uplink_kbps=0, limit_mb=0)
PLATFORMS = ("review", "social", "web", "archive")
QUALITIES = ("draft", "standard", "high")
COLORS = ("sdr", "hdr10")
CODECS = ("auto", "h264", "hevc", "vp9")
LAYOUTS = ("silent", "mono", "stereo", "surround")
SNAPSHOTS = json.loads(Path(__file__).with_name("plans.json").read_text(encoding="utf-8"))


def grid(**axes):
    for values in product(*axes.values()):
        yield {**BASE, **dict(zip(axes, values))}


class ExportPlans(unittest.TestCase):
    def check_plans(self, group, cases):
        cases = list(cases)
        rows = SNAPSHOTS[group]
        self.assertEqual(len(cases), len(rows), group)
        for case, row in zip(cases, rows):
            with self.subTest(group=group, **case):
                expected = dict(zip(SNAPSHOTS["fields"], row))
                actual = evaluate(case)
                self.assertEqual(actual, expected)
                for key, value in expected.items():
                    self.assertIs(type(actual[key]), type(value), key)

    def test_format_and_audio_combinations(self):
        self.check_plans("formats", grid(platform=PLATFORMS, quality=QUALITIES,
            codec=CODECS, color=COLORS, captions=("none", "closed", "burn"), audio=LAYOUTS))

    def test_frame_rates(self):
        self.check_plans("fps", grid(platform=PLATFORMS, fps=range(12, 121)))
        self.check_plans("draft_fps", grid(platform=("social", "web", "archive"),
            quality=("draft",), fps=(29, 30, 31, 32, 48, 59, 60, 61, 62, 90, 119, 120)))

    def test_long_edges_in_both_orientations(self):
        edges = (241, 1279, 1280, 1281, 1919, 1920, 1921, 2559, 2560, 2561,
                 3839, 3840, 3841, 4097, 7679, 7680)
        self.check_plans("edges", (
            dict(case, width=w, height=h)
            for case in grid(platform=PLATFORMS, quality=QUALITIES)
            for edge in edges
            for w, h in ((edge, 719), (719, edge))))
        self.check_plans("portrait_hdr", grid(color=("hdr10",), height=edges, width=(240,),
            quality=QUALITIES, captions=("closed", "burn")))

    def test_aspect_ratios(self):
        pictures = [(240, 7680, 120), (7680, 240, 12), (1920, 1080, 24),
                    (1080, 1920, 30), (3840, 2160, 60), (2160, 3840, 50),
                    (4095, 4095, 59), (641, 361, 25), (7679, 4321, 96)]
        self.check_plans("aspect", (
            dict(case, width=w, height=h, fps=f)
            for case in grid(platform=PLATFORMS, quality=QUALITIES, color=COLORS)
            for w, h, f in pictures))

    def test_density_rounding_and_video_floor(self):
        # Smallest picture, rates near 256, exact divisions, and near-integer products.
        samples = [(240, 240, 12), (358, 356, 25), (372, 344, 25), (358, 358, 25),
                   (1000, 500, 25), (746, 522, 17), (726, 538, 17), (672, 546, 17),
                   (694, 552, 17), (706, 502, 17), (902, 494, 17), (1235, 879, 29)]
        self.check_plans("density", (
            dict(case, width=w, height=h, fps=f)
            for case in grid(quality=QUALITIES, codec=("h264", "hevc", "vp9"), color=COLORS)
            for w, h, f in samples))

    def test_source_and_platform_caps(self):
        self.check_plans("caps", (
            dict(case, width=7680, height=7680, fps=120, seconds=10800, source_kbps=rate)
            for platform, cap in zip(PLATFORMS, (3500, 12000, 32000, 100000))
            for case in grid(platform=(platform,), quality=QUALITIES, color=COLORS)
            for rate in sorted({256, cap - 1, cap, min(100000, cap + 1), 100000})))

    def test_audio_fallback_and_status_boundaries(self):
        # Each profile gives the initial audio rate and the rate at minimum video.
        profiles = [
            ("web", "h264", "silent", "standard", 0, 0),
            ("review", "auto", "surround", "standard", 64, 64),
            ("review", "vp9", "stereo", "high", 96, 96),
            ("social", "hevc", "stereo", "standard", 128, 96),
            ("social", "auto", "surround", "high", 192, 96),
            ("web", "hevc", "surround", "standard", 128, 96),
            ("web", "h264", "stereo", "high", 192, 96),
            ("web", "vp9", "surround", "standard", 384, 96),
            ("web", "auto", "surround", "high", 576, 96),
            ("archive", "vp9", "stereo", "standard", 128, 128),
            ("archive", "auto", "surround", "high", 576, 576),
        ]
        # At 7843 seconds, each MB adds exactly 1 kbps after truncation.
        def cases():
            for platform, codec, audio, quality, initial, low in profiles:
                case = dict(BASE, platform=platform, codec=codec, audio=audio,
                            quality=quality, source_kbps=1000, seconds=7843)
                for boundary in (256 + low, 500 + initial, 1000 + initial):
                    for budget in (boundary - 1, boundary, boundary + 1):
                        yield dict(case, limit_mb=budget)
                        yield dict(case, uplink_kbps=(5 * budget + 3) // 4)
        self.check_plans("budgets", cases())

    def test_small_targets_with_limited_audio_budget(self):
        # Even when the video target fits, a tight budget can change the audio.
        self.check_plans("small", grid(platform=PLATFORMS, width=(241,), height=(243,),
            fps=(12,), codec=("vp9",), audio=LAYOUTS, quality=QUALITIES,
            seconds=(7843,), limit_mb=(1, 352, 499, 600, 700)))

    def test_competing_limits_and_overhead(self):
        self.check_plans("limits", grid(platform=PLATFORMS, quality=("high",),
            color=("hdr10",), seconds=(400, 401, 10800), limit_mb=(0, 1, 51, 2000),
            uplink_kbps=(0, 1, 1249, 1250, 1251, 50000)))

    def test_source_limit_at_natural_picture_rate(self):
        # This picture needs exactly 1000 kbps at standard quality.
        self.check_plans("source", grid(width=(1000,), height=(500,), fps=(25,),
            source_kbps=(999, 1000, 1001), audio=("silent", "stereo"),
            seconds=(7843,), limit_mb=(0, 999, 1000, 1001, 1127, 1128, 1129)))

    def test_size_rounding_and_target_at_minimum(self):
        self.check_plans("size", grid(audio=("silent",), seconds=(1, 399, 400, 401),
            source_kbps=(256, 257, 399, 400, 401), uplink_kbps=(0, 319, 320, 322, 500)))


if __name__ == "__main__":
    unittest.main()

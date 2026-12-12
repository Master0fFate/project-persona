"""Regression cases for the approved video export planner."""
import json
from pathlib import Path
import unittest

from subject import evaluate


BASE = dict(platform="web", width=1280, height=720, fps=30, seconds=40,
            source_kbps=100000, color="sdr", audio="stereo", captions="closed",
            codec="auto", quality="standard", uplink_kbps=0, limit_mb=0)


class ExportPlanTests(unittest.TestCase):
    def check_fields(self, changes, **expected):
        with self.subTest(**changes):
            plan = evaluate(dict(BASE, **changes))
            self.assertEqual({key: plan[key] for key in expected}, expected)

    def test_approved_plans(self):
        # Complete plans frozen before the refactor. Compare keys and scalar types too.
        path = Path(__file__).with_name("approved.json")
        examples = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(len(examples), 460)
        for row, (case, expected) in enumerate(examples, 1):
            with self.subTest(row=row, case=case):
                plan = evaluate(case)
                self.assertEqual(plan, expected)
                for key, value in expected.items():
                    self.assertIs(type(plan[key]), type(value), key)

    def test_fps_keeps_fitting_rates_and_halves_only_when_exact(self):
        inputs = (12, 29, 30, 31, 32, 48, 58, 59, 60, 61, 62, 90, 118, 119, 120)
        at_30 = (12, 29, 30, 30, 16, 24, 29, 30, 30, 30, 30, 30, 30, 30, 30)
        at_60 = (12, 29, 30, 31, 32, 48, 58, 59, 60, 60, 31, 45, 59, 60, 60)
        for preset, standard, draft in (("review", at_30, at_30), ("social", at_60, at_30),
                                        ("web", at_60, at_30), ("archive", inputs, inputs)):
            for quality, rates in (("standard", standard), ("draft", draft)):
                for fps, result in zip(inputs, rates):
                    self.check_fields(dict(platform=preset, quality=quality, fps=fps), fps=result)

    def test_auto_uses_the_exported_long_edge(self):
        for edge, codec in ((2559, "h264"), (2560, "vp9"), (2561, "vp9")):
            for width, height in ((edge, 721), (721, edge)):
                self.check_fields(dict(width=width, height=height), codec=codec)
        self.check_fields(dict(width=721, height=2560, quality="draft"),
                          width=360, height=1280, codec="h264", captions="embedded")
        self.check_fields(dict(width=721, height=2560, color="hdr10"),
                          width=720, height=2560, codec="hevc", color="hdr10")

    def test_platform_overrides_interact_with_hdr_and_surround(self):
        for platform, requested, codec, captions, color, channels in (
            ("review", "hevc", "h264", "sidecar", "tone_map", 1),
            ("social", "vp9", "h264", "burn", "tone_map", 2),
            ("web", "vp9", "vp9", "sidecar", "tone_map", 6),
            ("web", "auto", "hevc", "embedded", "hdr10", 2),
            ("archive", "vp9", "hevc", "embedded", "hdr10", 6),
            ("archive", "h264", "h264", "embedded", "tone_map", 6)
        ):
            self.check_fields(dict(platform=platform, codec=requested, color="hdr10",
                                   audio="surround", width=2560),
                              codec=codec, captions=captions, color=color, channels=channels)

    def test_even_dimensions_are_applied_after_scaling(self):
        for platform, edge in (("review", 1280), ("social", 1920), ("web", 3840)):
            for long_edge, short_result in ((edge - 1, 720), (edge, 720), (edge + 1, 718)):
                self.check_fields(dict(platform=platform, width=720, height=long_edge),
                                  width=short_result, height=edge - 2 if long_edge < edge else edge)

    def test_rounding_at_each_codec_step(self):
        # 2225.664 rounds up to 2226. HEVC gives 1669.5, then HDR uses 1669.
        for codec, captions, color, rate in (
            ("auto", "closed", "hdr10", 2087), ("hevc", "burn", "tone_map", 1669),
            ("vp9", "closed", "tone_map", 1780), ("h264", "none", "tone_map", 2226)
        ):
            self.check_fields(dict(width=1288, color="hdr10", codec=codec, captions=captions),
                              color=color, video_kbps=rate)

    def test_stereo_reduction_and_video_floor(self):
        # Each pair straddles the floor, the audio switch, or the full target.
        for upload, audio, video, status in (
            (439, 96, 256, "over_budget"), (440, 96, 256, "limited"),
            (442, 96, 257, "limited"), (784, 96, 531, "limited"),
            (785, 128, 500, "limited"), (787, 128, 501, "limited"),
            (2924, 128, 2211, "limited"), (2925, 128, 2212, "ready"),
            (0, 128, 2212, "ready")
        ):
            self.check_fields(dict(uplink_kbps=upload), channels=2, audio_kbps=audio,
                              video_kbps=video, status=status)

    def test_budget_includes_surround_before_fallback(self):
        surround = dict(audio="surround", codec="vp9", quality="high")
        # At 1076 kbps there is room for 576 audio and exactly 500 video.
        for limit, seconds, channels, audio, video in (
            (17, 124, 2, 96, 979), (7, 51, 6, 576, 500), (18, 131, 6, 576, 501)
        ):
            self.check_fields(dict(surround, limit_mb=limit, seconds=seconds),
                              channels=channels, audio_kbps=audio, video_kbps=video,
                              status="limited")

    def test_lower_budget_wins_and_archive_ignores_only_upload(self):
        # Two decimal MB in 25 seconds permit 627 kbps with overhead.
        for upload, video, size in ((500, 304, 1275), (1000, 531, 1999)):
            self.check_fields(dict(limit_mb=2, seconds=25, uplink_kbps=upload),
                              video_kbps=video, audio_kbps=96, size_kb=size, status="limited")
        self.check_fields(dict(platform="archive", audio="surround", uplink_kbps=1,
                               limit_mb=2, seconds=25, quality="draft"),
                          channels=6, audio_kbps=384, video_kbps=256,
                          size_kb=2040, status="over_budget")

    def test_size_rounds_up_only_when_needed(self):
        # 400 kbps for one second is exactly 51 kB including overhead.
        for source, size in ((399, 51), (400, 51), (401, 52), (651, 84)):
            self.check_fields(dict(audio="silent", source_kbps=source, seconds=1),
                              audio_kbps=0, video_kbps=source, size_kb=size, status="ready")

    def test_source_cap_can_make_an_exact_fit_ready(self):
        for source, status in ((499, "ready"), (500, "ready"), (501, "limited")):
            self.check_fields(dict(source_kbps=source, uplink_kbps=785),
                              video_kbps=min(source, 500), status=status)


if __name__ == "__main__":
    unittest.main()

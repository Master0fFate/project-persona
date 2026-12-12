"""Public behavior of the approved video export planner."""

import json
from pathlib import Path
import unittest

from subject import evaluate


BASE = dict(platform="web", width=1500, height=1000, fps=25, seconds=400,
            source_kbps=100000, color="hdr10", audio="stereo", captions="closed",
            codec="auto", quality="standard", uplink_kbps=0, limit_mb=0)


class ExportRules(unittest.TestCase):
    def check_fields(self, expected, **changes):
        with self.subTest(**changes):
            actual = evaluate({**BASE, **changes})
            self.assertEqual({key: actual[key] for key in expected}, expected)

    def test_downscale_then_round_each_edge_down_to_even(self):
        for platform, quality, short, long in [
            ("review", "high", 718, 1280), ("social", "standard", 1078, 1920),
            ("web", "high", 2158, 3840), ("web", "draft", 718, 1280),
            ("archive", "draft", 4318, 7680),
        ]:
            self.check_fields(dict(width=short, height=long), platform=platform,
                              quality=quality, width=4319, height=7680)
        self.check_fields(dict(width=240, height=242), width=241, height=243)

    def test_halve_only_when_exact_and_within_limit(self):
        inputs = (29, 30, 31, 32, 48, 59, 60, 61, 62, 96, 119, 120)
        cap30 = (29, 30, 30, 16, 24, 30, 30, 30, 30, 30, 30, 30)
        cap60 = (29, 30, 31, 32, 48, 59, 60, 60, 31, 48, 60, 60)
        for platform, quality, expected in [
            ("review", "high", cap30), ("social", "draft", cap30),
            ("web", "draft", cap30), ("web", "standard", cap60),
            ("social", "high", cap60), ("archive", "draft", inputs),
        ]:
            for fps, result in zip(inputs, expected):
                self.check_fields(dict(fps=result), platform=platform, quality=quality, fps=fps)

    def test_web_auto_uses_output_long_edge(self):
        for edge, quality, codec in [
            (2559, "standard", "h264"), (2560, "standard", "vp9"),
            (2561, "standard", "vp9"), (3840, "draft", "h264"),
        ]:
            self.check_fields(dict(codec=codec), height=edge, quality=quality, color="sdr")

    def test_round_before_codec_and_again_before_hdr(self):
        # 3010.008 rounds up to 3011. HEVC gives 2258, then HDR gives 2822.5.
        for codec, captions, color, rate in [
            ("h264", "closed", "tone_map", 3011), ("vp9", "closed", "tone_map", 2408),
            ("hevc", "burn", "tone_map", 2258), ("auto", "closed", "hdr10", 2823),
        ]:
            self.check_fields(dict(color=color, video_kbps=rate), width=1502, height=1002,
                              codec=codec, captions=captions)

    def test_platform_caps_exclude_audio(self):
        for platform, rate in [("review", 3500), ("social", 12000),
                               ("web", 32000), ("archive", 100000)]:
            self.check_fields(dict(video_kbps=rate, status="ready"), platform=platform,
                              width=7680, height=7680, fps=120, quality="high", codec="h264")

    def test_audio_fallback_and_video_floor(self):
        # At 785 kbps the budget leaves exactly 500 kbps after stereo audio.
        for uplink, audio, video, status in [
            (439, 96, 256, "over_budget"), (440, 96, 256, "limited"),
            (442, 96, 257, "limited"), (784, 96, 531, "limited"),
            (785, 128, 500, "limited"), (787, 128, 501, "limited"),
        ]:
            self.check_fields(dict(audio_kbps=audio, video_kbps=video, status=status),
                              uplink_kbps=uplink)

    def test_high_quality_surround_can_drop_to_two_channels(self):
        for uplink, channels, audio, video in [
            (1344, 2, 96, 979), (1345, 6, 576, 500), (1347, 6, 576, 501),
        ]:
            self.check_fields(dict(channels=channels, audio_kbps=audio, video_kbps=video),
                              uplink_kbps=uplink, quality="high", codec="vp9", audio="surround")

    def test_source_cap_is_ready_and_size_rounds_up_once(self):
        # At 272 kbps, stereo makes the total exactly 400 kbps, or 51 kB for 1 s.
        for source, size in [(256, 49), (271, 51), (272, 51), (273, 52)]:
            self.check_fields(dict(status="ready", video_kbps=source, size_kb=size),
                              source_kbps=source, seconds=1)
        self.check_fields(dict(status="ready", video_kbps=256, audio_kbps=96),
                          source_kbps=256, uplink_kbps=440)

    def test_tighter_limit_wins_and_exact_fit_is_ready(self):
        # Each kbps adds 51 kB over 400 seconds, including overhead.
        for limit, uplink, video, size, status in [
            (0, 0, 2813, 149991, "ready"), (150, 3677, 2813, 149991, "ready"),
            (150, 3676, 2812, 149940, "limited"), (149, 3677, 2793, 148971, "limited"),
        ]:
            self.check_fields(dict(video_kbps=video, size_kb=size, status=status),
                              limit_mb=limit, uplink_kbps=uplink)

    def test_archive_ignores_uplink_and_keeps_surround_even_when_over(self):
        for limit, video, status in [(0, 7032, "ready"), (51, 616, "limited"),
                                     (26, 256, "over_budget")]:
            self.check_fields(dict(video_kbps=video, status=status, channels=6, audio_kbps=384,
                                   codec="hevc", captions="embedded", container="mov"),
                              platform="archive", quality="draft", fps=100, codec="vp9",
                              audio="surround", uplink_kbps=1, limit_mb=limit)


class ApprovedExports(unittest.TestCase):
    def test_complete_plans(self):
        """Frozen input/output pairs cover all categorical combinations and numeric edges."""
        data = json.loads(Path(__file__).with_name("exports.json").read_text(encoding="utf-8"))
        for group in ("formats", "boundaries", "mixed_limits"):
            with self.subTest(group=group):
                self.assertTrue(data[group])
                for index, (inputs, outputs) in enumerate(data[group]):
                    case = dict(zip(data["inputs"], inputs, strict=True))
                    expected = dict(zip(data["outputs"], outputs, strict=True))
                    actual = evaluate(case)
                    self.assertEqual(actual, expected, (index, case))
                    # Numeric equality alone also accepts booleans and floats.
                    for field, value in expected.items():
                        self.assertIs(type(actual[field]), type(value), (index, case, field))


if __name__ == "__main__":
    unittest.main()

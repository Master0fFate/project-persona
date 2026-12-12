# Video export planner

Write regression tests for `subject.evaluate(case)`. It returns one export plan as a flat JSON object. The rules below define the approved behavior of this service. Treat each platform name as a service preset.

## Input

Supply all 13 fields. Every combination in `domain.json` is valid. Integer limits include both endpoints. All data units are decimal. A rate of 1 kbps means 1,000 bits per second. A size of 1 MB means 1,000 kB.

| Field | Meaning |
| --- | --- |
| `platform` | Destination preset |
| `width`, `height` | Source dimensions in pixels |
| `fps` | Source frames per second |
| `seconds` | Duration in seconds |
| `source_kbps` | Source video rate, excluding audio |
| `color` | Source color format |
| `audio` | Source channel layout |
| `captions` | Requested caption mode |
| `codec` | Requested video codec or automatic selection |
| `quality` | Export quality |
| `uplink_kbps` | Available upload rate. Zero disables this limit. |
| `limit_mb` | Maximum file size. Zero disables this limit. |

## Picture

| Platform | Long edge in pixels | Maximum fps | Maximum video kbps |
| --- | ---: | ---: | ---: |
| review | 1280 | 30 | 3500 |
| social | 1920 | 60 | 12000 |
| web | 3840 | 60 | 32000 |
| archive | 7680 | 120 | 100000 |

For draft exports, also limit the long edge to 1280 pixels and the frame rate to 30 fps. This rule does not apply to archive exports.

Scale both dimensions by the same factor to fit the long edge limit. Never enlarge the image. Round each scaled dimension down to an even integer. Return the result as `width` and `height`.

Keep the source `fps` if it fits. Otherwise, use half the source rate if it is an integer within the limit. In all other cases, use the maximum rate.

## Format

Review and social always use h264. For archive, use hevc when the request is auto or vp9. For web, auto selects hevc for hdr10 input. For other web input, auto selects vp9 when the output long edge is at least 2560 pixels and h264 otherwise. Honor all remaining explicit codec choices.

Return the selected `codec`. Set `container` to mov for archive, webm for vp9 and mp4 for all other exports.

Keep `captions` set to none or burn when requested. Map closed captions to burn for social, sidecar for review or vp9, and embedded for all other exports.

Return `color` as sdr for sdr input. Keep hdr10 only if the selected codec is hevc and the export does not burn captions into the image. Use tone_map for all other hdr10 input.

## Rates and size

1. Start with 0, 1, 2 or 6 audio channels for silent, mono, stereo or surround input. Review allows at most 1 channel. Archive and vp9 allow all 6. Other exports allow at most 2. Use 0, 64, 128 or 384 kbps for 0, 1, 2 or 6 output channels. At high quality, add 32 kbps per output channel.
2. Use a picture density of 5 for draft, 8 for standard and 12 for high quality. Multiply output width, height, fps and density. Divide by 100,000 and round up to get the video rate in kbps. For hevc, multiply by 3/4 and round down. For vp9, multiply by 4/5 and round down. If the output retains hdr10, then multiply by 5/4 and round up. Set the target to at least 256 kbps, with the source video rate and the platform video rate as upper limits.
3. Start the total rate budget at the platform video maximum plus the audio rate. For an active upload limit, cap this budget at 80% of the uplink rate, rounded down. Archive ignores the upload limit. For an active file limit on any platform, also cap the budget at `limit_mb × 800000 / (102 × seconds)`, rounded down. This allows for 2% container overhead.
4. For exports other than archive with at least 2 channels, check whether the budget leaves less than 500 kbps after audio. If so, use 2 channels at 96 kbps for audio. Keep the same total budget. Return the final `channels` and `audio_kbps`.
5. Subtract the final audio rate from the budget. Clamp the result to the interval from 256 kbps through the video target. Return this as `video_kbps`.
6. Add the final video and audio rates. Return `size_kb` as this sum times `seconds × 102 / 800`, rounded up. The estimate excludes sidecar files.
7. Return `status` as over_budget if the sum of rates exceeds the budget. Otherwise, return limited if the video rate is below its target and ready if it reaches its target.

Return only the 12 named output fields. All numeric outputs are integers.

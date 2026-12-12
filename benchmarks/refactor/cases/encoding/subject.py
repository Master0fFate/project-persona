"""Plan a video export. All sizes and rates use decimal units."""

# Maximum long edge, frame rate and video rate.
_PROFILES = {
    "review": (1280, 30, 3500),
    "social": (1920, 60, 12000),
    "web": (3840, 60, 32000),
    "archive": (7680, 120, 100000),
}


def evaluate(case):
    """Return one export plan for a valid case from domain.json."""
    platform = case["platform"]
    quality = case["quality"]
    seconds = case["seconds"]
    max_edge, max_fps, max_rate = _PROFILES[platform]

    if quality == "draft" and platform != "archive":
        max_edge = min(max_edge, 1280)
        max_fps = min(max_fps, 30)

    # Fit the image into the target square. Chroma sampling needs even sides.
    edge = max(case["width"], case["height"])
    scale = min(max_edge, edge)
    width = case["width"] * scale // edge
    height = case["height"] * scale // edge
    width -= width % 2
    height -= height % 2

    fps = case["fps"]
    if fps > max_fps:
        if fps % 2 == 0 and fps <= 2 * max_fps:
            fps //= 2
        else:
            fps = max_fps

    codec = case["codec"]
    hdr = case["color"] == "hdr10"
    if platform in ("social", "review"):
        codec = "h264"
    elif codec == "auto":
        if platform == "archive" or hdr:
            codec = "hevc"
        elif max(width, height) >= 2560:
            codec = "vp9"
        else:
            codec = "h264"
    elif platform == "archive" and codec == "vp9":
        codec = "hevc"

    if platform == "archive":
        container = "mov"
    elif codec == "vp9":
        container = "webm"
    else:
        container = "mp4"

    captions = case["captions"]
    if captions == "closed":
        if platform == "social":
            captions = "burn"
        elif platform == "review" or codec == "vp9":
            captions = "sidecar"
        else:
            captions = "embedded"

    color = "sdr"
    if hdr:
        if codec == "hevc" and captions != "burn":
            color = "hdr10"
        else:
            color = "tone_map"

    channels = {"silent": 0, "mono": 1, "stereo": 2, "surround": 6}[case["audio"]]
    if platform == "review":
        channels = min(channels, 1)
    elif platform != "archive" and codec != "vp9":
        channels = min(channels, 2)
    audio_kbps = {0: 0, 1: 64, 2: 128, 6: 384}[channels]
    if quality == "high":
        audio_kbps += 32 * channels

    # Quality specifies hundredths of a bit per pixel per frame.
    density = {"draft": 5, "standard": 8, "high": 12}[quality]
    video = (width * height * fps * density + 99999) // 100000
    if codec == "hevc":
        video = video * 3 // 4
    elif codec == "vp9":
        video = video * 4 // 5
    if color == "hdr10":
        video = (video * 5 + 3) // 4
    target = min(max_rate, case["source_kbps"], max(256, video))

    # The upload allowance and file size both include the sound track.
    budget = max_rate + audio_kbps
    if case["uplink_kbps"] and platform != "archive":
        budget = min(budget, case["uplink_kbps"] * 4 // 5)
    if case["limit_mb"]:
        file_rate = case["limit_mb"] * 800000 // (102 * seconds)
        budget = min(budget, file_rate)

    if platform != "archive" and channels >= 2 and budget < audio_kbps + 500:
        channels = 2
        audio_kbps = 96

    video_kbps = min(target, max(256, budget - audio_kbps))
    total = video_kbps + audio_kbps
    size_kb = (total * seconds * 102 + 799) // 800
    if total > budget:
        status = "over_budget"
    elif video_kbps < target:
        status = "limited"
    else:
        status = "ready"

    return {
        "width": width,
        "height": height,
        "fps": fps,
        "codec": codec,
        "container": container,
        "color": color,
        "captions": captions,
        "channels": channels,
        "audio_kbps": audio_kbps,
        "video_kbps": video_kbps,
        "size_kb": size_kb,
        "status": status,
    }

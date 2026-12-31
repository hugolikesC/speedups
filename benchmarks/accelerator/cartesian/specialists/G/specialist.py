"""Exact storage sum for the fixed AM camera, sound and archive expression."""


def solve(tables, expr):
    """The formula is fixed by the AM schema described in README.md."""
    if not all(tables):
        return 0

    takes, cameras, sounds, archives = tables[:4]
    nt, nc, ns = len(takes), len(cameras), len(sounds)

    copies = frames = clips = manifests = 0
    for frame_header, clip_header, manifest, count in archives:
        copies += count
        frames += count * frame_header
        clips += count * clip_header
        manifests += count * manifest
    if not (copies or frames or clips or manifests):
        return 0

    seconds = units = camera_seconds = 0
    for action, lead, tail, simultaneous in takes:
        duration = action + lead + tail
        seconds += duration
        units += simultaneous
        camera_seconds += duration * simultaneous

    # A zero copy sum cancels pixels and sound, but weighted headers can survive.
    fps_sum = pixel_flow = 0
    if copies:
        for width, height, fps, pixel_bytes in cameras:
            fps_sum += fps
            pixel_flow += (width * height) * (fps * pixel_bytes)
        sound_flow = sound_headers = 0
        for rate, channels, sample_bytes, header in sounds:
            sound_flow += rate * (channels * sample_bytes)
            sound_headers += header
        audio = copies * nc * (nt * sound_headers + seconds * sound_flow)
    else:
        if frames:
            for row in cameras:
                fps_sum += row[2]
        audio = 0

    video = camera_seconds * (copies * pixel_flow + frames * fps_sum)
    fixed = nc * (units * clips + nt * manifests)
    total = ns * (video + fixed) + audio
    for unused in tables[4:]:
        total *= len(unused)
    return total

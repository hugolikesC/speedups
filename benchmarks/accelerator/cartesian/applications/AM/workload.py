"""Estimate camera and sound storage for an uncompressed shoot."""

from random import Random


def _take(rng):
    # Useful seconds, lead-in seconds, tail seconds, simultaneous cameras.
    kind = rng.randrange(10)
    if kind < 2:
        return rng.randint(3, 18), rng.randint(3, 8), rng.randint(2, 5), rng.randint(2, 4)
    if kind < 9:
        return rng.randint(15, 95), rng.randint(2, 5), rng.randint(1, 4), rng.choice((1, 1, 2))
    return rng.randint(90, 360), rng.randint(5, 12), rng.randint(3, 8), rng.randint(1, 3)


def _camera(rng):
    # Full rasters and widescreen crops, with fewer high-rate large frames.
    width, height = rng.choice((
        (1920, 1080), (2048, 858), (2048, 1080), (3840, 2160),
        (4096, 1716), (4096, 2160), (6144, 3240),
    ))
    rates = (24, 24, 25, 30, 48, 60) if width <= 4096 else (24, 25, 30)
    return width, height, rng.choice(rates), rng.choice((2, 3, 4, 6))


def _sound(rng):
    # One recording per take, independent of the number of cameras.
    channels = rng.choice((2, 2, 4, 6, 8))
    rate = rng.choice((48000, 48000, 96000))
    sample_bytes = rng.choice((2, 3, 3))
    header = 44 if channels == 2 else 4096
    return rate, channels, sample_bytes, header


def _archive(rng):
    frame_header, clip_header = rng.choice(((64, 4096), (512, 8192), (2048, 65536)))
    manifest = 1024 * rng.randint(2, 16)
    return frame_header, clip_header, manifest, rng.choice((1, 2, 2, 3))


def _fields(index):
    return tuple(("col", index, k) for k in range(4))


def generate(seed, n):
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("Expected 1 to 8192 planned takes")
    rng = Random(seed)
    tables = (
        tuple(_take(rng) for _ in range(n)),
        tuple(_camera(rng) for _ in range((n + 2) // 3)),
        tuple(_sound(rng) for _ in range((n + 5) // 6)),
        tuple(_archive(rng) for _ in range((n + 11) // 12)),
    )

    action, lead, tail, cameras = _fields(0)
    width, height, fps, pixel_bytes = _fields(1)
    rate, channels, sample_bytes, sound_header = _fields(2)
    frame_header, clip_header, manifest, copies = _fields(3)

    seconds = ("+", ("+", action, lead), tail)
    frame = ("+", ("*", ("*", width, height), pixel_bytes), frame_header)
    clip = ("+", clip_header, ("*", ("*", seconds, fps), frame))
    sound = ("+", sound_header, ("*", ("*", seconds, rate), ("*", channels, sample_bytes)))
    package = ("+", manifest, ("+", ("*", cameras, clip), sound))
    return tables, ("*", copies, package)

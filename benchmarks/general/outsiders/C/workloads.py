"""Per-frame additions and cumulative drawing budgets for chart layers."""
from random import Random


def label():
    return (
        "Progressive reveals of points, samples and labels on full-size charts",
        "Brief hover previews across a grid of miniature charts",
    )


def cases(seed):
    draw = Random(seed).random

    def between(a, b):
        return a + int(draw() * (b - a + 1))

    # Each chart has three overlays starting and finishing together.
    tracks = []
    for _ in range(between(4, 6)):
        frames = between(25, 60) * 6  # tenths of a second at 60 Hz
        for marks in (between(5000, 41000), between(240, 2400), between(20, 100)):
            tracks.append((marks, frames))

    # A gallery generates one short preview per card at 24 Hz.
    previews = []
    for _ in range(between(120, 190)):
        duration_ms = between(150, 700)
        frames = (24 * duration_ms + 500) // 1000
        previews.append((between(8, 96), frames))

    return {"ordinary": ("index", tuple(tracks)), "adverse": ("index", tuple(previews))}


def _encode(n):
    """One unsigned LEB128 value, least significant seven bits first."""
    if n < 128:
        return bytes((n,))
    groups = bytearray()
    while n > 127:
        groups.append(128 + n % 128)
        n //= 128
    groups.append(n)
    return bytes(groups)


def special(payload):
    """Factor a complete floor-rounded ramp into two shorter token counts."""
    operation, tracks = payload
    if operation != "index":
        raise ValueError(operation)
    results = []
    for marks, frames in tracks:
        base, highs = divmod(marks, frames)
        lows = frames - highs
        low = _encode(base)
        high = _encode(base + 1) if highs else b""
        while lows and highs:
            if lows >= highs:
                # Remove a common run of low tokens before every high.
                run, lows = divmod(lows, highs)
                high = low * run + high
            else:
                # Remove a common run of high tokens after every low.
                run, highs = divmod(highs, lows)
                low = low + high * run
        # The surviving count is also gcd(marks, frames).
        copies = lows or highs
        stream = (low if lows else high) * copies
        draw_count = (marks * (frames + 1) - frames + copies) // 2
        results.append((stream, draw_count))
    return tuple(results)

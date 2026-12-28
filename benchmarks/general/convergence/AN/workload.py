"""Recover the halftone carry at the left edge of a raster crop."""

from random import Random


def cases(seed):
    rng = Random(seed)
    # Each sample adds its coverage to the carry. A printed dot costs 255.
    wheel = bytes(range(255)) * 2
    table = tuple(wheel[ink:ink + 255] for ink in range(256))

    # Scanline prefixes of a print test chart with a shaded ramp and tint bars.
    width = 80 + int(33 * rng.random())
    gap = bytes(4 + int(5 * rng.random()))
    bars = gap.join(bytes([ink]) * width for ink in (0, 51, 102, 153, 204, 255))
    ramp_width = 8 * width
    histories = []
    for y in range(48):
        peak = 255 - 2 * y
        ramp = bytes(peak * x // (ramp_width - 1) for x in range(ramp_width))
        pixels = gap + ramp + gap + bars + gap
        initial = int(255 * rng.random())
        histories.append((initial, pixels))
    return {"Raster halftone carry at a crop boundary": (table, tuple(histories))}


def special(label, table, histories):
    """Each emitted dot removes exactly one full unit of coverage."""
    unit = len(table[0])
    return tuple((initial + sum(pixels)) % unit for initial, pixels in histories)

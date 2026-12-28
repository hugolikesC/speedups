"""Decide which brush spans can be painted entirely on blank pixels."""

from bisect import bisect_left
from random import Random


_WIDTH = 1024
_HEIGHT = 48


def label():
    return ("Check a brush stroke against rectangular marks in a raster drawing",
            "Check the same stroke against scattered stipple marks")


def _ink_runs(pixels):
    """Encode a binary scanline in its native left-to-right run order."""
    runs = []
    left = pixels.find(1)
    while left >= 0:
        right = pixels.find(0, left)
        if right < 0:
            right = len(pixels)
        runs.append((left, right))
        left = pixels.find(1, right)
    return tuple(runs)


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    ordinary, adverse = [], []
    for panel in range(3):
        brush = 9 + draw(9)
        origin = 192 + draw(_WIDTH - 384 - brush + 1)
        drift = draw(385) - 192

        # Rasterize clipped rectangles, including any overlap between marks.
        image = [bytearray(_WIDTH) for _ in range(_HEIGHT)]
        for _ in range(96):
            size = 3 + draw(12)
            x = draw(_WIDTH - size + 1)
            top = draw(_HEIGHT + 40) - 40
            bottom = top + 12 + draw(33)
            for y in range(max(top, 0), min(bottom, _HEIGHT)):
                image[y][x:x + size] = b"\x01" * size

        for y, line in enumerate(image):
            x = origin + drift * y // (_HEIGHT - 1)
            brush_span = (x, x + brush)
            ordinary.append((panel, brush_span, _ink_runs(line)))

            # A stipple texture has little continuity between scanlines.
            stipple = bytearray(_WIDTH)
            for _ in range(24 + draw(49)):
                size = 1 + draw(3)
                left = draw(_WIDTH - size + 1)
                stipple[left:left + size] = b"\x01" * size
            adverse.append((panel, brush_span, _ink_runs(stipple)))

    return {"ordinary": ("meeting", tuple(ordinary)),
            "adverse": ("meeting", tuple(adverse))}


def special(payload):
    """Search disjoint ink runs in stored order for each scanline."""
    _, rows = payload
    clear = []
    for _, (left, right), runs in rows:
        # A one-element tuple sorts before any run with the same start.
        stop = bisect_left(runs, (right,))
        clear.append(stop == 0 or runs[stop - 1][1] <= left)
    return tuple(clear)

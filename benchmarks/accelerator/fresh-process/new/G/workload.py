"""Horizontal inspections of an eight-bit paint mask."""

from math import isqrt
from random import Random


def _paint(rng, n, width):
    height = (n + width - 1) // width
    short = min(width, height)
    pixels = bytearray(n)
    for _ in range(rng.randint(6, 15)):
        cy, cx = divmod(rng.randrange(n), width)
        radius = rng.randint(max(1, short // 12), max(1, short // 4))
        feather = rng.randint(1, max(1, radius // 2))
        outer = radius * radius
        falloff = outer - (radius - feather) ** 2

        # The opaque core fades out linearly in squared distance.
        for y in range(max(0, cy - radius + 1), min(height, cy + radius)):
            base = y * width
            remaining = outer - (y - cy) ** 2
            reach = isqrt(remaining - 1)
            for x in range(max(0, cx - reach), min(width, n - base, cx + reach + 1)):
                alpha = min(255, 255 * (remaining - (x - cx) ** 2) // falloff)
                if alpha > pixels[base + x]:
                    pixels[base + x] = alpha
    return bytes(pixels)


def _inspections(rng, data, width, q):
    n = len(data)
    height = (n + width - 1) // width
    while q:
        top = rng.randrange(height) * width
        available = min(width, n - top)
        span = rng.randint((available + 1) // 2, available)
        left = top + rng.randrange(available - span + 1)
        depth = rng.randint(3, 12)
        mode = rng.randrange(3)
        if mode == 2:
            length = rng.randint(1, min(span, 64))
            sample = left + rng.randrange(span - length + 1)
            word = data[sample:sample + length]
        else:
            length = 1 << rng.randrange(min(7, span.bit_length()))
            word = bytes((255 * mode,)) * length

        # Clip at the end of the buffer, even for a partial final row.
        for start in range(left, min(n, left + depth * width), width):
            yield start, min(start + span, n), word
            q -= 1
            if q == 0:
                return


def generate(seed, n, q):
    """Return a row-major mask and exactly q horizontal searches."""
    if type(n) is not int or type(q) is not int:
        raise TypeError("n and q must be integers")
    if n < 1 or q < 0:
        raise ValueError("n must be positive and q nonnegative")
    rng = Random(seed)
    width = isqrt(n * rng.choice((1, 2, 3)))
    data = _paint(rng, n, width)
    return data, tuple(_inspections(rng, data, width, q))

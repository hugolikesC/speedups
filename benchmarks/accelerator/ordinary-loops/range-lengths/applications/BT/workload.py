"""Count the pixels in a catalogue of padded image previews.

Each preview pairs one content height with one content width. Both sizes
increase in fixed pixel steps. The two padding amounts give the extra rows
and columns across both edges of the image. An empty catalogue uses no
pixels.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    rows = isqrt(n)
    columns = (n + rows - 1) // rows if rows else 0
    h0 = rng.randint(1, 10)
    w0 = rng.randint(1, 10)
    dh = rng.randint(1, 3)
    dw = rng.randint(1, 3)
    pad_h = 2 * rng.randint(1, 3)
    pad_w = 2 * rng.randint(1, 3)
    return h0, rows * dh, dh, w0, columns * dw, dw, pad_h, pad_w


def total(h0, h_span, dh, w0, w_span, dw, pad_h, pad_w, /):
    pixels = 0
    for height in range(h0, h0 + h_span, dh):
        for width in range(w0, w0 + w_span, dw):
            pixels += (height + pad_h) * (width + pad_w)
    return pixels


def check(h0, h_span, dh, w0, w_span, dw, pad_h, pad_w, /):
    # Every height pairs with every width, so multiply the two sums.
    # Each span contains an exact number of equal steps.
    rows = h_span // dh
    columns = w_span // dw
    heights = rows * (h0 + pad_h) + dh * rows * (rows - 1) // 2
    widths = columns * (w0 + pad_w) + dw * columns * (columns - 1) // 2
    return heights * widths

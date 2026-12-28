"""Bounding boxes for successive selections from a recorded pen trajectory."""

from itertools import accumulate
from random import Random


_SIGNED = (0, 1, 2, 3, 4, 5, 6, 7, -8, -7, -6, -5, -4, -3, -2, -1)


def scan(data):
    """Include the starting point and every subsequent pen position."""
    x = y = xmin = xmax = ymin = ymax = 0
    delta = _SIGNED
    for code in data:
        x += delta[code >> 4]
        y += delta[code & 15]
        if x < xmin:
            xmin = x
        elif x > xmax:
            xmax = x
        if y < ymin:
            ymin = y
        elif y > ymax:
            ymax = y
    return len(data), (x, y), (xmin, ymin), (xmax, ymax)


def merge(a, b):
    n, (x, y), (left, bottom), (right, top) = a
    m, (u, v), (x0, y0), (x1, y1) = b
    return (n + m, (x + u, y + v),
            (min(left, x + x0), min(bottom, y + y0)),
            (max(right, x + x1), max(top, y + y1)))


def reference(data):
    """Materialize both coordinate sequences using arithmetic sign conversion."""
    xs = list(accumulate((((p // 16 + 8) % 16) - 8 for p in data), initial=0))
    ys = list(accumulate((((p + 8) % 16) - 8 for p in data), initial=0))
    return len(data), (xs[-1], ys[-1]), (min(xs), min(ys)), (max(xs), max(ys))


def _record(draw):
    trace = bytearray()
    while len(trace) < 48000:
        dx, dy = draw(11) - 5, draw(11) - 5
        for _ in range(12 + draw(48)):
            x, y = dx + draw(3) - 1, dy + draw(3) - 1
            trace.append(((x & 15) << 4) | (y & 15))
    return trace


def _straighten(trace, start, length):
    # Linearly interpolate a short stroke while preserving its two endpoints.
    stroke = trace[start:start + length]
    dx = sum(_SIGNED[c >> 4] for c in stroke)
    dy = sum(_SIGNED[c & 15] for c in stroke)
    x = y = 0
    for i in range(1, length + 1):
        u, v = dx * i // length, dy * i // length
        trace[start + i - 1] = (((u - x) & 15) << 4) | ((v - y) & 15)
        x, y = u, v


def cases(seed):
    rng = Random(seed)

    def draw(n):
        return int(rng.random() * n)

    trace = _record(draw)
    lo, hi = 4096, 28096
    docs = [bytes(trace[lo:hi])]
    for review in range(6):
        for step in range(7):
            # Six forward pans and one short return, with independent end trim.
            shift = 144 + draw(264)
            if step == 6:
                shift = -shift
            lo += shift
            hi += shift + draw(97) - 48
            if review % 2 and step == 3:
                center = lo + (hi - lo) // 2
                _straighten(trace, center - 512 + draw(1024), 48 + draw(96))
            docs.append(bytes(trace[lo:hi]))
        docs.append(bytes(trace[lo:hi]))  # Save again without changing the selection.
    return {"pen-trace-bounds": (scan, merge, docs)}

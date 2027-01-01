"""Sum the distances from registration lines to cuts on a printed roll.

Each reading measures millimetres along the feed direction from the last
line at or before the cut. A cut exactly on a line contributes zero.
The first cut is offset from a reference line. Each subsequent advance
is one full print repeat plus a signed feed error, all in millimetres.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    pitch = rng.randint(24, 72)
    offset = rng.randint(-12, 12)
    feed_error = rng.choice((-4, -3, -2, -1, 1, 2, 3, 4))
    return n, pitch, offset, feed_error


def total(n, pitch, offset, feed_error):
    distance = 0
    for i in range(n):
        distance += (feed_error * i + offset) % pitch
    return distance


def check(n, pitch, offset, feed_error):
    # Track the physical cutter position, including the full print repeats.
    cut = offset
    advance = pitch + feed_error
    distance = 0
    for _ in range(n):
        line = (cut // pitch) * pitch
        distance += cut - line
        cut += advance
    return distance

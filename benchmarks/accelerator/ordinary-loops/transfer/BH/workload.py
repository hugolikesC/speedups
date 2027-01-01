"""Sum the times from batch start to each inspection record, in milliseconds.

A conveyor camera records every fourth package. Near a splice in the
wrapping film it takes extra views to check the seals. The shift report
uses this sum to calculate the mean time at which records become available.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    stop = 4 * n + 1
    # The splice is logged against a sampled package near the batch midpoint.
    center = 4 * (1 + (max(0, n - 1) * rng.randint(44, 56) + 50) // 100)
    radius = 4 * n * rng.randint(18, 26) // 100
    feed_ms = rng.randint(120, 650)
    frame_ms = rng.randint(7, 20)
    standard_views = rng.randint(1, 3)
    extra_views = rng.randint(2, 5)
    return stop, center, radius, feed_ms, frame_ms, standard_views, extra_views


def total(stop, center, radius, feed_ms, frame_ms, standard_views, extra_views):
    elapsed = 0
    for unit in range(4, stop, 4):
        if (unit - center)**2 <= radius**2:
            elapsed += unit * feed_ms + (standard_views + extra_views) * frame_ms
        else:
            elapsed += unit * feed_ms + standard_views * frame_ms
    return elapsed


def check(stop, center, radius, feed_ms, frame_ms, standard_views, extra_views):
    samples = (stop - 1) // 4
    # Count multiples of four in the inclusive inspection band.
    first = max(4, center - radius)
    last = min(stop - 1, center + radius)
    extra = max(0, last // 4 - (first - 1) // 4)
    # Sampled package numbers sum to four times the triangular number.
    arrival_ms = 2 * samples * (samples + 1) * feed_ms
    frames = samples * standard_views + extra * extra_views
    return arrival_ms + frames * frame_ms

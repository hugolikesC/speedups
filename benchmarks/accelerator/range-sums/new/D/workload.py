"""Timing error across three-frame proof strips from a photo burst."""

from random import Random


def _score(frame_ms, lead_ms, follow_ms):
    last, middle, first = ("var", 0), ("var", 1), ("var", 2)
    before = ("-", ("*", frame_ms, ("-", middle, first)), lead_ms)
    after = ("-", ("*", frame_ms, ("-", last, middle)), follow_ms)
    return ("+", ("*", before, before), ("*", after, after))


def generate(seed, n):
    rng = Random(seed)
    frame_ms = rng.choice((5, 8, 10, 20, 25, 40, 50))
    lead_ms = 5 * rng.randint(4, 20)
    follow_ms = 5 * rng.randint(6, 30)
    return ((n,), (0, 1), (0, 0, 1)), _score(frame_ms, lead_ms, follow_ms)


def direct(bounds, expr):
    """Score each ordered triple, sharing the right gap for fixed later frames."""
    (frames,), (mid_base, mid_step), (first_base, _, first_step) = bounds
    before, after = expr[1][1], expr[2][1]
    frame_ms = before[1][1]
    lead_ms, follow_ms = before[2], after[2]
    total = 0
    for last in range(frames):
        for middle in range(mid_base + mid_step * last):
            right = (last - middle) * frame_ms - follow_ms
            right_square = right * right
            desired_first = middle * frame_ms - lead_ms
            for first in range(first_base + first_step * middle):
                left = desired_first - first * frame_ms
                total += left * left + right_square
    return total

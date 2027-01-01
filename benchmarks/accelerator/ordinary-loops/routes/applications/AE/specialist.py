"""Count shared audit labels by solving for one production index."""

from math import gcd


def total(first, stop, forward, latest, before, backward):
    # The two ranges overlap only within (lower, upper].
    lower = max(first - 1, before)
    upper = min(stop - 1, latest)
    if upper <= lower:
        return 0
    if forward == 1 and backward == -1:
        return upper - lower

    # Production index i matches the packing phase exactly when
    # forward*i is congruent to latest-first modulo the packing gap.
    gap = -backward
    common = gcd(forward, gap)
    delta = latest - first
    if delta % common:
        return 0

    # Divide out the common factor. Modulus one admits every index.
    stride = gap // common
    anchor = first
    if stride > 1:
        inverse = pow(forward // common, -1, stride)
        index = (delta // common * inverse) % stride
        anchor += forward * index

    # Every shared label has the form anchor + period*k. Subtract the
    # last index at or below each bound, including negative indices.
    period = forward * stride
    return (upper - anchor) // period - (lower - anchor) // period

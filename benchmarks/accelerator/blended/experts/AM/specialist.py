"""Score a leftward pixel sweep from one short cycle of squared errors.

The speed is odd and d is a power of two at most 32. Every d frames visit
every residue once. The error in ticks is d//2 minus the biased residue,
also for negative coordinates. One cycle therefore has squared error
d*(d*d+2)//12. The review window and each guide band are single intervals.
"""

from math import isqrt


# Fixed place values, independent of any layout. In radix 4096 the first
# 32 digits of ONES are all one. The shifted convolution numbers them 0..31.
_MASK = 4095
_BLOCK = (1 << (12 * 32)) - 1
_ONES = _BLOCK // _MASK
_INDEX = ((_ONES * _ONES) << 12) & _BLOCK


def _prefixes(a, b, d):
    """Pack F(0), ..., F(d-1) in 12-bit digits for the current motion."""
    # Before masking, each digit is at most 31 + 31*31.
    r = ((_INDEX * (a + d)) + _ONES * (b & (d - 1))) & (_ONES * (d - 1))

    # Square the residues independently. Each bit selects a five-bit
    # copy of its own digit, then contributes at its binary place value.
    square = r & ((r & _ONES) * 31)
    square += (r & (((r >> 1) & _ONES) * 31)) << 1
    square += (r & (((r >> 2) & _ONES) * 31)) << 2
    if d >= 16:
        square += (r & (((r >> 3) & _ONES) * 31)) << 3
    if d == 32:
        square += (r & (((r >> 4) & _ONES) * 31)) << 4

    # (d/2 - r)^2 is nonnegative. Convolution adds prefixes, the largest
    # at most 2736, so no borrow or carry passes between digits.
    errors = square + (d * d // 4) * _ONES - d * r
    return (errors * _ONES) << 12


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    half = d // 2
    mask = d - 1
    # The anchor starts at least 18 pixels out and moves less than one
    # pixel per frame. These first three frames always have unit weight.
    if n <= 3:
        e = half - (b & mask)
        score = e * e
        if n > 1:
            e = half - ((b + a) & mask)
            score += e * e
        if n > 2:
            e = half - ((b + 2 * a) & mask)
            score += e * e
        return score

    cycle = d * (d * d + 2) // 12
    # At least 10.5 pixels remain before zero, hence at least 11 frames
    # to the crossing. Neither the review nor the widest guide can apply.
    if b + a * (n - 1) >= 11 * d:
        periods = (n + half) // d
        tail = n - periods * d
        score = periods * cycle
        if not tail:
            return score
        # Use the nearer cycle boundary, adding or removing at most 16 frames.
        delta = 0
        for x in (range(tail) if tail > 0 else range(tail, 0)):
            error = half - ((b + a * x) & mask)
            delta += error * error
        return score + delta if tail > 0 else score - delta

    packed = _prefixes(a, b, d)

    def prefix(t):
        return (t // d) * cycle + ((packed >> (12 * (t & mask))) & _MASK)

    baseline = prefix(n)
    _, window, guide = expr[2]
    span = isqrt(window[4] * window[4] - 4 * window[5])
    start = (-window[4] - span) // 2
    stop = start + span + 1
    bonus = window[6] - 1
    left = prefix(start) if start < n else baseline
    right = prefix(stop) if stop < n else baseline
    score = baseline + bonus * (right - left)

    # A radius r covers exactly -r*d <= b-speed*x < (r+1)*d.
    # All windows contain the crossing before clipping. Prefix scores are
    # monotone, so min and max on them give the mass of the intersection.
    speed = -a
    previous = 1
    while type(guide) is tuple:  # At most two nested bands.
        radius = isqrt(-guide[5])
        enter = (b - (radius + 1) * d) // speed + 1
        if enter >= n:
            break
        leave = (b + radius * d) // speed + 1
        low = prefix(enter)
        high = prefix(leave) if leave < n else baseline
        overlap = min(high, right) - max(low, left)
        guide = guide[6]
        weight = guide[7] if type(guide) is tuple else guide
        score += (weight - previous) * (high - low + bonus * overlap)
        previous = weight
    return score

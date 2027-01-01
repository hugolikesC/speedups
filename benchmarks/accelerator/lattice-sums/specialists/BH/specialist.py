"""Sum the age of frames shown by the picture and mask compositor.

The two clocks advance together with a fixed lag strictly between zero
and one frame. Thus the mask index is the picture index or one less.
Both charges equal the picture clock minus the mask frame's start tick.
At refresh x this is lag + (mask + x*advance) % ticks. Python's positive
remainder makes this identity valid throughout negative preroll too.
"""

from math import gcd


def solve(n, left, rel, right, yes, no, total):
    """Use the common frame rate and the two prescribed age charges."""
    if not n:
        return 0
    advance, mask, ticks = right
    lag = left[1] - mask
    if n <= 3:
        age = lag + mask % ticks
        if n == 1:
            return age
        age += lag + (mask + advance) % ticks
        if n == 2:
            return age
        return age + lag + (mask + 2 * advance) % ticks

    # After division by g, the step and period are coprime. Each period
    # visits every residue from mask % g through mask % g + ticks - g
    # in steps of g, in some order. Keep twice the mean for half-tick means.
    g = gcd(advance, ticks)
    period = ticks // g
    tail = n % period
    twice_mean = 2 * (lag + mask % g) + ticks - g
    if not tail:
        return n * twice_mean // 2

    # Choose the nearer whole period. A negative tail subtracts refreshes
    # immediately before a cycle boundary, equivalent to indices tail..-1.
    if tail + tail > period:
        tail -= period
    age = (n - tail) * twice_mean // 2 + tail * lag
    if tail == 1:
        return age + mask % ticks
    if tail == -1:
        return age - (mask - advance) % ticks

    if tail < 0:
        mask += tail * advance
        count = -tail
    else:
        count = tail
    residue = mask % ticks + (mask + advance) % ticks
    if count > 2:
        # The allowed rate pairs have period at most 24. At most ten
        # more residues are needed even for a trillion refreshes.
        mask += advance
        for _ in range(count - 2):
            mask += advance
            residue += mask % ticks
    return age - residue if tail < 0 else age + residue

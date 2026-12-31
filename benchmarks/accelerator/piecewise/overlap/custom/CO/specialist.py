"""Energy in joules for the generated gallery lighting sequence."""

from math import isqrt


def solve(n, expr):
    # The bright interval starts first, then the slow cues begin. Lighting
    # returns to normal before the slow cues end. Both intervals are internal.
    _, power, duration = expr
    _, _, _, b, c, bright, dim = power
    _, _, _, d, e, slow, normal = duration

    # Each monic quadratic has integer roots at the first and last active cue.
    lit = isqrt(b*b - 4*c) + 1
    long = isqrt(d*d - 4*e) + 1
    # The centers are -b/2 and -d/2. Subtract their distance from
    # the sum of the half widths to count the bright, slow cues.
    both = (lit + long + d - b) // 2
    extra = slow - normal
    seconds = normal * n + extra * long
    lit_seconds = normal * lit + extra * both
    return dim * seconds + (bright - dim) * lit_seconds

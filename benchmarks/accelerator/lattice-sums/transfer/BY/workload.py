"""Squared resampling error on a synthetic unit ramp.

At integer source index i the signal value is i, including at negative
indices. The ideal output at tick x is P*x/Q. Two cursors have slightly
different rates near P/Q and start on opposite sides of the ideal time.
Both round down to a source index, even for negative source positions.

Normally the resampler holds the primary sample y. If the second cursor
is ahead, it averages samples y and y+1. The correction is limited to
half a sample regardless of how far apart the cursors drift. The score
sums squared errors in units of 1/(2Q) of a ramp step, so every residual
is integral. It includes the entire timeline without clipping.
"""

from math import isqrt
from random import Random


def generate(seed, n):
    rng = Random(seed)
    P, Q = rng.choice(((147, 160), (160, 147), (147, 80), (80, 147),
                       (49, 80), (80, 49)))

    # The faster cursor starts behind and eventually overtakes the other.
    # Its odd numerator preserves the full factor 2**21 in the reduced
    # denominator. The other numerator similarly preserves 3**14.
    binary = 2**21
    ternary = 3**14
    d, r = Q*binary, Q*ternary
    a = P*binary + 2*rng.randint(Q//2, Q-1) + 1
    p = P*ternary - 3*rng.randint(Q//2, Q) - 1
    b = -(d*rng.randint(6, 8)//32)
    q = r*rng.randint(6, 8)//32
    left = (a, b, d)
    right = (p, q, r)

    # Initial offsets are 6/32 to 8/32 of a sample before quantization.
    # Each drifts less than 1/1000 sample in 1,000 ticks. In that span
    # phases 0 through 1/8 always split and phases 3/8 through 5/8 agree.
    # Coprime P,Q give all Q phases every Q ticks. At least six cycles
    # fit, each starting with a split and containing at least six ticks
    # of each kind. The next cycle also begins within the span.

    # Expand (2Q*y - 2P*x + correction)**2 with correction Q or zero.
    quadratic = (4*P*P, -8*P*Q, 4*Q*Q, 0, 0, 0, 0)
    average = (Q*Q, -4*P*Q, 4*Q*Q) + quadratic
    hold = (0, 0, 0) + quadratic
    return n, left, "<", right, average, hold


def direct(n, left, rel, right, yes, no):
    """Simulate the two cursors and accumulate squared integer residuals."""
    a, b, d = left
    p, q, r = right
    half_step = isqrt(yes[0])
    source_step = 2*half_step
    ideal_step = isqrt(no[3])
    score = 0
    for x in range(n):
        y = (a*x+b)//d
        z = (p*x+q)//r
        error = source_step*y - ideal_step*x
        if y < z:
            error += half_step
        score += error*error
    return score

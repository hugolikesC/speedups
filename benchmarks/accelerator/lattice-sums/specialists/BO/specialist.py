"""Exact tooth scores from one residue class and at most twelve samples.

The encoder moves by a ticks modulo d, starting at right[1]. With
g = gcd(a,d) the ending positions in one cycle permute s + g*j for
0 <= j < d/g, where s is the starting residue modulo g. A step crossed
a tooth exactly when its ending position is below a. Those positions
form the first a/g terms of the same arithmetic progression in sorted
order, regardless of the order in which the encoder visits them.

For a progression of length k and spacing g, the mean is the midpoint
and the variance is ((k*g)**2 - g**2)/12. Reflection about the midpoint
cancels all odd central moments. Thus the mean square is mean**2 plus
variance, and the mean cube is mean**3 plus 3*mean*variance. The code
uses doubled midpoints to keep both cycle sums integral.
"""

from math import gcd


def solve(n, left, rel, right, yes, no, total):
    if not n:
        return 0
    advance, offset, pitch = left
    if n == 1:
        # x=0 and y=0 or 1. Only the second possibility is a handoff.
        return no[0] if offset < pitch else yes[0] + yes[2] + yes[5] + yes[9]

    # Recover the two weights and preload from the y² and y³ terms.
    square = pitch * pitch
    contact = no[5] // square
    impact = -yes[9] // (square * pitch)
    preload = (yes[5] - no[5]) // (3 * impact * square) - offset
    phase = right[1]
    base = 0

    if n > 4:
        g = gcd(advance, pitch)
        period = pitch // g
        cycles, n = divmod(n, period)
        if n + n > period:
            cycles += 1
            n -= period
        if cycles:
            s = phase % g
            gg = g * g
            mid = 2*s - g  # twice the mean position minus one pitch
            normal = period * (3*mid*mid + square - gg) // 12
            load = mid + advance + 2*preload
            hits = (advance // g) * load * (load*load + advance*advance - gg) // 8
            base = cycles * (contact*normal + impact*hits)
            if not n:
                return base
            if n < 0:
                # Back up to the start of the omitted suffix and deduct
                # its score in forward order from the rounded-up total.
                phase = (phase + n*advance) % pitch
                n = -n
                contact = -contact
                impact = -impact

    # The nearest whole period leaves at most half of 24 positions.
    middle = pitch // 2
    normal = hits = 0
    for _ in range(n):
        phase += advance
        if phase >= pitch:
            phase -= pitch
            load = phase + preload
            hits += load*load*load
        error = phase - middle
        normal += error*error
    return base + contact*normal + impact*hits

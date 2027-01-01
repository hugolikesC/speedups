"""Quote patterned fabric cuts by summing one lattice of displacements.

The layout advances by a fixed feed. The nearest gap has the same line
shifted by half an even pitch. Subtracting its position from the nominal
cut gives e = (feed*x + shift) % pitch - half. The earlier gap is passed
exactly when e < 0, including the forward tie e = -half. Both fees use
the same rate times e squared. This handles negative starting positions.
"""

from math import gcd


def solve(n, left, rel, right, yes, no, total):
    """Use the fabric layout's strict comparison and common quadratic rate."""
    if not n:
        return 0
    feed, phase, pitch = left
    shift = right[1]
    half = shift - phase
    if n == 1:
        # The first nominal gap index is -1 or 0, since |phase| < pitch.
        c = yes if phase % pitch >= half else no
        return c[0] if phase >= 0 else c[0] - c[2] + c[5]

    # no[5] is rate*pitch². At x=0, the difference between the advance
    # charge at y=0 and ordinary charge at y=1 isolates the overrun fee.
    pitch2 = pitch * pitch
    rate = no[5] // pitch2
    extra = yes[0] - no[0] - no[2] - no[5]
    cost = n * (no[0] - rate * phase * phase)

    tail = n
    if n > 8:
        step = gcd(feed, pitch)
        period = pitch // step
        copies, tail = divmod(n, period)
        if 2 * tail > period:
            copies += 1
            tail -= period

        if copies:
            # The reduced feed permutes the period. In sorted order the
            # errors are t - half + i*step, where t = shift % step.
            # Their mean is t - step/2 and variance (pitch² - step²)/12.
            # Count strictly negative errors by rounding the zero index up.
            if step == 1:
                advanced = half
                squares = pitch * (pitch2 + 2) // 12
            else:
                t = shift % step
                advanced = (half - t + step - 1) // step
                squares = period * (pitch2 + 2*step*step + 12*t*(t-step)) // 12
            cost += copies * (extra * advanced + rate * squares)
            if not tail:
                return cost

    # The nearest whole number of periods leaves at most 45 cuts.
    # A negative tail removes the suffix just before the period boundary,
    # which is equivalent to visiting cut indices from tail through -1.
    if tail < 0:
        shift += tail * feed
        tail = -tail
        extra = -extra
        rate = -rate
    advanced = squares = 0
    for point in range(shift, shift + tail * feed, feed):
        error = point % pitch - half
        if error < 0:
            advanced += 1
        squares += error * error
    return cost + extra * advanced + rate * squares

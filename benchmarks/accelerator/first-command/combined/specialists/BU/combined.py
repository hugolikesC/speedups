"""Exact totals for passenger delays and spare time on a bus route."""

from math import isqrt


def solve_curve(data):
    """Sum the rising delay before the marshal arrives and the fixed delay after."""
    n, (_, riders, delay) = data
    _, _, _, b, c, peak, normal = riders
    _, _, _, _, cutoff, ramp, managed = delay
    initial, growth = ramp[1], ramp[2][1]
    # Trip zero precedes both the peak and the marshal.
    if n < 2:
        return n * normal * initial

    # Both integer roots of the monic quadratic belong to the peak.
    # The marshal always starts after the first root and by the last.
    gap = isqrt(b * b - 4 * c)
    first = (-b - gap) // 2
    marshal = -cutoff
    stop = first + gap + 1
    if n < stop:
        first, marshal, stop = min(first, n), min(marshal, n), n

    # The two rising runs are arithmetic progressions with different loads.
    before = normal * first * (2 * initial + (first - 1) * growth)
    busy = peak * (marshal - first) * (2 * initial + (marshal + first - 1) * growth)
    after = managed * (peak * (stop - marshal) + normal * (n - stop))
    return (before + busy) // 2 + after


def solve_rounded(data):
    """Sum fleet waiting times by counting the suffix needing each extra bus."""
    n, extra, offset, headway, costs = data
    if not n:
        return 0
    # The offset is the initial circuit time plus headway minus one.
    # Start with twice the cost of using the first fleet size throughout.
    span = extra * (n - 1)
    first = offset // headway
    last, tail = divmod(offset + span, headway)
    total = n * first * (2 * (first * headway + costs[2]) - span)
    if first == last:
        return total // 2

    # Raising the fleet to q adds (2*q-1)*headway minus the circuit time.
    # For q = last-x this applies to the final y = 1+(headway*x+tail)//extra
    # scenarios. Their doubled increment is y*(A + 2*B*x + C*y).
    A, B, C = 2 * (last * headway - tail - 1) - extra, -2 * headway, extra
    n, a, b, d = last - first, headway, tail + extra, extra
    while n > 1:
        # Split y into u*x+v and a residual staircase with reduced slope.
        u, a = divmod(a, d)
        v, b = divmod(b, d)
        cross = B + C * u
        pairs = n * (n - 1) // 2
        squares = pairs * (2 * n - 1) // 3
        total += (n * v * (A + C * v) + pairs * (A * u + 2 * v * cross)
                  + squares * u * (B + cross))

        # Level h-x has width w = 1+(d*x+tail)//a. Its increment sums
        # to w*(A+C*(2*(v+h-x)-1)+cross*(2*n-1-w)). Exchanging axes
        # reduces d by the Euclidean algorithm from at most 43 seconds.
        h, tail = divmod(a * (n - 1) + b, d)
        if not h:
            return total // 2
        A, B, C = A + C * (2 * (v + h) - 1) + cross * (2 * n - 1), -C, -cross
        n, a, b, d = h, d, tail + a, a

    width = b // d
    return (total + width * (A + C * width)) // 2

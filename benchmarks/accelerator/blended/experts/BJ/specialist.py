"""Weft length by counting rows that cover each successive stripe thread.

Write s = -a and c = b/s, an integer. A row covers at least j threads if
abs(y) <= z = edge + radius + 1 - j, for j from 1 to the stripe width.
With y = floor(s*(c-x)/d), that condition gives the half-open row interval

    [c + 1 - ceil((z+1)*d/s), c + 1 + floor(z*d/s)).

All intervals start after row zero. The widest one also counts both tails.
There are at most twelve more levels, independent of the number of rows.
"""


from math import isqrt


def solve(n, a, b, d, expr, total):
    _, width, (_, passes, inlay) = expr
    ground = n * width
    if n <= 1:
        return ground

    _, tails, span = inlay[6]
    stripe = span[6]
    limit = (width - stripe) // 2           # edge - radius
    high = (limit + stripe - 1) * d        # (edge + radius) * d
    s = -a
    centre = b // s
    stop = n - centre - 1
    bias = d + s - 1
    left = (high + bias) // s
    if stop <= -left:
        return ground

    right = high // s
    if stop >= right:
        # The full crossing fits. No clipping inside the level sum.
        yarn = (left + right) * (tails + 1)
        for v in range(limit * d, high, d):
            yarn += (v + bias) // s + v // s
    elif stop <= 0:
        # Only levels with ceil((z+1)*d/s) > -stop have begun.
        yarn = (left + stop) * (tails + 1)
        first = max(limit, (-stop * s) // d)
        for v in range(first * d + bias, high + bias, d):
            yarn += v // s + stop
    else:
        yarn = (left + stop) * (tails + 1)
        for v in range(limit * d, high, d):
            end = v // s
            yarn += (v + bias) // s + (end if end < stop else stop)

    # The raised bands add whole passes. Within 13 rows of centre,
    # |y| <= 12 <= limit since s/d <= 12/13. At distance 14 only the
    # negative offset can reach -13, losing one thread on that row.
    square = centre * centre
    outer = isqrt(square - passes[5])
    if stop < -outer:
        return ground + yarn
    extra = outer + 1 + (outer if stop >= outer else stop)
    if stop >= outer and outer * s > limit * d:
        yarn -= 1
    detail = passes[6]
    if type(detail) is tuple:
        inner = isqrt(square - detail[5])
        if stop >= -inner:
            extra += inner + 1 + (inner if stop >= inner else stop)
    return ground + yarn + extra * (stripe + tails)

"""Sum both sides of the conveyor clock calibration in constant work.

Write k = -a and c = b/k. The inclusive steady interval contains c.
The magnitude at distance i to the right is ceil(k*i/d). On the left
it is floor(k*i/d). Dropping the first (d-1)/k zeros on the left leaves
the same ceiling sequence, since k divides d-1. Each side now has a
steady prefix and an in-tolerance prefix, which can end in either order.

Use distances multiplied by k and scores multiplied by 6*k. This keeps
the endpoints in clock numerator units and needs only one final division.
"""

from math import isqrt


def _squares(t, d, k):
    # Return 6*k times the sum of ceil(k*i/d)^2 for 1 <= i <= t/k.
    # Start with t/k copies of q^2. For each level s from 1 to j, deduct
    # (2s+1) for each of the floor(s*d/k) readings at or below that level.
    # The sum of s*(2s+1) is j*q*(4j+5)/6. For k=2, odd s lose half a
    # reading in the floor. Their (2s+1) sum is q*(j+2*(j%2))/2.
    j = t//d
    q = j+1
    cost = 6*t*q - d*j*(4*j+5)
    if k == 2:
        cost += 3*j + (6 if j & 1 else 0)
    return q*cost


def _side(end, steady, bonus, limit, weight, d, k):
    if end <= d:
        return 6*(end + bonus*steady)
    inner = 6*steady if steady <= d else _squares(steady, d, k)
    base = _squares(end, d, k) + bonus*inner
    if weight == 1:
        return base
    stop = limit*d
    if end <= stop:
        return base

    # Ties are normal. A full level spans d numerator units for k=1.
    # For k=2 it spans d-1 on odd levels and d+1 on even levels.
    # The tables are six times the ordinary and alternating sums of
    # squares through each possible tolerance (1 to 4).
    normal = d*(0, 6, 30, 84, 180)[limit]
    if k == 2:
        normal += (0, -6, 18, -36, 60)[limit]
    normal += bonus*(inner if steady <= stop else normal)
    return normal + weight*(base-normal)


def solve(n, a, b, d, expr, total):
    if n < 2:
        return 0
    _, phase, severity = expr[1]
    if n <= 3:
        # In both cases only the last mark lags, by one steady tick.
        return phase[6]

    # Recover the inclusive endpoints from their sum and product.
    endpoints, product = -phase[4], phase[5]
    first = 0
    if product:
        first = (endpoints - isqrt(endpoints*endpoints - 4*product))//2
    last = endpoints - first
    bonus = phase[6] - 1
    k = -a
    right = k*(n-1) - b
    steady = k*last - b
    left = b + 1 - d
    if right <= d and left <= 0:
        return (right + bonus*steady)//k

    score = _side(right, steady, bonus, severity[5], severity[6], d, k)
    if left > 0:
        steady = left - k*first
        lead = severity[7]
        if lead == 1:
            limit, weight = 0, 1
        else:
            limit, weight = -lead[5], lead[6]
        score += _side(left, steady if steady > 0 else 0, bonus, limit, weight, d, k)
    return score//(6*k)

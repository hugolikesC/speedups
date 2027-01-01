"""Sum puzzle review points using the periodic spacing of whole-point losses.

Let y0 be the opening score and j = y0 - y. The first level with j > i is
T[i] = 1 + (remainder + i*d)//loss. Changing j from i to i+1 changes
(j-h)^2 by 2*i+1-2*h. Summing backwards from the last squared error
therefore adds (2*h-2*i-1)*T[i] for each crossed boundary. Both sides
of the tolerance band and all three priorities use the same boundaries.
"""

from math import gcd


def _widths(k, h, period, stride, sums, weighted):
    """Sum (2*h-2*i-1)*T[i] over 0 <= i < k."""
    if period == 1:
        # T[i] is exactly affine.
        return (sums*k*(2*h-k) + stride*k*(k-1)*(6*h-4*k-1)//6)
    cycles, tail = divmod(k, period)
    center = 2*(h - cycles*period)
    result = center*sums[tail] - weighted[tail] + cycles*stride*tail*(center-tail)
    if cycles:
        # T[i + c*period] = T[i] + c*stride, so each cycle contributes
        # a quadratic in c. Sum its constant, linear and quadratic terms.
        area = sums[-1]
        result += cycles*(2*h*area - weighted[-1])
        if cycles > 1:
            tri = cycles*(cycles-1)//2
            result += tri*period*((2*h-period)*stride - 2*area)
            result -= 2*period*period*stride*tri*(2*cycles-1)//3
    return result


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, priority, points = expr
    _, report, penalty = points[6]
    high = penalty[7][1][2]
    practice = -priority[5]
    # On levels 0 through 6 even the smallest possible margin gives
    # floor(11 - 6*3/4) = 6, above the largest allowed surplus of 5.
    limit = min(n, practice)
    early = report*limit
    early += (b//d - high)**2
    if n == 1:
        return early
    for i in range(1, limit):
        excess = (b + a*i)//d - high
        early += excess*excess
    if n <= practice:
        return early

    ranked = priority[7]
    if type(ranked) is tuple:
        finals, last, ranked = -ranked[5], ranked[6], ranked[7]
        if finals >= n:
            last = ranked
    else:
        finals, last = n, ranked
    if n <= 7:
        for i in range(practice, n):
            excess = (b + a*i)//d - high
            early += (ranked if i < finals else last)*(report + excess*excess)
        return early
    loss = -a
    first, remainder = divmod(b, d)
    top = first - high
    end = (b - (high+1)*d)//loss + 1
    deficit = penalty[6][2][1][2]
    start = (b + deficit*d)//loss + 1

    # At most eleven entries for the supplied tick sizes and loss rates.
    unit = gcd(loss, d)
    period, stride = loss//unit, d//unit
    if period == 1:
        sums, weighted = 1 + remainder//loss, None
    else:
        sums, weighted = [0], [0]
        for i in range(period):
            t = 1 + (remainder + i*d)//loss
            sums.append(sums[-1] + t)
            weighted.append(weighted[-1] + (2*i+1)*t)

    # From end through start-1 inclusive, the review costs nothing.
    if n >= end:
        above = report*end + _widths(top, top, period, stride, sums, weighted)
    else:
        j = first - (b + (n-1)*a)//d
        above = n*(report + (top-j)**2) + _widths(j, top, period, stride, sums, weighted)
    result = ranked*above - (ranked-1)*early
    if finals < end and finals < n:
        j = first - (b + (finals-1)*a)//d
        prior = finals*(report + (top-j)**2) + _widths(j, top, period, stride, sums, weighted)
        result += (last-ranked)*(above-prior)
    if n <= start:
        return result

    # The lower tail starts from zero excess after exactly h whole drops.
    # Subtracting the width correction through h removes all earlier levels.
    h = first + deficit
    severity = penalty[6][1]
    baseline = _widths(h, h, period, stride, sums, weighted)
    j = first - (b + (n-1)*a)//d
    squared = n*(j-h)**2 + _widths(j, h, period, stride, sums, weighted) - baseline
    below = (n-start)*report + severity*squared
    if start < finals < n:
        j = first - (b + (finals-1)*a)//d
        squared = finals*(j-h)**2 + _widths(j, h, period, stride, sums, weighted) - baseline
        prior = (finals-start)*report + severity*squared
        result -= (last-ranked)*prior
    return result + last*below

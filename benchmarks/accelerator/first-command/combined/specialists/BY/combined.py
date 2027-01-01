"""Heat press time and swatch carton costs for a textile studio."""

from math import isqrt


def solve_curve(data):
    """Add one press pass per panel and one extra pass for reversible panels."""
    n, rule = data
    dwell = rule[6]
    warmup, saving, steady = -dwell[4], dwell[5][2][1], dwell[6]
    # The excess dwell falls by saving seconds until the press is warm.
    cold = min(n, warmup)
    total = n * steady + saving * cold * (2 * warmup + 1 - cold) // 2

    # The monic guard has two integral roots. Both panels are included.
    root_sum = -rule[3]
    gap = isqrt(root_sum * root_sum - 4 * rule[4])
    first = (root_sum - gap) // 2
    if first >= n:
        return total
    count = min(n - first, gap + 1)
    total += count * (steady + rule[5][2])
    extra = min(count, warmup - first)
    if extra > 0:
        total += saving * extra * (2 * (warmup - first) + 1 - extra) // 2
    return total


def solve_rounded(data):
    """Count all cartons, then subtract padding for each occupied slot."""
    n, a, b, d, c = data
    # c[2] includes padding for a full carton of empty slots.
    padding_credit = n * (2 * c[0] + c[1] * (n - 1)) // 2
    whole, b = divmod(b, d)
    cartons = n * whole

    # With a < d and b < d, write a*n+b = d*h+r. The number of
    # orders reaching carton h-t is (d*t+r)//a for 0 <= t < h.
    # Sum the integral slope and intercept, then repeat with the
    # remainder. The step a starts between one and five and decreases.
    while a:
        h, r = divmod(a * n + b, d)
        if not h:
            break
        slope, step = divmod(d, a)
        base, b = divmod(r, a)
        cartons += h * (slope * (h - 1) + 2 * base) // 2
        n, a, d = h, step, a
    return cartons * c[2] + padding_credit

"""Sample assignments for the two coffee blends.

The generator fixes the cost to x*y*(x+y-2), symmetric in the blends.
Keep all sums scaled by six. The prefix through y=t in one column is
P(x,t) = x*t*(t+1)*(3*x+2*t-5). The rectangle through (x,t) therefore
costs x*(x+1)*t*(t+1)*(x+t-2). Only the van and shift can need rounded
sums. Each uses at most one call, independent of the stock limits.
"""


def _ray(n, rate):
    """Sum P(x,rate*x) for 1 <= x <= n by the second to fourth powers."""
    t = n * (n + 1) // 2
    s = t * (2*n + 1) // 3
    q = s * (6*t - 1) // 5
    return rate * (rate * (3 + 2*rate) * q + 3*(1-rate)*t*t - 5*s)


def _wing(limit, rate):
    """Part of x+y <= limit with y > rate*x.

    Subtract P(x,rate*x) from P(x,limit-x) until the two edges meet.
    The coefficients below are the expansion in x of that difference.
    """
    n = limit // (rate + 1)
    t = n * (n + 1) // 2
    s = t * (2*n + 1) // 3
    q = s * (6*t - 1) // 5
    return (t * (limit*(limit+1)*(2*limit-5) + 3*(rate+1)*(rate-2)*t)
            + s * (5*(rate+1) + 3*limit*(3-limit))
            + q * (1-2*rate)*(rate+1)**2)


def _strip(start, stop, a, b, budget, fourth):
    """Sum P(x,floor((budget-a*x)/b)) for start < x <= stop."""
    if stop - start <= 8:
        # At most eight columns. Avoid constructing quartic weights for
        # a short piece between two almost coincident crossings.
        subtotal = 0
        for x in range(start + 1, stop + 1):
            y = (budget - a*x) // b
            subtotal += x*y*(y+1)*(3*x+2*y-5)
        return subtotal

    x = start + 1
    # Translate x in P, keeping the rounded value as the second variable.
    weights = (0, 0, x*(3*x-5), 0, 6*x-5, 3*x*(x-1),
               0, 3, 6*x-3, 2*x, 0, 0, 3, 2, 0)
    return fourth(stop - start, -a, budget - a*x, b, weights)


def solve(width, height, rules, c, cubic, fourth):
    if width < 2 or height < 2:
        return 0
    order, share_b, share_a, space, packing = rules
    r, s = -share_b[1], -share_a[0]
    a, b, van = space
    p, q, shift = packing
    h = height - 1

    # First omit the minimum order. Project the lower edge y=x/r onto
    # the stock, van and shift limits. Narrow columns may be empty but
    # the rounded upper edge never falls below the last excluded y.
    end = min(width - 1, r*h, r*van // (r*a+b), r*shift // (r*p+q))
    if not end:
        return 0
    # The van uses a < b litres and packing takes p > q seconds.
    # The upper slopes are s, 0, -a/b and -p/q in decreasing order.
    # Each crossing is the last integer x for the earlier of two lines.
    cut = min(end, h // s, van // (a+s*b), shift // (p+s*q))
    total = _ray(cut, s)
    if cut < end:
        flat = min(end, (van-b*h) // a, (shift-q*h) // p)
        if flat > cut:
            total += h*(h+1) * (flat*(flat+1)*(flat+h-2) - cut*(cut+1)*(cut+h-2))
            cut = flat
        if cut < end:
            split = min(end, (b*shift-q*van) // (b*p-a*q))
            if split > cut:
                total += _strip(cut, split, a, b, van, fourth)
                cut = split
            if cut < end:
                total += _strip(cut, end, p, q, shift, fourth)

    # Transpose the forbidden y < x/r triangle. In row y its columns
    # run from r*y+1 to end, so the cut is a rectangle minus a ray.
    rows = end // r
    if rows:
        total += _ray(rows, r) - end*(end+1)*rows*(rows+1)*(end+rows-2)

    # Orders below three already cost zero. For a larger minimum the
    # rejected triangle lies below half of both stocks since the order
    # rounds up at most 50% of the scarcer stock. It also fits
    # both budgets, each at least floor(55% of full demand). For size j
    # the unscaled sum is 4*choose(j+1,4). Remove its cumulative total,
    # adding back the two disjoint wings already excluded by the shares.
    limit = -order[2] - 1
    if limit >= 3:
        total -= (limit-2)*(limit-1)*limit*(limit+1)*(limit+2) // 5
        wing = _wing(limit, r)
        total += wing + (wing if r == s else _wing(limit, s))
    return total // 6

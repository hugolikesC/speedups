"""Sum the prices by number of sunflower scoops j.

For each viable j, the oat counts form one interval. Subtract two prefix
sums to price that interval. Its upper limit can switch from n to the
remaining fill capacity and then to the ingredient budget. The budget
needs at most six residue corrections for these prices. This ordering
assumes positive oat prices and strictly dearer hearts.
"""

from math import gcd


def _curve(first, step, count, c, d):
    """Sum z*(c-d*z) as z decreases by step, using the endpoint average."""
    last = first - step * (count - 1)
    ends = first * (c - d * first) + last * (c - d * last)
    # The quadratic exceeds the chord by d*step**2*i*(count-1-i).
    return count * (3 * ends + d * step * step * (count - 1) * (count - 2)) // 6


def total(params) -> int:
    n, h = params["n"], params["h"]
    if not n or not h:
        return 0
    a, b, p = params["oats"], params["hearts"], params["pouch"]
    low, high, budget = params["low"], params["high"], params["budget"]

    # Price the minimum feasible oat count max(1, low-j) against the budget.
    start = max(1, low - n)
    end = min(h, high - 1, (budget - a) // b, (budget - a * low) // (b - a))
    if start > end:
        return 0
    if start == end:
        lo = max(1, low - start)
        hi = min(n, high - start, (budget - b * start) // a)
        return (hi - lo + 1) * (2 * (p + b * start) + a * (lo + hi)) // 2

    # Twice the price of oats 1..k is k*(2*p+2*b*j+a*(k+1)).
    # With k = t-j, this is a quadratic in k for either fill boundary.
    base, slope = 2 * p + a, 2 * b - a
    twice = 0
    stop = min(end, low - 2)
    if stop >= start:
        t = low - 1
        twice -= _curve(t - start, 1, stop - start + 1, base + 2 * b * t, slope)

    # The budget covers min(n, high-j) if it covers either of those counts.
    full = min(end, max((budget - a * n) // b, (budget - a * high) // (b - a)))
    stop = min(full, high - n)
    if stop >= start:
        twice += n * (stop - start + 1) * (base + b * (start + stop) + a * n)
        start = stop + 1
    if full >= start:
        count = full - start + 1
        twice += _curve(high - start, 1, count, base + 2 * b * high, slope)
        start = full + 1

    if start <= end:
        # For m = budget-b*j and r = m % a, the prefix ends at (m-r)/a.
        # Its doubled price is (m*(c-m) - r*(c-r))/a. Only r repeats.
        m = budget - b * start
        count = end - start + 1
        c = base + 2 * budget
        value = _curve(m, b, count, c, 1)
        period = a // gcd(a, b)
        cycles, tail = divmod(count, period)
        r = m % a
        for i in range(min(count, period)):
            value -= (cycles + (i < tail)) * r * (c - r)
            r = (r - b) % a
        twice += value // a
    return twice // 2

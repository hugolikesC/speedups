"""Sum venue quotes by the number y of extra rehearsal blocks.

Write a for the soundcheck rate and b for the rehearsal rate. At fixed y,
extra costs rise in steps of a from b*y to the last affordable cost. For
F(t) = t*(t + a + 2*base), F(t) - F(t-a) = 2*a*(t + base). Each row thus
needs just two endpoint values. The time cap tightens faster than the cash
cap because 2*a > b. This relies on the venue's positive integer rates,
nonnegative budgets and the absence of gaps in the allowed soundcheck counts.
"""

from math import gcd


def _series(first, step, count, k):
    """Sum t*(t+k) on an arithmetic progression using sums of i and i²."""
    correction = step * (count - 1) * (6 * first + 3 * k + step * (2 * count - 1))
    return count * (6 * first * (first + k) + correction) // 6


def _cash(lo, hi, funds, a, b, k):
    # The unspent cash is (funds - b*y) % a. In one period it visits
    # every remainder congruent to funds modulo g exactly once.
    g = gcd(a, b)
    period = a // g
    copies, tail = divmod(hi - lo, period)
    sign = 1
    if 2 * tail > period:
        # Complete one more period and subtract its shorter unused end.
        copies += 1
        lo, tail, sign = hi, period - tail, -1
    whole = copies * _series(funds - funds % g, -g, period, k) if copies else 0
    if not tail:
        return whole
    unspent = (funds - b * lo) % a
    extra = 0
    for _ in range(tail):  # At most 22 rows for the supplied rates.
        last = funds - unspent
        extra += last * (last + k)
        unspent = (unspent - b) % a
    return whole + sign * extra


def total(params) -> int:
    n, h = params["n"], params["h"]
    if not n or not h:
        return 0
    base = params["base"]
    a, b = params["sound"], params["room"]
    slots, funds = params["slots"], params["funds"]
    stop = min(h, slots // 2 + 1, funds // b + 1)
    if stop == 1:
        last = min(n - 1, slots, funds // a)
        return (last + 1) * (2 * base + a * last) // 2

    # Initially all n soundcheck counts may fit. Both limits tighten as y rises.
    cost = a * (n - 1)
    full = max(0, min(stop, (slots - n + 1) // 2 + 1, (funds - cost) // b + 1))
    if full == stop:
        return n * stop * (2 * base + cost + b * (stop - 1)) // 2

    # At the time cap the extra cost is a*slots - (2*a-b)*y.
    # The first y where this fits the budget ends the cash-limited rows.
    drop = 2 * a - b
    split = min(stop, max(full, (a * slots - funds + drop - 1) // drop))
    k = a + 2 * base
    # Subtract every lower endpoint once, then add the three upper runs.
    result = -_series(-a, b, stop, k)
    if full:
        result += _series(cost, b, full, k)
    if split > full:
        result += _cash(full, split, funds, a, b, k)
    if split < stop:
        result += _series(a * slots - drop * split, -drop, stop - split, k)
    return result // (2 * a)

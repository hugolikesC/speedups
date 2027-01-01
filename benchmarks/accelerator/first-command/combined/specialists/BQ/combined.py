"""Exact hire budgets for overflow berths and kayak deliveries."""

from math import isqrt


def _berths(lo, hi, rule):
    # Each rule charges the positive part of growth*week + gap.
    growth, gap = rule[3], rule[4]
    first = max(lo, (-gap)//growth + 1)
    if first >= hi:
        return 0
    return (hi-first) * (growth*(first+hi-1) + 2*gap) // 2


def solve_curve(data):
    n, (_, rent, window) = data
    # The monic quadratic has the first and last repair weeks as roots.
    # Both belong to the repair window, so the upper bound needs one more.
    _, _, _, b, c, reduced, normal = window
    span = isqrt(b*b - 4*c)
    start = (-b - span) // 2
    if n <= start:
        return rent * _berths(0, n, normal)
    stop = min(n, start + span + 1)
    return rent * (_berths(0, start, normal) + _berths(start, stop, reduced)
                   + _berths(stop, n, normal))


def solve_rounded(data):
    n, a, b, d, c = data
    if not n:
        return 0
    # Handling and the cost of a single trip are both affine in the
    # order index. First charge every order for the final number of trips.
    final = (a*(n-1) + b) // d
    total = n*(c[0] + c[2]*final) + n*(n-1)//2 * (c[1] + c[4]*final)

    # Refund the prefix before each additional trip first becomes necessary.
    # That threshold advances by d every a trips. The kayak count rises
    # by at most three per order, so there are at most three progressions.
    first, remainder = divmod(b, d)
    changes = final - first
    half = c[4] // 2  # round-trip mileage makes this coefficient even
    for j in range(min(a, changes)):
        x = ((j+1)*d - remainder + a-1) // a
        m = (changes-j-1)//a + 1
        # Prefix length L = x + d*k for k from 0 to m-1. The trip bill
        # before L is c[2]*L + half*L*(L-1). Sum L and L squared.
        lengths = m*(2*x + d*(m-1)) // 2
        squares = m*x*x + d*m*(m-1)*(6*x + d*(2*m-1)) // 6
        total -= (c[2]-half)*lengths + half*squares
    return total

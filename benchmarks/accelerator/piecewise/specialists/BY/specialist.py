"""Exact packing payroll for the two production thresholds."""

from math import isqrt


def solve(n, expr):
    if not n:
        return 0
    _, wages, stretch = expr
    _, crew, daily = wages
    _, _, _, trend, margin, premium, ordinary = stretch
    opening = crew[1]
    award = ordinary[5]
    extra = premium[2][2]
    if n == 1:
        # The only shift attains the peak, so it earns both bonuses.
        return opening * (daily + extra) + award

    # A threshold with margin c gives (2*x - trend)**2 <= trend**2 + 4*c.
    # The regular test is strict. Subtract one before taking the root.
    square = trend * trend
    last = n - 1
    end = (trend + isqrt(square + 4 * ordinary[4] - 1)) // 2
    start = trend - end
    if start < 0:
        start = 0
    if end > last:
        end = last
    awards = (end - start + 1) * award

    # The stretch interval is contained in the regular interval.
    end = (trend + isqrt(square + 4 * margin)) // 2
    start = trend - end
    if start < 0:
        start = 0
    if end > last:
        end = last
    twice_opening = opening + opening
    twice_base = n * (twice_opening + last) * daily
    twice_extra = (end - start + 1) * (twice_opening + start + end) * extra
    return awards + (twice_base + twice_extra) // 2

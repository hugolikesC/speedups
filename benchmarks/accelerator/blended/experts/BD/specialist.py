"""Sum warehouse charges from one short table of tray balances.

Read the surplus days backwards, or anchor the schedule at the first
shortage and count missing trays forwards. Both give an increasing line.
All penalty changes are at most 31 days into the shortage. The tray
size is at most 24, so 32 prefix sums also cover a complete period.
"""

from math import isqrt


# Thirty-two 21-bit fields containing respectively 1 and the index 0..31.
# The low fields of the square of ONES are 1, 2, ..., 32.
_BLOCK = (1 << (21 * 32)) - 1
_ONES = _BLOCK // ((1 << 21) - 1)
_INDEX = (_ONES * _ONES - _ONES) & _BLOCK
_LOW_SIX = 63 * _ONES


def _prefix(m, step, d, table, twice):
    """Extend the tray prefix to any signed endpoint by complete periods."""
    q, r = divmod(m, d)
    # Each step of d days adds step trays. Here twice = 2*P(d) - step*d.
    # P(m) = q*P(d) + step*(d*q*(q-1)/2 + q*r) + P(r).
    # This identity also holds backwards, with P(-h) = -sum on [-h,0).
    return q * (twice + step * (m + r)) // 2 + ((table >> (21*r)) & 2047)


def solve(n, a, b, d, expr, total):
    if not n:
        return 0
    _, daily, review = expr
    storage = daily[7][1]
    fee = review[6]
    if n <= 2:
        # The first two balances are at least eight, above any tolerance.
        trays = b // d
        if n == 2:
            trays += (b + a) // d
        return trays * storage + n * fee

    step = -a
    tolerance = isqrt(-review[5])
    high = (b - (tolerance + 1) * d) // step + 1
    h = b // step + 1
    if n <= h:
        # All days have nonnegative balances. Reverse this prefix.
        origin = b - step * (n - 1)
    else:
        # floor((origin + step*j)/d) = -y(h+j), even for negative j.
        origin = step * h - b + d - 1

    # Form the 32 numerators simultaneously. Each z is in [0,55*d).
    # Rounding the reciprocal up changes z/d by at most z/2**15,
    # bounded by 1320/32768 < 1/d. The integer quotient is therefore exact.
    # Each scaled product fits 21 bits and each quotient fits six.
    numerators = origin * _ONES + step * _INDEX
    scaled = numerators * ((32767 + d) // d)
    trays = (scaled >> 15) & _LOW_SIX
    # Convolution with ones gives inclusive sums, all below 2048.
    # Shift one field so the field at index m sums days 0 through m-1.
    table = (trays * _ONES) << 21
    if n <= h:
        if n <= 32:
            stock = (table >> (21*n)) & 2047
        else:
            twice = 2 * ((table >> (21*d)) & 2047) - step * d
            stock = _prefix(n, step, d, table, twice)
        return storage * stock + fee * (high if high < n else n)

    twice = 2 * ((table >> (21*d)) & 2047) - step * d
    stock = _prefix(-h, step, d, table, twice)
    low = (b + tolerance * d) // step + 1
    cost = storage * stock + fee * (high + (n - low if n > low else 0))

    days = n - h
    missing = ((table >> (21*days)) & 2047 if days <= 32 else
               _prefix(days, step, d, table, twice))
    rate = daily[6][1]
    increase = -rate[5]
    standard = rate[7]
    if n <= increase:
        return cost + standard * missing

    # Apply the raised price to all shortages, refund the grace period,
    # and charge any final increment only on the last suffix.
    later = rate[6]
    if type(later) is tuple:
        raised = later[7]
        second = -later[5]
        if n > second:
            before = (table >> (21*(second - h))) & 2047
            cost += (later[6] - raised) * (missing - before)
    else:
        raised = later
    grace = (table >> (21*(increase - h))) & 2047
    return cost + raised * missing - (raised - standard) * grace

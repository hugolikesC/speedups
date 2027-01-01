"""Price the harvest by cooler levels and the short interval of hot days.

Once demand reaches a given cooler count, later days need at least that
many. Count days before each increase to subtract unused capacity from
the final count times the season length. Regular increases also allow
a closed form for the heat charge. Other increases have a short cycle.
"""

from math import gcd, isqrt


def _unused(k, a, offset, d):
    """Sum k irregular arrival days, floor((offset + j*d)/a), from j=0."""
    if k < 2:
        return k * (offset // a)

    days = 0
    if k > 6:
        # After p levels every arrival shifts by q days. In the first
        # period the residues modulo p of offset//g + j*q are 0..p-1
        # in some order. Subtracting their sum gives the period total.
        g = gcd(a, d)
        p, q = a // g, d // g
        cycles, k = divmod(k, p)
        period = offset // g + (p - 1) * (q - 1) // 2
        days = cycles * (period + k * q) + p * q * cycles * (cycles - 1) // 2

    # The generator has a <= 12, hence fewer than twelve terms.
    for numerator in range(offset, offset + k * d, d):
        days += numerator // a
    return days


def solve(n, a, b, d, expr, total):
    """Use the small growth rates directly, without a general moment sum."""
    if not n:
        return 0
    _, rent, heat = expr[1][2]
    initial = b // d
    # Heat starts no earlier than day five. Both opening days fit locally.
    if n <= 2:
        return rent * (initial if n == 1 else initial + (a + b) // d)
    last = (a * (n - 1) + b) // d
    supply = expr[2]
    local = -supply[5]

    gap = 0 if d % a else d // a
    if gap:
        # Level k arrives on day k*gap - advance. Above threshold c,
        # sum n + advance - k*gap for k from c+1 through last.
        advance = b // a
        twice = 2 * (n + advance) - (last + 1) * gap
        cooler_days = n * initial + (last - initial) * (twice - initial * gap) // 2
    else:
        # The first day with y >= initial+1 is ceil(((initial+1)*d-b)/a).
        offset = (initial + 1) * d - b + a - 1
        cooler_days = n * last - _unused(last - initial, a, offset, d)

    cost = rent * cooler_days
    if last > local:
        # The initial one or two coolers always fit in local stock.
        if gap:
            borrowed = (last - local) * (twice - local * gap) // 2
        else:
            borrowed = cooler_days - n * local + _unused(local - initial, a, offset, d)
        extra = supply[6]
        if extra[0] == "+":
            _, extra, dispatch = extra
            limit = -dispatch[5]
            if last > limit:
                start = ((limit + 1) * d - b + a - 1) // a
                cost += (n - start) * dispatch[6]
        cost += borrowed * extra[1]

    _, factor, margin = heat[6]
    span = isqrt(margin[1])
    left = -heat[4] // 2 - span
    if n <= left + 1:
        return cost

    # On day left+t the positive heat weight is t*(2*span-t).
    # Its prefix through t, multiplied by six, is
    # t*(t+1)*(6*span-1-2*t). Subtract the prefix missed by each
    # cooler added during this interval, at most nine extra levels.
    end = min(n - 1 - left, 2 * span - 1)
    origin = a * left + b
    first_hot = (origin + a) // d
    last_hot = (origin + a * end) // d
    scale = 6 * span - 1
    weighted = last_hot * end * (end + 1) * (scale - 2 * end)
    changes = last_hot - first_hot
    if gap and changes >= 3:
        # The last missed positions t form an arithmetic progression.
        # Its third central moment vanishes. For cubic G the mean of
        # G(t) is G(mean) + G''(mean)*variance/2, exactly.
        mean2 = (first_hot + last_hot + 1) * gap - 2 * (advance + left + 1)
        variance12 = gap * gap * (changes * changes - 1)
        weighted -= changes * (mean2 * (mean2 + 2) * (scale - mean2)
                               + (2 * span - 1 - mean2) * variance12) // 4
    else:
        for level in range(first_hot + 1, last_hot + 1):
            t = (level * d - origin - 1) // a
            weighted -= t * (t + 1) * (scale - 2 * t)
    return cost + factor * (weighted // 6)

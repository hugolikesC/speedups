"""Count ink for consecutive motor housing serials in complete groups of ten.

Let F(s) charge serials 0 through s-1, C(q) charge a single serial, and
P(r) charge the digits below r. When s = 10*q + r and q is positive,

    F(s) = 10*(F(q) - prices[0]) + q*P(10) + r*C(q) + P(r).

Each complete group prints its prefix ten times, except that the first group
has no prefix. Its units still include the printed zero for serial 0.
The remaining r numbers all have prefix q. For s < 10, F(s) is simply P(s).
"""


def _before(stop, prices, prefix):
    # Unroll the recurrence from the units digit upwards. The expression
    # still to charge is scale * F(stop) + suffix * C(stop).
    scale = 1
    suffix = ink = 0
    full = prefix[10]
    correction = 10 * prices[0]
    while stop >= 10:
        stop, digit = divmod(stop, 10)
        ink += scale * (stop * full + prefix[digit] - correction)
        ink += suffix * prices[digit]
        # C(10*q + digit) = C(q) + prices[digit], since q is positive.
        suffix += scale * digit
        scale *= 10
    return ink + scale * prefix[stop] + suffix * prices[stop]


def total(n, first, prices):
    if not n:
        return 0
    prefix = [0]
    for price in prices:
        prefix.append(prefix[-1] + price)
    ink = _before(first + n, prices, prefix)
    if first:
        ink -= _before(first, prices, prefix)
    return ink

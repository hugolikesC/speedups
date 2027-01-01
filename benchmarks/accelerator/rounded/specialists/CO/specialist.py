"""Total the mill's quadratic charge for unused kilogram allowances."""

from math import gcd


def _tail(n, a, b, d, price):
    if not a:
        return n * b * (b + price)
    if n <= 10:
        cost = 0
        for _ in range(n):
            cost += b * (b + price)
            b = (b + a) % d
        return cost

    # H(z) = z*(z-a)*(2*z-a+3*price) has forward difference
    # H(z+a)-H(z) = 6*a*z*(z+price). Telescope up to the next shift.
    wraps, end = divmod(b + n * a, d)
    offset = 3 * price - a
    change = end * (end - a) * (2 * end + offset) - b * (b - a) * (2 * b + offset)
    if wraps:
        # Restore H(z+d)-H(z) at each wrap. In reverse order the landing
        # residues z are (end+j*d) % a. Their tariff is again quadratic.
        gap = d - a
        rest = _tail(wraps, d % a, end % a, a, price + gap)
        change += d * (wraps * gap * (2 * d + offset) + 6 * rest)
    return change // (6 * a)


def solve(n, a, b, d, c):
    # The generator guarantees 0 < a < d, 0 <= b < d and a charge of
    # r*(r+price) where r is the unused capacity modulo one tonne.
    price = -c[2] // d - 2 * b
    if n <= 10:
        return _tail(n, a, b, d, price)
    g = gcd(a, d)
    period = d // g
    if 2 * n <= period:
        return _tail(n, a, b, d, price)
    tail = n % period
    # A cycle visits first, first+g, ..., first+d-g exactly once.
    first = b % g
    mean6 = 6 * first * (first + price) + (d - g) * (2 * d - g + 3 * (price + 2 * first))
    if not tail:
        return n * mean6 // 6
    if tail * 2 <= period:
        return (n - tail) * mean6 // 6 + _tail(tail, a, b, d, price)
    # Subtract the missing suffix when it is shorter than the partial cycle.
    missing = period - tail
    start = (b + tail * a) % d
    return (n + missing) * mean6 // 6 - _tail(missing, a, start, d, price)

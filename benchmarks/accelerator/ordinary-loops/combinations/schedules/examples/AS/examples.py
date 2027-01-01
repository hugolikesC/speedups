"""Count nanoseconds when two foyer displays show the same event notice.

Both displays cycle through m notices. One holds each notice twice as
long as the other. The short examples use a scaled clock. Longer runs
use seven and fourteen second holds and can end partway through a hold.
"""


def total(n, a, b, m, u, v):
    return sum(((i + u) // a) % m == ((i + v) // b) % m for i in range(n))


def _matches(n, a, b, m, u, v):
    # Put the fast display first. Write i + v = b*j + r, 0 <= r < b.
    # Since b = 2*a, the unwrapped displays read 2*j + q and j,
    # where q = (r + u - v) // a. A match requires j = -q modulo m.
    if a > b:
        a, b, u, v = b, a, v, u
    q, offset = divmod(u - v, a)
    period = b * m
    count = 0
    lo = 0
    # Within a slow hold q is constant on at most three intervals.
    # Each interval appears once per period at the matching value of j.
    for hi in (a - offset, b - offset, b):
        start = (-q % m) * b + lo
        width = hi - lo
        # A signed prefix counts full periods and a clipped final window.
        # Subtract the two prefixes to cover [v, v+n), even before zero.
        before, head = divmod(v - start, period)
        after, tail = divmod(v + n - start, period)
        count += (after - before) * width + min(tail, width) - min(head, width)
        lo = hi
        q += 1
    return count


def examples():
    hold = 7 * 10**9
    # The first match in a five-notice cycle ends one fast hold in.
    edge = 2351 * (10 * hold) + hold
    plans = [
        (0, 7, 14, 5, 0, 0),
        (1, 14, 7, 5, -1, 0),
        (43, 7, 14, 1, -5, 23),
        (69, 7, 14, 5, 0, 0),
        (70, 7, 14, 5, 0, 0),
        (71, 7, 14, 5, 0, 0),
        (1999, 14, 7, 11, 35, -18),
        (edge - 1, hold, 2 * hold, 5, 0, 0),
        (edge, hold, 2 * hold, 5, 0, 0),
        (edge + 1, hold, 2 * hold, 5, 0, 0),
        (80123 * hold + 377, hold, 2 * hold, 7, -3 * hold + 1, 19),
        (99007 * hold - 853, 2 * hold, hold, 11, 5 * hold, -2 * hold + 31),
        (10**15 - 8191, hold, 2 * hold, 3, 1_073_741_827, -27_113),
        (10**15, 2 * hold, hold, 13, 10**15, -10**15),
    ]
    return [(*plan, _matches(*plan)) for plan in plans]

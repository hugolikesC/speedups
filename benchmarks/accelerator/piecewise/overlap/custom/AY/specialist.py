"""Bus receipts for generated schedules with 8 to 200000 departures."""

from math import isqrt


def solve(n, expr):
    # The event [a, c] and sale [b, d] have integer endpoints a < b < c < d.
    _, riders, cents = expr
    _, _, _, s, t, busy, usual = riders
    _, _, _, u, v, promo, fare = cents
    event_span = isqrt(s * s + 4 * t)  # c - a
    sale_span = isqrt(u * u - 4 * v)   # d - b

    # s = a + c and u = -b - d, so the numerator is 2(c - b).
    overlap = (s + u + event_span + sale_span) // 2 + 1
    extra = busy - usual
    tickets = n * usual + (event_span + 1) * extra
    discounted = (sale_span + 1) * usual + overlap * extra
    return tickets * fare - discounted * (fare - promo)

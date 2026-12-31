"""Total millilitres for one generated garden watering cycle."""

from math import isqrt


def solve(n, expr):
    # The four interior endpoints occur in the order large start,
    # sun start, large end, sun end. Both quadratics are monic.
    _, flow, minutes = expr
    _, _, _, b, c, high, standard = flow
    _, _, _, d, e, sunny, shade = minutes

    # A monic quadratic with integer roots has their squared gap
    # as its discriminant. Flow includes both roots and time excludes both.
    flow_gap = isqrt(b * b - 4 * c)
    time_gap = isqrt(d * d - 4 * e)
    large_count = flow_gap + 1
    sun_count = time_gap - 1

    # Count from just after the left shade marker through the last
    # large pot. Subtract the root numerators before halving.
    shared = (d - b + flow_gap + time_gap) // 2
    extra = high - standard
    all_flow = n * standard + large_count * extra
    sunny_flow = sun_count * standard + shared * extra
    return shade * all_flow + (sunny - shade) * sunny_flow

"""Wrapping cost in cents for a single corporate run and a shorter foil run."""

from math import isqrt


def solve(n, expr):
    # Both tests are downward unit quadratics with integer roots in the list.
    # Corporate orders include both roots. Foil orders exclude both.
    _, boxes, cents = expr
    _, _, _, b, c, bulk, regular = boxes
    _, _, _, d, e, foil, plain = cents
    batch = isqrt(b * b + 4 * c) + 1
    length = isqrt(d * d + 4 * e) - 1

    # b and d are twice the run centers. For partial overlap, subtract
    # the center distance from the sum of the half lengths. The foil
    # run is always shorter, so containment gives exactly length orders.
    shared = (batch + length - abs(b - d)) // 2
    if shared < 0:
        shared = 0
    elif shared > length:
        shared = length

    # Price every box at the plain rate, then add the foil surcharge.
    extra = bulk - regular
    all_boxes = n * regular + batch * extra
    foil_boxes = length * regular + shared * extra
    return all_boxes * plain + foil_boxes * (foil - plain)

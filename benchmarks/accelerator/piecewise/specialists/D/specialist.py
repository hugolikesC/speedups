"""Sum a generated label shipment invoice with two integer square roots at most."""

from math import isqrt


def solve(n, expr):
    if not n:
        return 0
    _, charge, fee = expr
    _, (_, start, _), price = charge
    _, _, _, _, first_offset, upper, regular = price
    fee_count = -fee[4]
    total = min(n, fee_count) * fee[5] if fee_count > 0 else 0

    # The first k shipments contain k*(k+span)/2 cartons.
    span = 2 * start - 1
    volume = n * (n + span) // 2
    first = start - first_offset // 2
    if volume < first:
        return total + regular * volume

    _, _, _, _, second_offset, bulk, reduced = upper
    # At equality the entire shipment already earns the lower price.
    square = span * span
    k = (isqrt(square + 8 * (first - 1)) - span) // 2
    total += (regular - reduced) * (k * (k + span) // 2)

    second = start - second_offset // 2
    if volume < second:
        return total + reduced * volume

    k = (isqrt(square + 8 * (second - 1)) - span) // 2
    total += (reduced - bulk) * (k * (k + span) // 2)
    return total + bulk * volume

"""Price the generated tile row from its three circular cross sections."""

from math import isqrt


def solve(n, expr):
    if not n:
        return 0
    _, colour, finish = expr
    inside, background = colour[5], colour[6]
    fill, rim = inside[5], inside[6]

    # Both base circles have the same integer centre. The outer circle
    # always intersects this row, and its full diameter fits in the mural.
    centre = -colour[3] // 2
    square = centre * centre
    outer = 2 * isqrt(square - colour[4]) + 1
    total = n * background + outer * (rim - background)

    # Both boundaries belong to the rim. Move the strict test inward by
    # one squared unit before taking the integer square root.
    core = square - inside[4] - 1
    if core >= 0:
        total += (2 * isqrt(core) + 1) * (fill - rim)

    # Foil is a surcharge even where the two designs overlap.
    spot = -finish[3] // 2
    foil = spot * spot - finish[4]
    if foil >= 0:
        total += (2 * isqrt(foil) + 1) * finish[5]
    return total

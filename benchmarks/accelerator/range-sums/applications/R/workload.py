"""Protective foam for a stepped wall of painted theatre panels."""

from random import Random


def generate(seed, n):
    """Return loop bounds and sheet area in square centimetres."""
    draw = Random(seed).randint
    width = draw(45, 75)
    height = draw(24, 44)
    wider = draw(2, 5)
    taller = draw(1, 4)
    margin = draw(1, 3)
    bay = ("var", 0)
    tier = ("var", 1)
    sheet_width = ("+", ("+", width, ("*", wider, bay)), 2 * margin)
    sheet_height = ("+", ("+", height, ("*", taller, tier)), 2 * margin)
    bounds = ((n,), (1, 1))
    expr = ("*", 2, ("*", sheet_width, sheet_height))
    return bounds, expr


def direct(bounds, expr):
    """Visit each panel and add both protective faces."""
    (bays,), (first_count, extra) = bounds
    _, faces, (_, width, height) = expr
    _, (_, first_width, (_, wider, _)), horizontal = width
    _, (_, first_height, (_, taller, _)), vertical = height
    first_width += horizontal
    first_height += vertical

    total = 0
    for bay in range(bays):
        width_for_faces = faces * (first_width + wider * bay)
        for tier in range(first_count + extra * bay):
            total += width_for_faces * (first_height + taller * tier)
    return total

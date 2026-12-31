"""Quote one horizontal row of a tiled illustration in cents."""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    row = n * rng.randint(0, 27) // 100
    background = rng.randint(3, 6)
    fill = rng.randint(9, 15)
    rim = rng.randint(17, 24)
    foil = rng.randint(4, 8)

    # The row coordinate is measured from the centre of the medallion.
    centre = 44 * n // 100
    radius = 32 * n // 100
    core = 20 * n // 100
    offset = centre * centre + row * row
    inside = ("if", "<", 1, -2 * centre, offset - core * core, fill, rim)
    colour = ("if", "<=", 1, -2 * centre, offset - radius * radius,
              inside, background)

    # A smaller foil disc is applied independently over the base artwork.
    spot = 68 * n // 100
    gap = row - 12 * n // 100
    size = 10 * n // 100
    finish = ("if", "<=", 1, -2 * spot, spot * spot + gap * gap - size * size,
              foil, 0)
    return n, ("+", colour, finish)


def direct(n, expr):
    _, colour, finish = expr
    inside, background = colour[5], colour[6]
    fill, rim = inside[5], inside[6]
    foil = finish[5]

    # Move the fixed vertical distance to the right of each comparison.
    centre = -colour[3] // 2
    outer_limit = centre * centre - colour[4]
    core_limit = centre * centre - inside[4]
    spot = -finish[3] // 2
    foil_limit = spot * spot - finish[4]

    total = 0
    for x in range(n):
        dx = x - centre
        distance = dx * dx
        if distance > outer_limit:
            total += background
        elif distance < core_limit:
            total += fill
        else:
            total += rim
        fx = x - spot
        if fx * fx <= foil_limit:
            total += foil
    return total

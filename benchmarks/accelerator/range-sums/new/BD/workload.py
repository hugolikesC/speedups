"""Total length of seat supports for a scale model of an amphitheatre."""


def generate(seed, n):
    """Choose the starting height and three rises in whole millimetres."""
    size = abs(seed)
    base = 20 + size % 6
    sector_rise = 3 + (size // 6) % 5
    row_rise = 10 + (size // 30) % 7
    seat_rise = 1 + (size // 210) % 3

    sector = ("+", base, ("*", sector_rise, ("var", 0)))
    row = ("+", sector, ("*", row_rise, ("var", 1)))
    height = ("+", row, ("*", seat_rise, ("var", 2)))
    return ((n,), (1, 1), (2, 0, 1)), height


def direct(bounds, expr):
    """Add one cut length per seat, measuring from the common model base."""
    (sectors,), (front_rows, extra_rows), (front_seats, _, extra_seats) = bounds
    _, row, (_, seat_rise, _) = expr
    _, sector, (_, row_rise, _) = row
    _, base, (_, sector_rise, _) = sector
    total = 0
    for section in range(sectors):
        floor = base + sector_rise * section
        for level in range(front_rows + extra_rows * section):
            first = floor + row_rise * level
            for place in range(front_seats + extra_seats * level):
                total += first + seat_rise * place
    return total

"""Sum spectator walking distances to widening seating blocks."""


def generate(seed, n):
    """Choose a layout in centimetres and scale the section and row counts."""
    # Space nearby seeds across the catalogue of four independent dimensions.
    layout = seed * 16381
    layout, width = divmod(layout, 9)
    layout, pitch = divmod(layout, 29)
    layout, gap = divmod(layout, 25)
    _, walk = divmod(layout, 41)
    seat_cm = 50 + width
    row_cm = 80 + pitch
    section_cm = 1800 + 50 * gap
    entrance_cm = 300 + 25 * walk

    bounds = ((n,), (n, 0), (2, 0, 1))
    section = ("+", entrance_cm, ("*", section_cm, ("var", 0)))
    row = ("+", section, ("*", row_cm, ("var", 1)))
    seat = ("+", row, ("*", seat_cm, ("var", 2)))
    return bounds, seat


def direct(bounds, expr):
    """Visit each assigned seat, reusing the common walk to its row."""
    _, row_walk, seat_leg = expr
    _, section_walk, row_leg = row_walk
    _, entrance_cm, section_leg = section_walk
    section_cm, row_cm, seat_cm = section_leg[1], row_leg[1], seat_leg[1]
    sections = bounds[0][0]
    rows = bounds[1][0]
    front_width = bounds[2][0]
    total = 0
    for section in range(sections):
        entrance_walk = entrance_cm + section * section_cm
        for row in range(rows):
            aisle_walk = entrance_walk + row * row_cm
            for seat in range(front_width + row):
                total += aisle_walk + seat * seat_cm
    return total

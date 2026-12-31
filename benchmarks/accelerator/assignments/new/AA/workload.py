"""Model a three-axis positioning stage visiting marks on a tilted plate."""

NAMES = ("x_mm", "y_mm", "z_um", "dx_mm", "dy_mm")
SOURCE = (
    "x_mm, y_mm = x_mm + dx_mm, y_mm + dy_mm\n"
    "z_um += 2 * dx_mm - dy_mm\n"
    "dx_mm, dy_mm = -1 * dy_mm, dx_mm"
)


def generate(seed):
    """Select a fixture offset, first mark and nonzero square edge."""
    x_mm = (17 * seed + 13) % 61 - 30
    y_mm = (11 * seed + 5) % 59 - 29
    datum_um = 2400 + (29 * seed + 71) % 401
    z_um = datum_um + 2 * x_mm - y_mm
    dx_mm = 4 + (7 * seed + 2) % 17
    dy_mm = (5 * seed + 3) % 19 - 9
    return x_mm, y_mm, z_um, dx_mm, dy_mm


def direct(state, ticks):
    x_mm, y_mm, z_um, dx_mm, dy_mm = state
    for _ in range(ticks):
        x_mm, y_mm = x_mm + dx_mm, y_mm + dy_mm
        z_um += 2 * dx_mm - dy_mm
        dx_mm, dy_mm = -1 * dy_mm, dx_mm
    return x_mm, y_mm, z_um, dx_mm, dy_mm

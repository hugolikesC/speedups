"""Sum squared radii by telescoping along the two axes.

For pitch p, set F(t) = t (t - p) (2t - p). Expanding gives
F(t + p) - F(t) = 6 p t**2, also for negative offsets. Thus the sum
of squares from a up to but excluding b is (F(b) - F(a)) / (6 p)
when b - a is a whole number of steps, as on these survey grids.
The number of integer operations is independent of the grid size.
Python integers retain the full product until the final exact division.
"""


def _factor(a, b, pitch):
    # Factor out b - a from F(b) - F(a) before evaluating the difference.
    s = a + b
    return (s - pitch) * (2 * s - pitch) - 2 * a * b


def total(west, east, south, north, pitch, centre_x, centre_y):
    x = _factor(west - centre_x, east - centre_x, pitch)
    y = _factor(south - centre_y, north - centre_y, pitch)
    # Each x occurs (north - south) / pitch times, and similarly for y.
    # Both terms share the product of spans. It vanishes for empty grids.
    area = (east - west) * (north - south)
    return area * (x + y) // (6 * pitch * pitch)

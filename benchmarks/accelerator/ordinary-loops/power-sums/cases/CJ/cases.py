"""Polynomial charges on strips only one, two or three positions wide.

The narrow axis can have fewer positions than the degree of its polynomial.
These probes put it in both loop orders, move it far from zero and check
the effect of including just one more row near the 384-cell boundary.
"""


def signed_moment(left, right, height):
    # A symmetric three-column strip cancels exactly in this odd moment.
    return sum(
        (x**3)**3 * x**2 * (2 * y + 1)
        for x in range(left, right)
        for y in range(height)
    )


def separation(x0, x1, y0, y1):
    # A common translation leaves the twelfth power of the gap unchanged.
    return sum(
        ((x - y)**3)**2 * ((x - y)**3)**2
        for x in range(x0, x1)
        for y in range(y0, y1)
    )


def edge_adjustment(rows, first, stop, centre):
    # The three consecutive roots can cover the entire inner range.
    charge = 0
    for row in range(rows):
        for col in range(first, stop):
            d = col - centre
            residual = d * (d - 1) * (d + 1)
            charge -= residual**3 * (row + 1)**3
    return charge


def weighted_power(left, right, height):
    # Degree twelve in x alone, but thirteen once the row weight is included.
    return sum(
        ((x**2)**2)**3 * (y + 1)
        for x in range(left, right)
        for y in range(height)
    )


def cases():
    h = 10**15
    return [
        (signed_moment, (h - 1, h, 383), {}),
        (signed_moment, (h - 1, h, 384), {}),
        (signed_moment, (h - 1, h), {"height": 385}),
        (signed_moment, (-h, -h + 2, 192), {}),
        (signed_moment, (-h, -h + 2, 193), {}),
        (signed_moment, (-1, 2, 129), {}),
        (signed_moment, (0, 3, 129), {}),
        (separation, (h - 385, h, h - 1, h), {}),
        (separation, (-h, -h + 193, -h, -h + 2), {}),
        (separation, (h - 129, h, h - 3, h), {}),
        (separation, (h - 3, h), {"y0": h - 129, "y1": h}),
        (separation, (-h, -h + 1, h - 411, h), {}),
        (edge_adjustment, (128, -1, 2, 0), {}),
        (edge_adjustment, (129, h - 3, h, h - 2), {}),
        (edge_adjustment, (129, h - 3, h), {"centre": h - 3}),
        (edge_adjustment, (129, h - 3, h), {"centre": h - 1}),
        (weighted_power, (0, 1, 385), {}),
        (weighted_power, (h - 1, h, 385), {}),
        (weighted_power, (-1, 1, 193), {}),
        (weighted_power, (-h, -h + 3), {"height": 129}),
    ]

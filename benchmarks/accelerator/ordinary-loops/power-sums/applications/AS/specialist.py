"""Sum fourth powers by telescoping over the edges of a calibration sweep.

For spacing h, consecutive deviations differ by 2h. Expanding the
polynomial F(z) = z (z² - h²) (3z² - 7h²) gives
F(d + h) - F(d - h) = 30h d⁴.
Each upper edge is the next lower edge, so only the endpoints survive.
"""


def _edge(z, h2):
    square = z * z
    return z * (square - h2) * (3 * square - 7 * h2)


def total(first, stop, spacing, twice_mean, handling):
    if first >= stop:
        return 0
    n = (stop - first + spacing - 1) // spacing
    left = 2 * first - twice_mean - spacing
    right = left + 2 * spacing * n

    # At the sweep mean the edges are opposite and F is odd. Their
    # magnitudes are n*spacing <= 12*10**13. All products use exact ints.
    h2 = spacing * spacing
    upper = _edge(right, h2)
    difference = 2 * upper if left == -right else upper - _edge(left, h2)
    return n * handling + difference // (30 * spacing)

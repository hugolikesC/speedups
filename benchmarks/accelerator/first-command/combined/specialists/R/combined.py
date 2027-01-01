"""Exact sign and seating costs for the festival layout."""

from math import isqrt


def solve_curve(data):
    n, expression = data
    _, _, a, b, c, weighted, stake = expression[1]
    travel = expression[2][1]
    # The plaza center is a whole number of stops along the path.
    # The inclusive rim allows a*(x-center)**2 <= a*center**2 - c.
    center = -b // (2 * a)
    reach = isqrt((a * center * center - c) // a)
    left = max(0, center - reach)
    right = min(n, center + reach + 1)
    paved = max(0, right - left)
    return n * stake + paved * (weighted - stake) + travel * n * (n - 1) // 2


def _rows(n, a, b, d):
    """Return sums of y, x*y and y*y for positive n and y = (a*x+b)//d."""
    slope, a = divmod(a, d)
    base, b = divmod(b, d)
    sx = n * (n - 1) // 2
    height = (a * (n - 1) + b) // d
    if height:
        # The residual count z exceeds t starting at row
        # ceil((d*(t+1)-b)/a). Sum the excluded prefixes by swapping axes.
        # Positive height guarantees a nonzero, strictly smaller divisor.
        starts, weighted, squares = _rows(height, d, d - b + a - 1, a)
        z = n * height - starts
        xz = sx * height - (squares - starts) // 2
        zz = n * height * height - 2 * weighted - starts
    else:
        z = xz = zz = 0
    # Restore y = z + slope*x + base using y*y - z*z = (y-z)*(y+z).
    y = z + slope * sx + base * n
    xy = xz + slope * (sx * (2 * n - 1) // 3) + base * sx
    return y, xy, zz + slope * (xy + xz) + base * (y + z)


def solve_rounded(data):
    n, widening, front, pitch, costs = data
    if not n:
        return 0
    # One fewer clip than seats per row. Carrying starts one row away.
    seats, depth, _ = _rows(n, widening, front, pitch)
    return costs[0] * n + costs[2] * seats + costs[4] * depth

"""Total test liquid for a line of tapered square paper cups.

The prototypes interpolate between two sizes. Each receives one dispenser
dose or its brim capacity, whichever is smaller. Dimensions use n-1 grid
steps per millimetre, so one millilitre equals 1000*(n-1)**3 cubic steps.
"""

from random import Random


def _scale(q):
    # At most three base-million digits for the grid denominator.
    if q <= 1000000:
        return q
    high, low = divmod(q, 1000000)
    return ("+", ("*", _scale(high), 1000000), low)


def generate(seed, n):
    rng = Random(seed)
    w, rise = rng.randint(13, 15), rng.randint(6, 9)
    h, gain = rng.randint(18, 21), rng.randint(10, 14)
    dose = 1000 * rng.randrange(200, 331, 10)
    q = n - 1
    grid = _scale(q)
    # Square frustum with base side 3u, rim side 4u and height 3v.
    # Its volume is v times the sum of 9, 12 and 16 copies of u squared.
    u = ("+", ("*", w, grid), ("*", rise, "x"))
    v = ("+", ("*", h, grid), ("*", gain, "x"))
    capacity = ("*", 37, ("*", ("*", u, u), v))
    cap = ("*", dose, ("*", grid, ("*", grid, grid)))

    # Both dimensions increase. The first cup holds less than 200 ml
    # and the last more than 330 ml. Find the last cup filled to the brim.
    low, high = 0, q
    limit = dose * q**3
    while high - low > 1:
        mid = (high + low) // 2
        if 37 * (w*q + rise*mid)**2 * (h*q + gain*mid) <= limit:
            low = mid
        else:
            high = mid
    return n, ("if", "<=", 0, 1, -low, capacity, cap)


def direct(n, expr):
    # Read the design dimensions and dose independently of the cutoff.
    _, square, height = expr[5][2]
    width = square[1]
    q = n - 1
    u0, du = width[1][1] * q, width[2][1]
    v0, dv = height[1][1] * q, height[2][1]
    dose = expr[6][1] * q**3
    total = 0
    for x in range(n):
        u = u0 + du*x
        base, rim = 3*u, 4*u
        tall = 3 * (v0 + dv*x)
        volume = tall * (base*base + base*rim + rim*rim) // 3
        total += min(dose, volume)
    return total

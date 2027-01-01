"""Quote a sample set of square roof tiles in millionths of a euro.

Each successive tile adds one millimetre to the side length. The shop
uses the cheapest material available at that face area. One stock square
needs no cutting. Very long runs exercise arithmetic beyond practical sizes.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    first = rng.randint(180, 265)
    clay_limit = (first + rng.randint(n // 5, n // 3)) ** 2
    cement_limit = (first + rng.randint(n // 2, 3 * n // 4)) ** 2
    stock = rng.randrange(n)
    clay = rng.randint(24, 39)
    cement = clay + rng.randint(5, 15)
    slate = cement + rng.randint(15, 35)
    cut = rng.randint(20, 90) * 10000

    # Square millimetres times euros per square metre give microeuros.
    side = ("+", "x", first)
    area = ("*", side, side)
    larger = ("if", "<=", 1, 2 * first, first**2 - cement_limit, cement, slate)
    price = ("if", "<=", 1, 2 * first, first**2 - clay_limit, clay, larger)
    # Squared side mismatch vanishes exactly at the stock size.
    trimming = ("if", "==", 1, -2 * stock, stock**2, 0, cut)
    return n, ("+", ("*", area, price), trimming)


def direct(n, expr):
    """Price each tile from its actual area and the shop's size limits."""
    _, (_, area, price), trimming = expr
    first = area[1][2]
    clay_limit = first**2 - price[4]
    larger = price[6]
    cement_limit = first**2 - larger[4]
    clay, cement, slate = price[5], larger[5], larger[6]
    stock_area = (first - trimming[3] // 2) ** 2
    cut = trimming[6]
    total = 0
    for x in range(n):
        face = (first + x) ** 2
        if face <= clay_limit:
            rate = clay
        elif face <= cement_limit:
            rate = cement
        else:
            rate = slate
        total += face * rate
        if face != stock_area:
            total += cut
    return total

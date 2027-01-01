"""Paper for a set of poster proofs with different border widths.

Print one proof for each accepted layout. A poster gains x millimetres on
each side and y at both the top and bottom. Its perimeter grows by 4*(x+y)
millimetres, so the trim limits are measured in quarters of that increase.
For visual balance each side margin may exceed 3/2 of a top margin by at
most 'side' mm. The top margin may exceed 4/3 of a side by at most 'ends'
mm. Sum the entire sheet area in square millimetres, before any offcuts.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    wide = rng.randint(210, 600)
    tall = wide * rng.randint(115, 150) // 100
    # Scale the permitted extra perimeter to the available margin choices.
    # Keeping the upper fraction below one half bounds it even on a square
    # grid with 10**15 choices along each axis.
    horizontal = max(0, n - 1)
    vertical = max(0, h - 1)
    span = horizontal + vertical
    params = {
        "n": n, "h": h, "wide": wide, "tall": tall,
        "mintrim": span * rng.randint(3, 6) // 100,
        "maxtrim": span * rng.randint(40, 48) // 100,
        "side": horizontal * rng.randint(14, 22) // 100,
        "ends": vertical * rng.randint(15, 24) // 100,
    }
    source = (
        "sum((wide + 2*x)*(tall + 2*y) for x in range(n) for y in range(h) "
        "if x + y >= mintrim and x + y <= maxtrim "
        "and 2*x <= 3*y + 2*side and 3*y <= 4*x + 3*ends)"
    )
    return source, params


def direct(params):
    n, h = params["n"], params["h"]
    if not n or not h:
        return 0
    wide, tall = params["wide"], params["tall"]
    low, high = params["mintrim"], params["maxtrim"]
    extra, allowance = 2 * params["side"], 3 * params["ends"]
    rows = range(h)
    total = 0
    for x in range(n):
        twice = 2 * x
        sheet = wide + twice
        limit = 4 * x + allowance
        for y in rows:
            trim = x + y
            if low <= trim <= high:
                triple = 3 * y
                if twice <= triple + extra and triple <= limit:
                    total += sheet * (tall + 2 * y)
    return total

"""Estimate the finish needed for a sample range of timber display stands.

Each board gets one cut, losing the width of the saw blade. The stock length
is indexed by x and the base length by y. The remaining upright must be at
least as long as the base and at most twice as long. Count one finished face
of the upright per feasible design, in square millimetres.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    stock = 10 * rng.randint(40, 90)
    kerf = rng.randint(2, 4)
    # Start the base options at the nearest equal split of the shortest board.
    params = {
        "n": n,
        "h": h,
        "stock": stock,
        "kerf": kerf,
        "cut": (stock - kerf) // 2,
        "width": rng.choice((65, 90, 115, 140)),
        "pitch": rng.randint(4, 6),
        "step": rng.randint(2, 4),
    }
    source = (
        "sum(width * (stock + pitch * x - kerf - cut - step * y) "
        "for x in range(n) for y in range(h) "
        "if 2 * (cut + step * y) <= stock + pitch * x - kerf "
        "and stock + pitch * x - kerf <= 3 * (cut + step * y))"
    )
    return source, params


def direct(params):
    area = 0
    for x in range(params["n"]):
        board = params["stock"] + x * params["pitch"]
        for y in range(params["h"]):
            base = params["cut"] + y * params["step"]
            upright = board - base - params["kerf"]
            if upright < base or upright > 2 * base:
                continue
            area += upright * params["width"]
    return area

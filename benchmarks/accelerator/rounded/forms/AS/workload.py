"""Price a series of growing orders for square mosaic panels, in cents.

Each order calls for more panels and has a wider opening in millimetres.
The shop fits the largest square of whole tiles inside each opening.
Each panel needs one mounting kit and trim along all four sides.
"""

import random as _random


SOURCE = (
    "sum((first + extra*x) * (kit + tile*((rise*x + width)//pitch)**2 "
    "+ 4*trim*((rise*x + width)//pitch)) for x in range(n))"
)


def generate(seed, n):
    rng = _random.Random(seed)
    return {
        "n": n,
        "first": rng.randint(2, 24),
        "extra": rng.randint(1, 4),
        "width": rng.randint(350, 900),
        "rise": rng.randint(2, 23),
        "pitch": rng.choice((50, 75, 100, 150)),
        "kit": rng.randint(120, 350),
        "tile": rng.randint(35, 98),
        "trim": rng.randint(8, 25),  # cents per tile length
    }


def typed(params):
    first, extra = params["first"], params["extra"]
    kit, tile, border = params["kit"], params["tile"], 4 * params["trim"]
    # Multiply the panel count by kit + border*y + tile*y*y.
    c = (first * kit, extra * kit, first * border, 0, extra * border,
         first * tile, 0, 0, extra * tile, 0)
    return params["n"], params["rise"], params["width"], params["pitch"], c


def direct(params):
    count, extra = params["first"], params["extra"]
    opening, rise, pitch = params["width"], params["rise"], params["pitch"]
    kit, tile, trim = params["kit"], params["tile"], params["trim"]
    invoice = 0
    for _ in range(params["n"]):
        side = opening // pitch
        invoice += count * (kit + tile * side * side + trim * 4 * side)
        opening += rise
        count += extra
    return invoice

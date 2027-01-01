"""Total quotes in cents for a series of square mosaic signs.

The side length of the opening grows by a fixed number of millimetres.
Only whole tiles fit. The unused margin stays blank. Each exposed tile
edge receives trim, including two edges on a corner tile.
"""

import random as _random


SOURCE = "sum(setup + ((a*x + b)//d) * (tile*((b + x*a)//d) + 4*edge) for x in range(n))"


def generate(seed, n):
    rng = _random.Random(seed)
    return dict(n=n, a=rng.randint(2, 11), b=rng.randint(220, 910),
                d=rng.choice((15, 20, 25, 30, 40)),  # Tile pitch in millimetres
                setup=100 * rng.randint(7, 24), tile=rng.randint(6, 24),
                edge=rng.randint(2, 9))


def typed(params):
    # A side of y tiles needs y squared tiles and 4y lengths of trim.
    c = (params["setup"], 0, 4 * params["edge"], 0, 0,
         params["tile"], 0, 0, 0, 0)
    return params["n"], params["a"], params["b"], params["d"], c


def direct(params):
    opening = params["b"]
    total = 0
    for _ in range(params["n"]):
        side = opening // params["d"]
        tiles = side * side
        trim = 4 * side
        total += params["setup"] + tiles * params["tile"] + trim * params["edge"]
        opening += params["a"]
    return total

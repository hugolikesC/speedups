"""Total packed volume of a series of cube models, in cubic millimetres.

The target edge grows by a fixed step at each scale. A model uses only
whole cubic blocks along each axis. Its fitted display case adds a wall
at both ends of each edge. All linear dimensions are in millimetres.
"""

import random as _random


SOURCE = "sum((block*((step*x + start)//block) + 2*wall)**3 for x in range(n))"


def generate(seed, n):
    rng = _random.Random(seed)
    return {
        "n": n,
        "step": rng.randint(1, 7),
        "start": rng.randint(90, 500),
        "block": rng.choice((8, 10, 12, 16, 20, 24)),
        "wall": rng.randint(2, 5),
    }


def typed(params):
    block = params["block"]
    pad = 2 * params["wall"]
    # Expand (block*y + pad) cubed, where y counts blocks per edge.
    c = (pad**3, 0, 3*block*pad**2, 0, 0, 3*block**2*pad, 0, 0, 0, block**3)
    return params["n"], params["step"], params["start"], block, c


def direct(params):
    target = params["start"]
    step = params["step"]
    block = params["block"]
    wall = params["wall"]
    total = 0
    for _ in range(params["n"]):
        units = target // block
        side = units * block + 2 * wall
        total += side * side * side
        target += step
    return total

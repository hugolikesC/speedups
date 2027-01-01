"""Total the lift distance for cartons on a stepped shop display.

Each shelf is trimmed one centimetre shorter and one centimetre
shallower than the shelf below. The parameters across and deep give
the number of columns and rows that fit exactly on the top shelf.
Each carton has a square footprint of side length pitch in centimetres.
The bottom shelf is base centimetres above the supply cart and each
successive shelf is rise centimetres higher.

Counting up from shelf zero, shelf x has n-1-x centimetres of extra
space along each axis. Only whole rows and columns fit. Multiply the
two remaining carton counts by the shelf height above the supply cart
to get the total centimetres of vertical travel for individual cartons.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    params = dict(n=n, across=rng.randint(6, 12), deep=rng.randint(2, 5),
                  pitch=rng.randint(4, 12), base=rng.randint(10, 35),
                  rise=rng.randint(5, 10))
    source = ("sum(((base + (rise * x)) * "
              "((across + (((n - 1) - x) // pitch)) * "
              "(deep + (((n - 1) - x) // pitch)))) for x in range(n))")
    return source, params


def direct(params):
    n = params["n"]
    across = params["across"]
    deep = params["deep"]
    pitch = params["pitch"]
    base = params["base"]
    rise = params["rise"]
    last = n - 1
    total = 0
    for x in range(n):
        extra = (last - x) // pitch
        boxes = (across + extra) * (deep + extra)
        total += (base + rise * x) * boxes
    return total

"""Score a runner and a ghost moving along parallel lanes of square tiles.

Tick x earns x + 1 survival points. When both objects occupy the same
column, the game multiplies those points by a bonus that increases by one
per column the runner has passed. Tile numbers start at zero and a point
exactly on a boundary belongs to the next tile.

Each object moves at a steady rate. Its cycle budget allows five ticks
per pair of tiles and two for a final odd tile. The ghost travels one
more pair per cycle and begins about half a tile ahead. Positions are
measured in fractions of a tile with the object's cycle length in ticks
as denominator. Integer division gives the occupied column.
"""

import math
from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    pairs = 2 * math.isqrt(n) + rng.randint(12, 36)
    run = 2 * pairs + 1
    ticks = 5 * pairs + 2
    period = ticks + 5
    # The runner gains 1/(ticks * period) tiles per tick. Both
    # denominators exceed 10*sqrt(n), so drift stays below 1/100 tile.
    start = rng.randint(ticks // 8, ticks // 3)
    # Convert the runner's starting fraction to ghost units before adding
    # half a tile. Near 2/5 tile per tick this keeps matches interleaved
    # with misses even in short parts of a very long run.
    offset = (start * period + ticks // 2) // ticks + period // 2
    params = dict(n=n, run=run, ticks=ticks, start=start,
                  ghost=run + 2, period=period, offset=offset,
                  bonus=rng.randint(2, 6))
    source = (
        "sum((x + 1) * (bonus + ((run*x + start)//ticks)) "
        "if (run*x + start)//ticks == (ghost*x + offset)//period "
        "else x + 1 for x in range(n))"
    )
    return source, params


def direct(params):
    n, bonus = params["n"], params["bonus"]
    run, start, ticks = params["run"], params["start"], params["ticks"]
    ghost, offset, period = params["ghost"], params["offset"], params["period"]
    score = 0
    for x in range(n):
        column = (run*x + start) // ticks
        if column == (ghost*x + offset) // period:
            score += (x + 1) * (bonus + column)
        else:
            score += x + 1
    return score

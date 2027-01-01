"""Count leftover cross spacers in separately packed tile panel kits.

Each successive panel has one more row of tiles and the same width.
One spacer goes at each interior four-tile junction. Each kit ships
with whole packets, so a partial packet cannot supply the next kit.
"""

import random as _random


SOURCE = (
    "sum(pack * (((columns - 1) * (rows + x - 1) + pack - 1) // pack)"
    " - (columns - 1) * (rows + x - 1) for x in range(n))"
)


def generate(seed, n):
    rng = _random.Random(seed)
    return {
        "n": n,
        "columns": rng.randint(4, 36),
        "rows": rng.randint(3, 20),
        "pack": rng.choice((50, 100, 150, 200, 250)),
    }


def typed(params):
    # Each new row adds a junction at every gap between columns.
    a = params["columns"] - 1
    first = a * (params["rows"] - 1)
    d = params["pack"]
    # Adding d - 1 rounds demand up to y packets. Surplus is d*y - first - a*x.
    c = (-first, -a, d, 0, 0, 0, 0, 0, 0, 0)
    return params["n"], a, first + d - 1, d, c


def direct(params):
    columns = params["columns"]
    rows = params["rows"]
    pack = params["pack"]
    total = 0
    for x in range(params["n"]):
        needed = (columns - 1) * (rows + x - 1)
        packets = (needed + pack - 1) // pack
        total += packets * pack - needed
    return total

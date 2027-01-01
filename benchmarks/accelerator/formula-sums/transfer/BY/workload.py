"""Score a digital tile board series with an on-time bonus.

Round x has x+1 rows of x+1 tiles. Lighting each tile takes one tick
after a fixed setup delay. The timer allows the same number of ticks
per row. Every board is completed, including boards that miss the timer.

Each tile earns base points plus a rate times the side length. Finishing
by the deadline earns the higher rate. Sum points across all rounds.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # Choose the endpoints of the on-time band. For side s, the excess
    # time s² + setup - pace*s factors as (s-first)*(s-last). The two
    # boundary rounds meet the timer exactly. Reserve one unit for the
    # constant in (x+1)² when bounding the setup delay.
    last = max(1, min(n, 10**6)*rng.randint(60, 75)//100)
    first = rng.randint(1, min(8, max(1, last//4), 999_999//last))
    ordinary = rng.randint(1, 4)
    params = {
        "n": n,
        "setup": first*last,
        "pace": first+last,
        "base": rng.randint(2, 12),
        "ordinary": ordinary,
        "quick": ordinary*rng.randint(3, 5),
    }
    source = (
        "sum(((x + 1)**2 * (base + quick * (x + 1))) "
        "if ((x + 1)**2 + setup <= pace * (x + 1)) "
        "else ((x + 1)**2 * (base + ordinary * (x + 1))) "
        "for x in range(n))"
    )
    return source, params


def direct(params):
    n = params["n"]
    setup = params["setup"]
    pace = params["pace"]
    base = params["base"]
    ordinary = params["ordinary"]
    quick = params["quick"]
    total = 0
    for x in range(n):
        side = x + 1
        tiles = side * side
        rate = quick if tiles + setup <= pace * side else ordinary
        total += tiles * (base + rate*side)
    return total

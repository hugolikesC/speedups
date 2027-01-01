"""Count ticket allocations weighted by possible sponsor prize draws.

The two queues offer n and h possible fill counts starting at zero.
Serve each in order, so x and y specify the allocation. A first-queue
order takes two matinee tickets and one evening ticket. The second queue
reverses that mix. The venue limits seats at each show and requires a
minimum number of filled orders across the two queues.

Select one prize kit at one show. Each kit contains three distinct prizes
awarded to different numbered tickets at that show. With s tickets issued,
a kit contributes s*(s-1)*(s-2) outcomes. Add the two shows' contributions
because only one kit is awarded.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    orders = max(n - 1, 0) + max(h - 1, 0)
    # Reserve seats equal to 44 to 50 percent of the combined order
    # count at each show, rounded up with room for at least three.
    params = {
        "n": n,
        "h": h,
        "matinee": max(3, (orders * rng.randint(44, 50) + 99) // 100),
        "evening": max(3, (orders * rng.randint(44, 50) + 99) // 100),
        "minimum": max(1, (orders * rng.randint(9, 13) + 99) // 100),
        "daykits": rng.randint(2, 8),
        "nightkits": rng.randint(1, 6),
    }
    source = (
        "sum((daykits * (2*x + y) * (2*x + y - 1) * (2*x + y - 2))"
        " + (nightkits * (x + 2*y) * (x + 2*y - 1) * (x + 2*y - 2))"
        " for x in range(n) for y in range(h)"
        " if (2*x + y <= matinee) and (x + 2*y <= evening) and (x + y >= minimum))"
    )
    return source, params


def direct(params):
    n, h = params["n"], params["h"]
    matinee, evening = params["matinee"], params["evening"]
    minimum = params["minimum"]
    daykits, nightkits = params["daykits"], params["nightkits"]
    if not h:
        return 0
    total = 0
    for x in range(n):
        twice = 2 * x
        for y in range(h):
            day = twice + y
            night = x + 2 * y
            if day <= matinee and night <= evening and x + y >= minimum:
                total += (daykits * day * (day - 1) * (day - 2)
                          + nightkits * night * (night - 1) * (night - 2))
    return total

"""Compare grain pickup routes in hundredths of a cent.

Each extra farm adds a fixed distance in km and a lot of grain in kg.
The carrier prices the pooled load over the full quoted route. Only grain
in complete sacks earns the lower rate per kilogram per kilometre.
"""

import random as _random


SOURCE = (
    "sum(dispatch + (route + gap*x) * ((first + lot*x)*loose "
    "- (loose - packed)*sack*((lot*x + first)//sack)) for x in range(n))"
)


def generate(seed, n):
    rng = _random.Random(seed)
    packed = rng.randint(2, 5)
    return {
        "n": n,
        "dispatch": rng.randint(7, 18) * 10000,
        "route": rng.randint(3, 14),
        "gap": rng.randint(1, 4),
        "first": rng.randint(16, 50),
        "lot": rng.randint(3, 13),
        "sack": rng.choice((20, 25, 40, 50)),
        "packed": packed,
        "loose": packed + rng.randint(1, 3),
    }


def typed(params):
    a, b, d = params["lot"], params["first"], params["sack"]
    route, gap, loose = params["route"], params["gap"], params["loose"]
    # Each full sack saves this amount per km over the loose rate.
    saving = d * (loose - params["packed"])
    c = (params["dispatch"] + route * b * loose,
         (route * a + gap * b) * loose, -route * saving,
         gap * a * loose, -gap * saving, 0, 0, 0, 0, 0)
    return params["n"], a, b, d, c


def direct(params):
    route, gap = params["route"], params["gap"]
    first, lot, sack = params["first"], params["lot"], params["sack"]
    packed, loose, dispatch = params["packed"], params["loose"], params["dispatch"]
    total = 0
    for x in range(params["n"]):
        full, remainder = divmod(first + lot * x, sack)
        per_km = full * sack * packed + remainder * loose
        total += dispatch + (route + gap * x) * per_km
    return total

"""Sum cooling rack quotes for bakeries with zero through n-1 ovens.

Each bakery orders a fixed number of spares plus racks for every oven.
A full carton earns the bundled price. Each excess rack costs the usual
unit price plus a picking fee. All prices are in cents.
"""

import random as _random


SOURCE = (
    "sum(cartonprice * ((peroven*x + spares)//carton) + "
    "singleprice * (spares + x*peroven - carton*((spares + x*peroven)//carton)) "
    "for x in range(n))"
)


def generate(seed, n):
    rng = _random.Random(seed)
    carton = rng.choice((6, 8, 10, 12, 16))
    unit = rng.randint(780, 1390)
    return {
        "n": n,
        "peroven": rng.randint(2, 5),
        "spares": rng.randint(1, 7),
        "carton": carton,
        "cartonprice": carton * unit,
        "singleprice": unit + rng.randint(20, 49),
    }


def typed(params):
    a, b, d = params["peroven"], params["spares"], params["carton"]
    single = params["singleprice"]
    # Start with all singles. Each full carton replaces d single charges.
    change = params["cartonprice"] - d * single
    c = (b * single, a * single, change, 0, 0, 0, 0, 0, 0, 0)
    return params["n"], a, b, d, c


def direct(params):
    peroven, spares = params["peroven"], params["spares"]
    carton = params["carton"]
    bundle, single = params["cartonprice"], params["singleprice"]
    total = 0
    for x in range(params["n"]):
        full, excess = divmod(peroven * x + spares, carton)
        total += full * bundle + excess * single
    return total

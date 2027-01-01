"""Budget queue display tests across proposed service hall expansions.

Each plan retains fixed counters and adds whole bays in the growing area.
A bay includes an aisle allowance. Every counter has a display that must
show a test ticket for every counter, including itself. This costs one
test per ordered pair, charged in cents.
"""

import random as _random


SOURCE = "sum(cents * (fixed + (gain*x + area)//bay)**2 for x in range(n))"


def generate(seed, n):
    rng = _random.Random(seed)
    # Areas in square decimetres. Each plan adds the same floor area.
    return {
        "n": n,
        "fixed": rng.randint(1, 6),
        "gain": rng.randint(35, 160),
        "area": rng.randint(300, 2400),
        "bay": rng.randint(450, 800),
        "cents": rng.randint(2, 15),
    }


def typed(params):
    fixed = params["fixed"]
    cents = params["cents"]
    # For y additional bays, the test count is fixed^2 + 2*fixed*y + y^2.
    c = (cents * fixed**2, 0, 2 * cents * fixed, 0, 0, cents, 0, 0, 0, 0)
    return params["n"], params["gain"], params["area"], params["bay"], c


def direct(params):
    area = params["area"]
    gain = params["gain"]
    bay = params["bay"]
    fixed = params["fixed"]
    cents = params["cents"]
    total = 0
    for _ in range(params["n"]):
        counters = fixed + area // bay
        total += cents * counters * counters
        area += gain
    return total

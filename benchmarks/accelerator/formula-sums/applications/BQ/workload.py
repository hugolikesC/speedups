"""Loaded travel in centimetres for a series of pallet inventory checks.

A warehouse holds a growing lot of cartons until release. The first check
sees the opening stock. The same number of cartons arrive between checks.
Every full pallet gets the next bay along an aisle. An unfinished pallet
stays at receiving and does not take a bay.

At each check, staff move each full pallet to a fixed scale and return it
to its bay. For p full pallets the one-way distances form an arithmetic
progression from first to first + spacing*(p-1). Loaded round trips total
p*(2*first + spacing*(p-1)). Empty trips are outside the account.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    # Cartons per layer times layers per pallet. A delivery is always
    # smaller than a pallet and can complete one with cartons left over.
    capacity = rng.randint(6, 12) * rng.randint(5, 9)
    params = {
        "n": n,
        "capacity": capacity,
        "opening": rng.randrange(2*capacity),
        "inbound": rng.randint(capacity//4, capacity-1),
        "first": 25*rng.randint(12, 40),
        "spacing": 5*rng.randint(24, 38),
    }
    source = (
        "sum(((opening + inbound * x) // capacity) * "
        "(2 * first + spacing * (((opening + inbound * x) // capacity) - 1)) "
        "for x in range(n))"
    )
    return source, params


def direct(params):
    n = params["n"]
    opening = params["opening"]
    inbound = params["inbound"]
    capacity = params["capacity"]
    firsttrip = 2*params["first"]
    spacing = params["spacing"]
    total = 0
    for x in range(n):
        pallets = (opening + inbound*x)//capacity
        total += pallets*(firsttrip + spacing*(pallets-1))
    return total

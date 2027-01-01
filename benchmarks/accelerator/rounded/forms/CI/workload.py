"""Total warehouse quotes in cents for zero through n-1 extra pallets.

Each quote reserves whole shifts to handle a base shipment and its extras.
The shift price includes storage per extra pallet and rises for every
additional shift booked. An up-front rebate applies once to each quote.
"""

import random as _random


SOURCE = (
    "sum((rate + rent*x + uplift*(((minutes*x + setup + shift - 1)//shift) - 1))"
    " * ((minutes*x + setup + shift - 1)//shift) - rebate for x in range(n))"
)


def generate(seed, n):
    rng = _random.Random(seed)
    return {
        "n": n,
        "minutes": rng.randint(4, 38),
        "setup": rng.randint(60, 420),
        "shift": rng.choice((360, 420, 480, 540)),
        "rate": rng.randint(22000, 38000),
        "rent": rng.randint(10, 80),
        "uplift": rng.randint(15, 200),
        "rebate": rng.randint(1500, 7500),
    }


def typed(params):
    d = params["shift"]
    # Adding d-1 rounds minutes up without charging another exact shift.
    b = params["setup"] + d - 1
    # For y shifts the extra rate contributes uplift * (y*y - y).
    rise = params["uplift"]
    c = (-params["rebate"], 0, params["rate"] - rise, 0, params["rent"],
         rise, 0, 0, 0, 0)
    return params["n"], params["minutes"], b, d, c


def direct(params):
    setup, minutes, shift = params["setup"], params["minutes"], params["shift"]
    rate, rent, uplift = params["rate"], params["rent"], params["uplift"]
    rebate = params["rebate"]
    total = 0
    for pallets in range(params["n"]):
        work = setup + minutes * pallets
        shifts = -(-work // shift)
        price = rate + rent * pallets + uplift * (shifts - 1)
        total += shifts * price - rebate
    return total

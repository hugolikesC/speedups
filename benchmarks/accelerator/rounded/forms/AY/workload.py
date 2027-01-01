"""Fit whole light bars across a flared sign, starting at the left edge.

Each strip grows by a fixed number of centimetres. Pack as many complete
bars as fit and measure the dark gap at the right edge in centimetres.
Charge mounting points per bar and multiply the squared gap by a penalty
factor to give wider gaps more weight in the layout score.
"""

import random as _random


SOURCE = (
    "sum(mount * ((growth*x + base)//block) + "
    "penalty * (growth*x + base - block*((growth*x + base)//block))**2 "
    "for x in range(n))"
)


def generate(seed, n):
    rng = _random.Random(seed)
    return {
        "n": n,
        "base": rng.randint(40, 180),
        "growth": rng.randint(1, 7),
        "block": rng.randint(8, 36),
        "mount": rng.randint(10, 60),
        "penalty": rng.randint(1, 12),
    }


def typed(params):
    a, b, d = params["growth"], params["base"], params["block"]
    p = params["penalty"]
    # With y whole bars the gap is b + a*x - d*y centimetres.
    # Expand its square and add the mounting charge to the y term.
    c = (
        p*b*b, 2*p*a*b, params["mount"] - 2*p*b*d,
        p*a*a, -2*p*a*d, p*d*d,
        0, 0, 0, 0,
    )
    return params["n"], a, b, d, c


def direct(params):
    length, growth, block = params["base"], params["growth"], params["block"]
    mount, penalty = params["mount"], params["penalty"]
    score = 0
    for _ in range(params["n"]):
        bars, gap = divmod(length, block)
        score += mount * bars + penalty * gap * gap
        length += growth
    return score

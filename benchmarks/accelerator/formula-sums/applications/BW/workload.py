"""Budget for colour packs along a straight row of mural panels.

Panel x needs start + step*x millilitres. Every panel uses a different
tint, so its order rounds up to whole packs of size pack millilitres.
The paint desk is beside panel zero. Each pack costs price cents plus
carry cents per panel spacing from the desk. Sum the invoice in cents.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    pack = rng.choice((125, 150, 200, 250, 300, 375))
    source = "sum(((start + step * x + pack - 1) // pack) * (price + carry * x) for x in range(n))"
    params = {
        "n": n,
        "start": rng.randint(25, 250),
        "step": rng.randint(5, 40),
        "pack": pack,
        "price": pack + rng.randint(100, 400),
        "carry": rng.randint(1, 6),
    }
    return source, params


def direct(params):
    n = params["n"]
    pack = params["pack"]
    offset = params["start"] + pack - 1
    step = params["step"]
    price = params["price"]
    carry = params["carry"]
    total = 0
    for x in range(n):
        packs = (offset + step * x) // pack
        total += packs * (price + carry * x)
    return total

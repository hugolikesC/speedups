"""Budget museum gallery coverage in cents for a run of late openings.

Each x indexes one crew-hour across galleries and dates. A crew has one
lead and several aides. The roster fills regular crew-hours first, then
pays time and a half. Wage and lead rates are cents per half hour, so an
overtime hour costs three half hours of base pay for each worker.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    regular = rng.randint(n // 2, 9 * n // 10) if n > 1 else rng.randint(0, n)
    params = {
        "n": n,
        "regular": regular,
        "aides": rng.randint(2, 6),
        "wage": rng.randint(850, 1400),
        "lead": rng.randint(1450, 2100),
    }
    source = (
        "sum(3 * (aides * wage + lead) if x >= regular "
        "else 2 * (aides * wage + lead) for x in range(n))"
    )
    return source, params


def direct(params):
    hourly = 2 * params["lead"] + params["aides"] * (2 * params["wage"])
    regular = params["regular"]
    total = 0
    for x in range(params["n"]):
        total += hourly
        if x >= regular:
            total += hourly // 2
    return total

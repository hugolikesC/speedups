"""Budget staff seconds for one test firing of each feasible kiln load.

Each mix starts with one mug and one plate. The grid indices x and y count
extra mugs and plates. A firing must meet a minimum piece count and fit
both the shelf area in mug footprints and the mass limit in 100 g units.
Handling time includes setup and loading and unloading each piece.
"""

from random import Random


def generate(seed, n, h):
    source = (
        "sum(setup + mug * (x + 1) + plate * (y + 1) "
        "for x in range(n) for y in range(h) "
        "if x + 1 + span * (y + 1) <= area "
        "and mw * (x + 1) + pw * (y + 1) <= load "
        "and x + y + 2 >= least)"
    )
    rng = Random(seed)
    span = rng.randint(3, 4)
    mw = rng.randint(3, 5)
    pw = rng.randint(5, 7)

    # Size both limits for a central mix. Plates take more area per unit mass.
    mugs = 1 + n // 2
    plates = 1 + h // 2
    params = {
        "n": n,
        "h": h,
        "setup": rng.randint(180, 420),
        "mug": rng.randint(20, 35),
        "plate": rng.randint(45, 65),
        "span": span,
        "area": mugs + span * plates,
        "mw": mw,
        "pw": pw,
        "load": mw * mugs + pw * plates,
        "least": 2 + (mugs + plates - 1) // 2,
    }
    return source, params


def direct(params):
    seconds = 0
    for mugs in range(1, params["n"] + 1):
        for plates in range(1, params["h"] + 1):
            if mugs + plates < params["least"]:
                continue
            if mugs + plates * params["span"] > params["area"]:
                continue
            if mugs * params["mw"] + plates * params["pw"] > params["load"]:
                continue
            seconds += params["setup"]
            seconds += mugs * params["mug"]
            seconds += plates * params["plate"]
    return seconds

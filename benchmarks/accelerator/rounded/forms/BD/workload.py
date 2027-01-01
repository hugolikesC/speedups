"""Ice supplier quotes for consecutive order sizes, in cents.

Each sealed pack contains two clear ice cubes. The supplier freezes a few
spares for breakage and charges for each tray started. Each quote includes
one delivery. The total covers n quotes beginning with the minimum order.
"""

from random import Random as _Random


SOURCE = (
    "sum(delivery + wrap * (minimum + x) "
    "+ freeze * ((2 * (minimum + x) + spares + slots - 1) // slots) "
    "for x in range(n))"
)


def generate(seed, n):
    rng = _Random(seed)
    return {
        "n": n,
        "minimum": rng.randint(8, 36),
        "spares": rng.randint(1, 6),
        "slots": rng.choice((12, 15, 18, 24)),
        "delivery": rng.randint(650, 1800),
        "wrap": rng.randint(4, 11),
        "freeze": rng.randint(120, 290),
    }


def typed(params):
    packs = params["minimum"]
    slots = params["slots"]
    # Adding slots minus one rounds a partial tray up to a full tray.
    offset = 2 * packs + params["spares"] + slots - 1
    fixed = params["delivery"] + packs * params["wrap"]
    costs = (fixed, params["wrap"], params["freeze"], 0, 0, 0, 0, 0, 0, 0)
    return params["n"], 2, offset, slots, costs


def direct(params):
    total = 0
    for x in range(params["n"]):
        packs = params["minimum"] + x
        trays, loose = divmod(2 * packs + params["spares"], params["slots"])
        if loose:
            trays += 1
        total += params["delivery"] + packs * params["wrap"] + trays * params["freeze"]
    return total

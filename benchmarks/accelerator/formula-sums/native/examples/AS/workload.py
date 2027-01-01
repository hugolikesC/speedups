"""Total tool kit rental in cents for a series of repair workshops.

Session x has first + gain * x participants, starting at x = 0. Each
participant needs one kit. The desk rents kits individually or in sealed
crates of four to eight. The crate discount is smaller than the rent for
one kit, so the cheapest order uses full crates for complete groups and
loose kits for the rest.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    size = rng.choice((4, 5, 6, 8))
    single = 50 * rng.randint(14, 31)
    crate = size * single - 50 * rng.randint(2, 10)
    params = {
        "n": n,
        "first": rng.randint(6, 20),
        "gain": rng.randint(1, 3),
        "size": size,
        "single": single,
        "crate": crate,
    }
    source = (
        "sum(crate * ((gain * x + first) // size) + "
        "single * (gain * x + first - size * ((gain * x + first) // size)) "
        "for x in range(n))"
    )
    return source, params


def direct(params):
    participants = params["first"]
    total = 0
    for _ in range(params["n"]):
        crates, loose = divmod(participants, params["size"])
        total += crates * params["crate"] + loose * params["single"]
        participants += params["gain"]
    return total

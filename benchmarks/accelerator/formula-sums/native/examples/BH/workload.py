"""Budget a market stall's crate rental and packing costs in cents.

On trading day x, starting at zero, the stall brings first + growth*x
fruit punnets. Each rented crate holds up to size punnets. Even a partly
filled crate costs the full daily rent. The packer also charges a fee per
punnet. Crates are returned at closing, so each day is rounded separately.
"""

from random import Random


FORMULA = (
    "sum(rent * ((growth*x + first + size - 1)//size)"
    " + fee * (first + growth*x) for x in range(n))"
)


def generate(seed, n, h):
    rng = Random(seed)
    return FORMULA, {
        "n": n,
        "first": rng.randint(20, 90),
        "growth": rng.randint(1, 5),
        "size": rng.choice((8, 10, 12, 16, 20)),
        "rent": rng.randint(6, 18) * 5,
        "fee": rng.randint(1, 4),
    }


def direct(params):
    punnets = params["first"]
    growth = params["growth"]
    size = params["size"]
    rent = params["rent"]
    fee = params["fee"]
    cost = 0
    for day in range(params["n"]):
        crates, leftover = divmod(punnets, size)
        if leftover:
            crates += 1
        cost += crates * rent + punnets * fee
        punnets += growth
    return cost

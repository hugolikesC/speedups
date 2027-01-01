"""Calculate staging fees in cents for incoming boxes awaiting a courier.

A box arrives once per period. A courier clears it a few minutes later,
before the next box arrives. Events happen at the start of minute x.
The first minute on the bench costs base cents. Each further minute
for that box costs extra cents more than the previous minute.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    period = rng.randint(7, 11)
    first = rng.randint(0, 2)
    delay = rng.randint(2, 4)
    # The kth arrival occurs at k * period - arrival, starting with k = 1.
    params = {
        "n": n,
        "period": period,
        "arrival": period - first,
        "pickup": period - first - delay,
        "base": rng.randint(2, 8),
        "extra": rng.randint(1, 3),
    }
    source = (
        "sum(base + extra * (x + arrival - period * ((x + arrival) // period)) "
        "for x in range(n) if (x + arrival) // period > (x + pickup) // period)"
    )
    return source, params


def direct(params):
    period = params["period"]
    next_box = period - params["arrival"]
    next_round = period - params["pickup"]
    fee = 0
    total = 0
    for minute in range(params["n"]):
        if minute == next_box:
            fee = params["base"]
            next_box += period
        if minute == next_round:
            fee = 0
            next_round += period
        if fee:
            total += fee
            fee += params["extra"]
    return total

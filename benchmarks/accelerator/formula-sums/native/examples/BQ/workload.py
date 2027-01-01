"""Estimate staging fees for bundles of cut fabric at a sewing workshop.

Deliveries repeat every cycle of five-minute slots. A runner picks up each
bundle before the next arrives. The review starts partway through a cycle.
The drop and pickup offsets set the two schedules relative to slot zero.

At the start of slot x, after any delivery or pickup, a bundle still on
the rack costs base cents plus extra cents per slot already spent there.
The total covers n slots, including any wait carried into the review.
"""

from random import Random


def generate(seed, n, h):
    rng = Random(seed)
    cycle = rng.randint(4, 10)
    delay = rng.randint(2, cycle - 2)
    drop = cycle + rng.randrange(cycle)
    params = {
        "n": n,
        "cycle": cycle,
        "drop": drop,
        "pickup": drop - delay,
        "base": rng.randint(3, 9),
        "extra": rng.randint(1, 4),
    }
    source = (
        "sum(base + extra * (x + drop - cycle * ((x + drop) // cycle)) "
        "for x in range(n) if ((x + drop) // cycle) > ((x + pickup) // cycle))"
    )
    return source, params


def direct(params):
    cycle = params["cycle"]
    delay = params["drop"] - params["pickup"]
    age = params["drop"] - cycle
    base = params["base"]
    extra = params["extra"]
    total = 0
    for _ in range(params["n"]):
        if age < delay:
            total += base + extra * age
        age += 1
        if age == cycle:
            age = 0
    return total

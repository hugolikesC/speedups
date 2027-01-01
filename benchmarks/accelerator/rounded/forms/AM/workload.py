"""Total shuttle travel in millimetres for a rack under a sloping rail.

Each bay uses the highest grid slot at or below the rail. Its signed row
passes through zero. The shuttle moves one axis at a time and returns to
the loading dock after each tote. Planned tote counts grow along the rack.
"""

import random as _random


SOURCE = (
    "sum(2*(loads + extra*x)*(pitch*(x + lead) + "
    "lift*(depth + (rise*x + offset)//run)) for x in range(n))"
)


def generate(seed, n):
    rng = _random.Random(seed)
    run = rng.randint(8, 25)
    # The first slot is one or two rows below zero. The dock at
    # (-lead, -depth) is always farther left and lower than every bay.
    return dict(n=n, run=run, rise=rng.randint((run+1)//2, run-1),
                offset=-rng.randint(1, 2*run), lead=rng.randint(1, 5),
                depth=rng.randint(3, 6), pitch=rng.randint(120, 450),
                lift=rng.randint(60, 190), loads=rng.randint(1, 5),
                extra=rng.randint(1, 3))


def typed(params):
    pitch, lift = params["pitch"], params["lift"]
    loads, extra = params["loads"], params["extra"]
    # One leg covers origin + pitch*x + lift*y millimetres.
    origin = pitch*params["lead"] + lift*params["depth"]
    c = (2*loads*origin, 2*(extra*origin + loads*pitch), 2*loads*lift,
         2*extra*pitch, 2*extra*lift, 0, 0, 0, 0, 0)
    return params["n"], params["rise"], params["offset"], params["run"], c


def direct(params):
    rise, offset, run = params["rise"], params["offset"], params["run"]
    pitch, lift = params["pitch"], params["lift"]
    lead, depth = params["lead"], params["depth"]
    loads, extra = params["loads"], params["extra"]
    total = 0
    for x in range(params["n"]):
        row = (rise*x + offset) // run
        across = pitch * (x + lead)
        vertical = lift * (depth + row)
        total += (loads + extra*x) * 2 * (across + vertical)
    return total

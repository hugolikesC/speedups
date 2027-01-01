"""Total a yard crane's lift fees in whole dollars.

The base fee covers delivery to the nearest storage lane, numbered zero.
Each lane farther out adds one metre of reach. The yard distributes loads
by stepping one or two lanes inward or outward after each lift, wrapping
at either end. An odd lane count lets either stride visit every lane.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    lanes = rng.randrange(7, 24, 2)
    first = rng.randrange(lanes)
    step = rng.choice((-2, -1, 1, 2))
    base_fee = rng.randint(10, 24)
    per_metre = rng.randint(1, 4)
    return n, lanes, first, step, base_fee, per_metre


def total(n, lanes, first, step, base_fee, per_metre):
    total = 0
    for i in range(n):
        total += base_fee + per_metre * ((step * i + first) % lanes)
    return total


def check(n, lanes, first, step, base_fee, per_metre):
    """Walk the delivery sequence and bill the extra metres together."""
    lane = first
    extra_metres = 0
    for _ in range(n):
        extra_metres += lane
        lane += step
        if lane < 0:
            lane += lanes
        elif lane >= lanes:
            lane -= lanes
    return n * base_fee + extra_metres * per_metre

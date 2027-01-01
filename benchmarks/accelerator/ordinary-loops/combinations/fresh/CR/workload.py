"""Count litres of water used by a nursery over n days.

The crew waters one growing bay per day, cycling through the bays in order.
Each bay has a fixed demand in litres per visit. The daily water allocation
changes once, without restarting the rotation. Unused water returns to the
reservoir each evening and unmet demand does not carry over.
"""

from itertools import cycle, islice
from random import Random


def generate(seed, n):
    rng = Random(seed)
    bays = rng.randint(3, 6)
    demand = [rng.randint(12, 50) * 10 for _ in range(bays)]
    initial, revised = rng.sample(range(150, 451, 25), 2)
    change_day = rng.randrange(1, n) if n > 1 else n
    return n, demand, change_day, initial, revised


def total(n, demand, change_day, initial, revised):
    rotation = cycle(demand)
    before = sum(min(initial, need) for need in islice(rotation, change_day))
    after = sum(min(revised, need) for need in islice(rotation, n - change_day))
    return before + after


def check(n, demand, change_day, initial, revised):
    # Subtract what each bay sends back on its scheduled watering days.
    allocated = change_day * initial + (n - change_day) * revised
    returned = 0
    for bay, need in enumerate(demand):
        visits = len(range(bay, n, len(demand)))
        early = len(range(bay, change_day, len(demand)))
        returned += early * max(initial - need, 0)
        returned += (visits - early) * max(revised - need, 0)
    return allocated - returned

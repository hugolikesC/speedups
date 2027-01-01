"""How many seconds remain on an airport shuttle's countdown after n legs?

The shuttle starts two minutes before its first terminal deadline. Each
departure from the terminal advances the deadline by one scheduled lap.
Each leg consumes its actual travel time. A negative reading means the
deadline has passed. Seeds vary the depot approach, stops and leg times.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    stops = rng.randint(3, 24)
    approach = rng.randint(0, 6)

    # The service loop runs in stop order, beginning at terminal zero.
    next_stop = list(range(1, stops)) + [0]
    changes = []
    scheduled_lap = 0
    for _ in range(stops):
        scheduled = 30 * rng.randint(2, 7)
        scheduled_lap += scheduled
        actual = scheduled + rng.randint(-15, 25)
        changes.append(-actual)
    changes[0] += scheduled_lap

    # Depot checkpoints are numbered outward from the terminal.
    initial = 0
    for _ in range(approach):
        next_stop.append(initial)
        changes.append(-rng.randint(15, 45))
        initial = len(next_stop) - 1
    return n, initial, next_stop, changes


def total(n, initial, next_stop, changes):
    remaining = 120
    stop = initial
    for i in range(n):
        stop, remaining = next_stop[stop], remaining + changes[stop]
    return remaining


def check(n, initial, next_stop, changes):
    """Sum the approach by checkpoint interval and the service loop by laps."""
    stops = next_stop.index(0) + 1
    approach = initial - stops + 1 if initial else 0
    used = min(approach, n)
    inbound = sum(changes[initial + 1 - used:initial + 1])
    laps, tail = divmod(n - used, stops)
    return 120 + inbound + laps * sum(changes[:stops]) + sum(changes[:tail])

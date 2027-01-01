"""Count rail deliveries that arrive when a yard inspection round starts.

Times are integer quarter-hours from the start of the roster. The delivery
timetable runs forward and the inspector's log lists the latest round first.
Each service has its own spacing and offset. Yard setup can cancel a few
early events on either schedule.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    # Limit the span of each roster. When n exceeds the usual parameter
    # bound, unit spacing leaves n itself as the only large endpoint.
    limit = max(1, min(10, 10**7 // max(1, n)))
    delivery_gap = rng.randint(1, limit)
    round_gap = rng.randint(1, limit)
    setup = min(6, n // 4)

    # One event per block of slots, apart from the skipped opening blocks.
    first = rng.randint(0, setup) * delivery_gap + rng.randrange(delivery_gap)
    stop = n * delivery_gap
    latest = n * round_gap - rng.randrange(round_gap)
    cutoff = rng.randint(0, setup) * round_gap
    return first, stop, delivery_gap, latest, cutoff, -round_gap


def total(first, stop, delivery_gap, latest, cutoff, round_step):
    deliveries = range(first, stop, delivery_gap)
    inspections = range(latest, cutoff, round_step)
    return sum(slot in inspections for slot in deliveries)


def check(first, stop, delivery_gap, latest, cutoff, round_step):
    # Walk inspection rounds backward and test the delivery cadence directly.
    matches = 0
    slot = latest
    while slot > cutoff:
        if first <= slot < stop and (slot - first) % delivery_gap == 0:
            matches += 1
        slot += round_step
    return matches

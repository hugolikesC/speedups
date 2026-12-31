"""Duration of forklift shortages and spare capacity on a dispatch plan."""

from collections import Counter
from itertools import accumulate
from random import Random


def generate(seed, n, horizon):
    """Return signed reservations and staffed periods for an exact report grid."""
    if not 0 <= n <= 200000 or not 0 <= horizon <= 10**15:
        raise ValueError("unsupported dispatch report size")
    if not n:
        return horizon, ()

    rng = Random(seed)
    # Each dispatch sheet has up to 40 records over 120 five-minute slots.
    # On a short timeline several warehouse zones share the same shift.
    sheets = (n + 39) // 40
    shifts = min(sheets, max(1, horizon // 120))
    slots = 120 * shifts
    quota, extra = divmod(n, sheets)
    events = []
    for sheet in range(sheets):
        base = 120 * (sheet % shifts)
        records = quota + (sheet < extra)
        first = rng.randrange(2, 8)
        second = rng.randrange(10, 18)
        plan = []
        if records >= 3:
            fleet = 1 + records // 16 + rng.randrange(2)
            pause = first + rng.randrange(42, 47)
            plan.extend(((first, pause, -fleet), (pause + 6, first + 102, -fleet)))
        if records >= 9:
            relief = 1 + records // 22 + rng.randrange(2)
            pause = second + rng.randrange(48, 54)
            plan.extend(((second, pause, -relief), (pause + 6, second + 102, -relief)))

        arrivals = (rng.randrange(12, 20), rng.randrange(31, 41))
        deadlines = (rng.randrange(80, 91), rng.randrange(101, 113))
        for _ in range(records - len(plan)):
            pallets = rng.choice((6, 8, 12, 12, 16, 16, 24, 30, 48))
            lifts = (pallets + 15) // 16
            # Two setup slots, then up to two pallets per forklift per slot.
            duration = 2 + (pallets + 2*lifts - 1) // (2*lifts)
            kind = rng.randrange(10)
            if kind < 4:
                start = rng.choice(arrivals) + rng.randrange(4)
            elif kind < 8:
                start = rng.choice(deadlines) - rng.randrange(4) - duration
            else:
                start = rng.randrange(first, second + 103 - duration)
            plan.append((start, start + duration, lifts))
        for a, b, load in plan:
            events.append(((base+a)*horizon // slots, (base+b)*horizon // slots, load))
    return horizon, tuple(events)


def direct(horizon, events):
    """Build the net reservation histogram for a short report."""
    changes = [0] * (horizon + 1)
    for a, b, load in events:
        changes[a] += load
        changes[b] -= load
    changes.pop()
    return tuple(sorted(Counter(accumulate(changes)).items()))

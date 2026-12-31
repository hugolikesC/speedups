"""Batch audit of temperature streams, calibration profiles and report rules."""

from random import Random


def _slots(schedule, budget):
    # Store the first entry for every key before adding optional entries.
    for slot in range(max(count for _, count in schedule)):
        for key, count in schedule:
            if slot < count:
                yield key, slot
                budget -= 1
                if not budget:
                    return


def _capture(rng, n):
    # A gateway polls thermometers in rotation. Each has a reporting plan,
    # a factory profile and a current deviation in tenths of a degree.
    fleet = rng.randint(8, 32)
    plans = tuple(rng.randint(1, 5) for _ in range(fleet))
    factory = tuple(rng.randint(1, 6) for _ in range(fleet))
    offsets = [rng.randint(-10, 10) for _ in range(fleet)]
    batches = []
    readings = []
    while len(readings) < n:
        batch = len(batches)
        stream = batch % fleet
        status = 0 if rng.randrange(40) == 0 else 1
        batches.append((status, batch, stream, plans[stream]))
        size = min(n - len(readings), rng.choice((8, 12, 16, 16, 24)))
        x = offsets[stream]
        for tick in range(size):
            x = max(-30, min(30, x + rng.randint(-2, 2)))
            level = (x >= 4) + (x >= 15) - (x <= -4) - (x <= -15)
            readings.append((level, tick, batch, x))
        offsets[stream] = x
    return tuple(batches), tuple(readings), factory[:len(batches)]


def generate(seed, n):
    """Return the six tables, their join edges and the stream grouping column."""
    if type(n) is not int or not 1 <= n <= 8192:
        raise ValueError("n must be an integer from 1 through 8192")
    rng = Random(seed)
    batches, readings, factory = _capture(rng, n)

    # Some streams also run a device-specific trial profile in opposition
    # to the production profile shared by their model.
    assignments = tuple((s, rng.choice((1, 1, 1, 2))) for s in range(len(factory)))
    profiles = tuple(
        (1 if slot == 0 else -1, s, slot, factory[s] if slot == 0 else 100 + s)
        for s, slot in _slots(assignments, n)
    )
    active = dict.fromkeys(row[3] for row in profiles)
    points = tuple((profile, rng.randint(2, 4)) for profile in active)
    references = tuple(
        (1, (0, 20, 40, -10)[slot], profile, slot)
        for profile, slot in _slots(points, n)
    )

    # Plans mix high and low deviation rules. Rules can feed several outputs.
    plans = dict.fromkeys(row[3] for row in batches)
    policy = tuple((plan, rng.choice((1, 2, 2, 3, 4))) for plan in plans)
    rules = tuple(
        ((1, -1, 2, -2)[slot], plan, rule, (4, -4, 15, -15)[slot])
        for rule, (plan, slot) in enumerate(_slots(policy, n))
    )
    routes = tuple((row[2], rng.choice((1, 1, 2, 3))) for row in rules)
    outputs = tuple(
        (rng.choice((1, 1, 1, 2)), rule, channel, rng.randint(1, 8))
        for rule, channel in _slots(routes, n)
    )

    tables = batches, readings, profiles, references, rules, outputs
    edges = ((0, 1, 2), (0, 2, 1), (2, 3, 2), (0, 3, 1), (4, 2, 1))
    return tables, edges, 2

"""Build synthetic park activity enquiries, passes, starts and kit menus."""

from random import Random


def generate(seed, n):
    """Return the tables, parent edges and grouping column for n enquiry events."""
    if type(n) is not int:
        raise TypeError("n must be an integer")
    if not 1 <= n <= 8192:
        raise ValueError("n is outside the supported range")

    rng = Random(seed)
    activity_count = (n + 11) // 12
    day_count = (activity_count + 2) // 3
    programs = []
    starts = []
    demand = []
    stations = 0
    for activity in range(activity_count):
        day, sport = divmod(activity, 3)
        promo = rng.choice((1, 1, 1, 2))
        programs.append((promo, day, activity, sport))
        demand.extend([activity] * rng.randint(1, 6))

        # Morning and afternoon starts sometimes use different outfitters.
        count = min(n // activity_count, rng.randint(2, 6))
        split = count >= 4 and rng.randrange(2) == 0
        for j in range(count):
            minute = 540 + 90 * j
            station = stations + int(split and minute >= 720)
            starts.append((2 if j == 0 else 1, minute, station, activity))
        stations += 2 if split else 1

    passes = []
    for day in range(day_count):
        # Standard entry, premium pass and membership admission.
        kinds = min(n // day_count, rng.choice((1, 2, 2, 3)))
        for kind in range(kinds):
            passes.append(((1, 2, 0)[kind], day, len(passes), kind))

    kits = []
    for station in range(stations):
        models = min(n // stations, rng.randint(2, 5))
        for model in range(models):
            eligible = int(rng.randrange(8) != 0)
            kits.append((eligible, len(kits), station, model))

    events = []
    outstanding = []
    for ref in range(n):
        if outstanding and rng.randrange(12) == 0:
            # Reverse one prior quote, removing it from the open set.
            pos = rng.randrange(len(outstanding))
            original = outstanding[pos]
            outstanding[pos] = outstanding[-1]
            outstanding.pop()
            qty, ticket, activity, channel = events[original]
            events.append((-qty, ticket, activity, channel))
        else:
            outstanding.append(ref)
            qty = rng.choice((1, 1, 2))
            events.append((qty, ref, rng.choice(demand), rng.randrange(3)))

    tables = []
    for rows in (programs, events, passes, starts, kits):
        rng.shuffle(rows)
        tables.append(tuple(rows))
    edges = ((0, 2, 2), (0, 1, 1), (0, 2, 3), (3, 2, 2))
    return tuple(tables), edges, 1

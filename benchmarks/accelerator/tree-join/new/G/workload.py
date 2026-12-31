"""Day-pass interest and scheduled resort activities."""

from random import Random


def _interest(rng, n, dates, span):
    # The last two positions in each calendar block attract twice the interest.
    pool = tuple(day for day in range(dates)
                 for _ in range(2 if day % span >= span - 2 else 1))
    active = [[] for _ in range(dates)]
    events = []
    for event in range(n):
        day = rng.choice(pool)
        queue = active[day]
        if queue and rng.randrange(6) == 0:
            # Withdraw an existing inquiry without shifting the rest of the list.
            pos = rng.randrange(len(queue))
            inquiry = queue[pos]
            queue[pos] = queue[-1]
            queue.pop()
            delta = -1
        else:
            inquiry = event
            queue.append(inquiry)
            delta = 1
        events.append((delta, inquiry, day // span, day))
    return tuple(events)


def _offers(rng, n, dates, span):
    maximum = min(4, n // dates)
    offers = []
    for day in range(dates):
        if day % span == 0:
            size = rng.randint(min(2, maximum), maximum)
            menu = rng.sample(range(8), size)
        for activity in menu:
            # A service offered on two days has separate scheduling keys.
            offers.append((1, day, 8 * day + activity, activity))
    return tuple(offers)


def _schedule(rng, n, offers):
    allowance = n // len(offers)
    options = []
    starts = []
    for _, _, offer, activity in offers:
        for level in range(rng.randint(1, min(3, allowance))):
            supplement = 5 * level * (1 + activity % 3)
            options.append((1, level, supplement, offer))
        hours = rng.sample(range(8, 19, 2), rng.randint(1, min(4, allowance)))
        for hour in sorted(hours):
            opened = 0 if rng.randrange(12) == 0 else 1
            starts.append((opened, len(starts), offer, hour * 60))

    stations = []
    maximum = min(2, n // len(starts))
    for _, slot, _, minute in starts:
        for station in range(rng.randint(1, maximum)):
            capacity = rng.choice((1, 2, 2))
            # Midday sessions have more places already taken.
            vacant = rng.randrange(capacity + 1)
            if 600 <= minute <= 840:
                vacant = min(vacant, rng.randrange(capacity + 1))
            stations.append((vacant, station, slot, capacity))
    return tuple(options), tuple(starts), tuple(stations)


def generate(seed, n):
    """Return the event, offer, option, start and station tables with their joins."""
    if type(n) is not int:
        raise TypeError("n must be an integer")
    if not 1 <= n <= 8192:
        raise ValueError("n must be between 1 and 8192")
    rng = Random(seed)
    dates = max(1, n // rng.randint(18, 32))
    span = rng.randint(4, 7)
    events = _interest(rng, n, dates, span)
    offers = _offers(rng, n, dates, span)
    options, starts, stations = _schedule(rng, n, offers)
    edges = ((0, 3, 1), (1, 2, 3), (1, 2, 2), (3, 1, 2))
    return (events, offers, options, starts, stations), edges, 2

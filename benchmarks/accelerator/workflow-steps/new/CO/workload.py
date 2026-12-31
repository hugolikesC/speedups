"""Timed transfers between services with repeating hourly departures."""

from bisect import bisect_left


def _connection(depart, ride, walk, slots):
    """Choose the first attainable onward departure, including exact ties."""
    ready = (depart + ride + walk) % 3600
    index = bisect_left(slots, ready)
    if index == len(slots):
        index = 0
    wait = (slots[index] - ready) % 3600
    return index, ride + walk + wait - 1800


def generate(seed, n, m, horizon):
    """Build hourly interchange calendars and a batch of connection requests."""
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid timetable size")

    # Reproducible integer draws, one update regardless of the requested span.
    state = seed & ((1 << 64) - 1)

    def draw(width):
        nonlocal state
        state = (2862933555777941757 * state + 3037000493) & ((1 << 64) - 1)
        return (state * width) >> 64

    nxt = [0] * n
    cost = [0] * n
    opening = []
    cursor = 0
    while cursor < n:
        circuit = 4 + draw(11)
        feeders = 2 + draw(10)
        services = []
        for link in range(circuit + feeders):
            if cursor == n:
                break
            frequency = (3, 4, 5, 6, 8, 10, 12)[draw(7)] if link < circuit else 1 + draw(4)
            count = min(n - cursor, frequency)
            spacing = 3600 // count
            jitter = spacing // 5
            phase = draw(spacing - jitter)
            slots = tuple(i * 3600 // count + phase + draw(jitter) for i in range(count))
            services.append((cursor, slots))
            opening.append(cursor)
            cursor += count

        circuit = min(circuit, len(services))
        for link, (base, slots) in enumerate(services):
            onward = (link + 1) % circuit if link < circuit else draw(circuit)
            destination, departures = services[onward]
            ride = 420 + draw(1201)
            walk = 75 + draw(226)
            for i, departure in enumerate(slots):
                slot, delay = _connection(departure, ride, walk, departures)
                nxt[base + i] = destination + slot
                cost[base + i] = delay

    queries = []
    lower = horizon // 2
    for i in range(m):
        # Include regular checks of the first departure on a service.
        start = opening[draw(len(opening))] if draw(4) == 0 else draw(n)
        transfers = horizon if i == 0 else lower + draw(horizon - lower + 1)
        queries.append((start, transfers))
    return tuple(nxt), tuple(cost), tuple(queries)


def direct(nxt, cost, queries):
    """Follow the posted connections and report signed seconds over target."""
    replies = []
    for state, transfers in queries:
        delay = 0
        for _ in range(transfers):
            delay += cost[state]
            state = nxt[state]
        replies.append((state, delay))
    return tuple(replies)

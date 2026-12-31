"""Replay cable car departures against a station boarding target."""


def _boardings(parties, seats, phases, rack):
    count = len(parties)
    for phase in range(phases):
        capacity = seats - 2 if phase == rack else seats
        destination = ((phase + 1) % phases) * count
        # When the starting position advances, remove only the first
        # party and reuse the space count for the others.
        cursor = load = 0
        for first in parties:
            while load + parties[cursor] <= capacity:
                load += parties[cursor]
                cursor = (cursor + 1) % count
            yield destination + cursor, load - (seats - 1)
            load -= first


def generate(seed, n, m, horizon):
    if not (1 <= n <= 200000 and 0 <= m <= 200000 and 0 <= horizon <= 10**15):
        raise ValueError("invalid replay dimensions")
    state = seed & 0xffffffffffffffff

    def draw(limit):
        nonlocal state
        state = (state * 6364136223846793005 + 1442695040888963407) & 0xffffffffffffffff
        return (state * limit) >> 64

    mixes = (
        (1, 1, 1, 1, 2, 2, 2, 3, 4),
        (1, 1, 2, 2, 2, 2, 3, 3, 4),
        (1, 2, 2, 3, 3, 3, 4, 4, 4),
    )
    nxt, costs, openings = [], [], []
    while len(nxt) < n:
        base = len(nxt)
        openings.append(base)
        remaining = n - base
        if remaining < 72:
            phases, count, rack = 1, remaining, -1
        else:
            phases = 2 + draw(5)
            count = min(24 + draw(217), (remaining - 12) // phases)
            rack = draw(phases)
        seats = (6, 8, 8, 10)[draw(4)]
        mix = mixes[draw(len(mixes))]
        parties = tuple(mix[draw(len(mix))] for _ in range(count))
        for target, cost in _boardings(parties, seats, phases, rack):
            nxt.append(base + target)
            costs.append(cost)

    # Some forecasts restart a service, others resume at a recorded cursor.
    starts = tuple(openings[draw(len(openings))] if draw(5) == 0 else draw(n)
                   for _ in range(m))
    low = horizon // 2
    queries = tuple((x, horizon if i == 0 else low + draw(horizon - low + 1))
                    for i, x in enumerate(starts))
    return tuple(nxt), tuple(costs), queries


def direct(nxt, cost, queries):
    answers = []
    for start, steps in queries:
        marker, balance = start, 0
        for _ in range(steps):
            balance += cost[marker]
            marker = nxt[marker]
        answers.append((marker, balance))
    return tuple(answers)

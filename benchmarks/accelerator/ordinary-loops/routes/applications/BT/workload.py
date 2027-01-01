"""Find how many seconds a checkpoint shuttle gains or loses over n legs.

A depot serves two separate checkpoint zones. A shuttle may take a one-way
approach before travelling its circuit loaded one way and empty on return.
Direction is part of the checkpoint ID. Loaded inspections add delay,
while empty returns recover time. Positive totals mean running late.
The assigned zone, approach length, circuit length and times vary by seed.
"""

from random import Random


def generate(seed, n):
    rng = Random(seed)
    outbound_legs = (rng.randint(2, 5), rng.randint(6, 14))
    approaches = (rng.randint(0, 5), rng.randint(0, 9))
    count = 2 * sum(outbound_legs) + sum(approaches)
    identifiers = list(range(count))
    rng.shuffle(identifiers)
    links = [0] * count
    seconds = [0] * count
    starts = []
    for legs, approach in zip(outbound_legs, approaches):
        path = [identifiers.pop() for _ in range(approach + 2 * legs)]
        starts.append(path[0])
        for here, following in zip(path, path[1:]):
            links[here] = following
        links[path[-1]] = path[approach]

        for checkpoint in path[:approach]:
            seconds[checkpoint] = rng.randint(-4, 12)
        for checkpoint in path[approach:approach + legs]:
            seconds[checkpoint] = rng.randint(2, 12)
        for checkpoint in path[approach + legs:]:
            seconds[checkpoint] = -rng.randint(2, 12)

    return n, rng.choice(starts), links, seconds


def total(n, initial, links, seconds):
    result = 0
    state = initial
    for i in range(n):
        result += seconds[state]
        state = links[state]
    return result


def check(n, initial, links, seconds):
    # Trace one approach and one round trip, then count complete trips.
    first_visit = {}
    changes = []
    state = initial
    while state not in first_visit:
        first_visit[state] = len(changes)
        changes.append(seconds[state])
        state = links[state]

    start = first_visit[state]
    if n <= start:
        return sum(changes[:n])
    trip = changes[start:]
    laps, remainder = divmod(n - start, len(trip))
    return sum(changes[:start]) + laps * sum(trip) + sum(trip[:remainder])

"""Visitor route checks in a river park with signed paths on both banks."""

from random import Random


def _paths(rng, n):
    # Even and odd posts at the same station face each other across the river.
    paths = [[] for _ in range(n)]
    for bank in (0, 1):
        remaining = 0
        for post in range(bank, n - 2, 2):
            if remaining == 0:
                remaining = rng.randrange(3, 12)
                direction = rng.randrange(10)
            remaining -= 1
            if rng.randrange(75) == 0:
                continue  # A fallen tree closes both directions of this link.
            if direction != 0:
                paths[post].append(post + 2)
            if direction != 1:
                paths[post + 2].append(post)

    gates = []
    near = 0
    while near + 1 < n:
        paths[near].append(near + 1)
        paths[near + 1].append(near)
        gates.append(near + rng.randrange(2))
        near += 2 * rng.randrange(4, 14)
    return tuple(tuple(row) for row in paths), tuple(gates) or (0,)


def _itineraries(rng, n, gates, q):
    legs = []
    while len(legs) < q:
        gate = rng.choice(gates)
        if rng.randrange(5) == 0:
            # A through walker checks a connection to a pickup point.
            legs.append((gate, rng.choice(gates)))
            continue

        # A local party plans visits to nearby posts, then returns to its gate.
        station = gate // 2
        radius = rng.randrange(4, 25)
        low = max(0, 2 * (station - radius))
        high = min(n, 2 * (station + radius + 1))
        current = gate
        for _ in range(rng.randrange(1, 4)):
            stop = rng.randrange(low, high)
            legs.append((current, stop))
            current = stop
        legs.append((current, gate))
    return tuple(legs[:q])


def generate(seed, n, q):
    if type(n) is not int or type(q) is not int:
        raise TypeError("n and q must be integers")
    if not 1 <= n <= 8192 or not 0 <= q <= 8192:
        raise ValueError("Expected 1 to 8192 posts and 0 to 8192 requests")
    rng = Random(seed)
    graph, gates = _paths(rng, n)
    return graph, _itineraries(rng, n, gates, q)

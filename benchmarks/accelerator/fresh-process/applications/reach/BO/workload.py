"""Generate directed indoor routes among small gallery suites."""

from random import Random


def generate(seed, n, q):
    """Return outgoing door destinations and pairs of visitor locations."""
    if not 1 <= n <= 8192 or not 0 <= q <= 8192:
        raise ValueError("expected 1 to 8192 rooms and 0 to 8192 requests")

    rng = Random(seed)
    labels = list(range(n))
    rng.shuffle(labels)
    doors = [[] for _ in range(n)]
    suites = []
    owner = [0] * n

    start = 0
    while start < n:
        size = 1 if rng.randrange(6) == 0 else rng.randrange(3, 13)
        rooms = labels[start:start + size]
        start += len(rooms)
        for room in rooms:
            owner[room] = len(suites)
        suites.append(rooms)

        foyer = rooms[0]
        for room in rooms[1:]:
            direction = rng.randrange(6)
            if direction != 0:
                doors[foyer].append(room)
                if rng.randrange(12) == 0:
                    doors[foyer].append(room)  # Parallel entrance.
            if direction != 1:
                doors[room].append(foyer)

        # Some neighboring galleries share a one-way side door.
        for left, right in zip(rooms[1::2], rooms[2::2]):
            if rng.randrange(3) == 0:
                doors[left].append(right)

    # Only paired suites can have a passage between their foyers.
    for i in range(1, len(suites), 2):
        first, second = suites[i - 1], suites[i]
        if len(first) > 1 and len(second) > 1 and rng.randrange(5) == 0:
            doors[first[0]].append(second[0])

    requests = []
    for _ in range(q):
        source = rng.randrange(n)
        index = owner[source]
        partner = index ^ 1
        kind = rng.randrange(10)
        if kind < 6:
            target = rng.choice(suites[index])
        elif kind == 6:
            target = suites[index][0]
        elif kind < 9 and partner < len(suites):
            target = rng.choice(suites[partner])
        else:
            target = rng.randrange(n)
        requests.append((source, target))

    return tuple(tuple(row) for row in doors), tuple(requests)

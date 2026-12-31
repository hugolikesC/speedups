"""Depth windows for two linked views of a synthetic river survey."""

from random import Random


def generate(seed, n, q):
    rng = Random(seed)
    depths = []
    start = rng.randint(600, 3100)
    deep = rng.randrange(2)
    while len(depths) < n:
        span = rng.randint(18, 120)
        end = rng.randint(1700, 4800) if deep else rng.randint(300, 1200)
        for i in range(1, min(span, n - len(depths)) + 1):
            level = start + (end - start) * i // span
            depths.append(level + rng.randint(-40, 40))
        start, deep = end, not deep

    cursor = rng.randrange(n)
    direction = rng.choice((-1, 1))
    radii = (2, 5, 10, 25)
    radius = rng.choice(radii)
    requests = []
    while len(requests) < q:
        if rng.randrange(10) == 0:
            requests.append((cursor, cursor))
        # Each refresh asks for the detail view followed by its wider context.
        count = min(q - len(requests), 2 * rng.randint(2, 5))
        for i in range(count):
            reach = radius if i % 2 == 0 else 10 * radius
            requests.append((max(0, cursor - reach), min(n, cursor + reach + 1)))

        if rng.randrange(8) == 0:
            radius = rng.choice(radii)
        if cursor == 0:
            direction = 1
        elif cursor == n - 1:
            direction = -1
        elif rng.randrange(12) == 0:
            direction = -direction
        cursor = max(0, min(n - 1, cursor + direction * rng.randint(1, 5)))

    return tuple(depths), tuple(requests)

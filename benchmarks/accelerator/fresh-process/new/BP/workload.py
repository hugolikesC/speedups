"""Fish passage between pools on a floodplain."""

from math import isqrt
from random import Random


def generate(seed, n, q):
    if type(n) is not int or type(q) is not int or n < 1 or q < 0:
        raise ValueError("Expected a positive pool count and a nonnegative request count")

    rng = Random(seed)
    width = isqrt((n + 1) // 2)
    spill_percent = rng.randrange(15, 46)
    links = [[] for _ in range(n)]
    for pool in range(n):
        downstream = pool + width
        if downstream < n and rng.randrange(10) < 9:
            links[pool].append(downstream)
            if rng.randrange(4) < 3:
                links[downstream].append(pool)

        across = pool + 1
        if across < n and across % width and rng.randrange(100) < spill_percent:
            links[pool].append(across)
            links[across].append(pool)

    receivers = rng.sample(range(n), (n + 31) // 32)
    requests = []
    for _ in range(q):
        source = rng.randrange(n)
        if rng.randrange(4):
            row, col = divmod(source, width)
            x = rng.randrange(max(0, col - 2), min(width, col + 3))
            # The last row may end before this column.
            last_row = (n - 1 - x) // width
            y = rng.randrange(max(0, row - 4), min(last_row, row + 4) + 1)
            target = y * width + x
        else:
            target = rng.choice(receivers)
        requests.append((source, target))
    return tuple(map(tuple, links)), tuple(requests)

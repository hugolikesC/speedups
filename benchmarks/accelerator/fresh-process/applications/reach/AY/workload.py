"""Build a recipe catalog and requests for ingredient reachability."""

from random import Random


def generate(seed, n, q):
    if not (1 <= n <= 8192 and 0 <= q <= 8192):
        raise ValueError("Expected 1 to 8192 vertices and 0 to 8192 requests")
    if n == 1:
        return ((),), ((0, 0),) * q

    rng = Random(seed)
    order = list(range(n))
    rng.shuffle(order)
    first_mix = max(1, n // 6)
    first_dish = max(1, n // 3)
    staples = min(3, first_mix)
    graph = [()] * n

    # Earlier mixes can be components of later mixes and finished dishes.
    for rank in range(first_mix, n):
        parts = []
        mix_limit = min(rank, first_dish)
        if mix_limit > first_mix:
            mix_count = rng.randrange(2) + int(rank >= first_dish)
            for _ in range(mix_count):
                parts.append(order[rng.randrange(first_mix, mix_limit)])

        # Repeated additions of an ingredient give parallel edges.
        for _ in range(rng.randrange(2, 5)):
            pool = staples if rng.randrange(4) == 0 else first_mix
            parts.append(order[rng.randrange(pool)])
        graph[order[rank]] = tuple(parts)

    requests = []
    for _ in range(q):
        source = order[rng.randrange(first_mix, n)]
        pool = staples if rng.randrange(5) else first_dish
        target = order[rng.randrange(pool)]
        requests.append((source, target))
    return tuple(graph), tuple(requests)

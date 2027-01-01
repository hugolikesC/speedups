"""Weighted grid sums with repeated or incompatible limits.

Equivalent limits can be reversed, scaled or strict on integer coordinates.
The cases distinguish an empty intersection from a surviving edge or point.
"""

from random import Random


def cases(seed):
    rng = Random(seed)
    scale = rng.randint(2, 7)
    charges = (
        "weight + x + 2 * y",
        "weight * (x - y) ** 2 + y + 1",
        "weight * (x + 1) * (y + 1) ** 2",
        f"weight * (x + {scale} * y) ** 3 + 1",
    )
    limits = (
        # Identical limits and complementary half planes.
        ("x + 2 * y <= k", "x + 2 * y <= k"),
        ("x + 2 * y <= k", "x + 2 * y > k"),
        ("x + y == k", "k == y + x", "2 * x + 2 * y == 2 * k"),
        ("3 * x - y < k", "y - 3 * x <= -k"),
        ("x - y == k", "y - x == -k - 1"),
        # Strict bounds can repeat an integer limit or leave no integer gap.
        ("x - 2 * y >= -k", "3 * x - 6 * y > -3 * k - 1", "x - 2 * y <= k + 1"),
        ("2 * x + 4 * y > 2 * k", "2 * x + 4 * y < 2 * k + 2"),
        ("2 * x - y >= k", "y <= 2 * x - k", "4 * x - 2 * y <= 2 * k"),
        # Flat limits with a stronger copy, a single row or no column.
        ("x <= k", "x < k", "k + 1 >= x"),
        ("k <= y", "y <= k", "y == k", "x + y >= k"),
        ("x < k", "x >= k", "y <= x"),
        # Move a diagonal across the corner (k, k) of the same square.
        ("x <= k", "y <= k", "x + y > 2 * k"),
        ("x <= k", "y <= k", "x + y >= 2 * k", "k >= x", "k >= y", "x + y <= 2 * k"),
        ("x <= k", "y <= k", "x + y >= 2 * k - 1", "2 * x <= 2 * k"),
    )
    edges = ((0, 17), (13, 0), (1, 1))
    for i, bounds in enumerate(limits):
        tiny = edges[i] if i < len(edges) else (rng.randint(6, 30), rng.randint(6, 30))
        sizes = (
            tiny,
            (rng.randint(31, 80), rng.randint(31, 80)),
            (rng.randint(10**12, 10**14), rng.randint(10**12, 10**14)),
            (10**15, rng.randint(10**14, 10**15)),
        )
        for j, (n, h) in enumerate(sizes):
            terms = list(bounds)
            rng.shuffle(terms)
            guard = " and ".join(terms)
            amount = charges[(i + j) % len(charges)]
            source = f"sum({amount} for x in range(n) for y in range(h) if {guard})"
            # Leave room for all scaled copies of k in the guard.
            stop = min(n, h, 10**14)
            k = rng.randrange(1, stop) if stop > 1 else 0
            yield source, {"n": n, "h": h, "weight": rng.randint(1, 24), "k": k}

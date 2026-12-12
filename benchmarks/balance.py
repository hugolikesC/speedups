"""Position and immediate predecessor balance for whole-call timing comparisons."""
from collections import Counter


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def blocked_orders(names, rng):
    """Two balanced rotations. Label and row order are randomized independently."""
    n = len(names)
    for _ in range(2):
        warm = list(names)
        rng.shuffle(warm)
        yield False, warm
    labels = list(names)
    rng.shuffle(labels)
    pattern = [0] + [((i + 1) // 2 if i % 2 else -i // 2) for i in range(1, n)]
    orders = [[labels[(i + delta) % n] for i in pattern] for delta in range(n)]
    orders += [row[::-1] for row in orders]
    rng.shuffle(orders)
    for row in orders:
        yield True, row


def check_balance(orders, names):
    n = len(names)
    require(len(orders) == 2 * n and all(set(o) == set(names) and len(o) == n
                                        for o in orders), "incomplete order")
    expected = Counter({m: 2 for m in names})
    for rank in zip(*orders):
        require(Counter(rank) == expected, "unbalanced position")
    counts = Counter((a, b) for o in orders for a, b in zip(o, o[1:]))
    require(counts == Counter({(a, b): 2 for a in names for b in names if a != b}),
            "unbalanced neighbors")

"""Exact walk cases for terminal pairs and fixed points."""


def _two_arms(latched, horizon):
    # State 2*d+s is d moves up arm s. Descending a level charges
    # 2+5*d on arm zero or 2-5*d on arm one.
    height = 1025
    nxt = (1, int(latched)) + tuple(range(2 * height))
    cost = (17, -16) + tuple(
        2 + sign * 5 * d for d in range(1, height + 1) for sign in (1, -1)
    )
    queries = tuple(
        (2 * d + side, steps)
        for d in (height, 8, 1)
        for steps in (d - 1, d, d + 1, d + 2, horizon - 1, horizon)
        for side in (1, 0)
    ) + ((0, 0), (1, horizon), (0, horizon), (2 * height, height + 1))
    answers = []
    for start, steps in queries:
        d, side = divmod(start, 2)
        count = min(d, steps)
        levels = count * (2 * d - count + 1) // 2
        total = 2 * count + (5 if side == 0 else -5) * levels
        extra = steps - count
        if extra == 0:
            end = start - 2 * count
        elif latched:
            # Only the first visit to zero can charge 17 instead of -16.
            end = 1
            total += -16 * extra + (33 if side == 0 else 0)
        else:
            # Each pair of steps on the swap contributes one.
            pairs, odd = divmod(extra, 2)
            end = side ^ odd
            total += pairs + odd * (17 if side == 0 else -16)
        answers.append((end, total))
    label = "arms-latched" if latched else "arms-swapping"
    return label, nxt, cost, queries, tuple(answers)


def cases():
    h = 10**15

    # A direct walk needs only five outgoing edges in this large graph.
    sparse = (
        "five-moves",
        (1, 0) + tuple(i & 1 for i in range(2, 5001)),
        tuple(7 * i - 31 for i in range(5001)),
        ((4999, 1), (11, 0), (5000, 1), (0, 1), (1, 1), (4999, 1)),
        ((1, 34962), (11, 0), (0, 34969), (1, -31), (0, -24), (1, 34962)),
    )

    cost = (-1000000, 0, 1000000, 17, -1)
    queries = ((2, h), (0, h), (2, 0), (1, h), (4, h - 1), (3, 1), (2, h))
    fixed = (
        "fixed-extremes", tuple(range(5)), cost, queries,
        tuple((i, k * cost[i]) for i, k in queries),
    )

    # Complete swaps cancel. An odd step charges the starting state.
    queries = tuple((i, k) for k in (h, 0, h - 1, 1, 2, 3, h - 1) for i in (1, 0))
    balanced = (
        "zero-gain-swap", (1, 0), (1000000, -1000000), queries,
        tuple((1 - i, -1000000 if i else 1000000) if k & 1 else (i, 0)
              for i, k in queries),
    )

    # Reflections give pair cost 750*2048-1700000, even at the fixed centre.
    queries = tuple(
        (i, k) for k in (0, 1, 2, h - 1, h)
        for i in (824, 1224, 1024, 0, 2048, 1, 1019)
    )
    mirror = (
        "mirror-bank",
        tuple(range(2048, -1, -1)),
        tuple(750 * i - 850000 for i in range(2049)),
        queries,
        tuple(
            (2048 - i if k & 1 else i, -164000 * (k // 2) + (k & 1) * (750 * i - 850000))
            for i, k in queries
        ),
    )

    # Descending odd charges telescope as differences of squares. Reaching
    # zero is free of the fixed charge until one more step is requested.
    length = 4097
    queries = tuple(
        (i, k) for i in (length, 1, 2048, length - 1)
        for k in (0, i - 1, i, i + 1, i + 2, h)
    ) + ((0, h), (length, length))
    descent = (
        "odd-descent",
        (0,) + tuple(range(length)),
        (-1000000,) + tuple(2 * i - 1 for i in range(1, length + 1)),
        queries,
        tuple(
            (max(i - k, 0), i**2 - max(i - k, 0)**2 - 1000000 * max(k - i, 0))
            for i, k in queries
        ),
    )

    # Ten leaves per hub. A leaf and its hub cancel before entry into
    # a swap where the two states carry the same positive charge.
    queries = tuple(
        (i, k) for k in (0, 1, 2, 3, h - 1, h) for i in (9, 10, 24, 29, 78)
    ) + ((9, 2), (10, h))
    answers = []
    for start, k in queries:
        group = (start - 9) % 7
        if k == 0:
            answers.append((start, 0))
        elif k == 1:
            answers.append((2 + group, 100 * (group + 1)))
        else:
            answers.append(((group + k) & 1, (k - 2) * 1000000))
    hubs = (
        "refund-hubs",
        (1, 0) + tuple(i & 1 for i in range(7)) + tuple(2 + i % 7 for i in range(70)),
        (1000000, 1000000) + tuple(-100 * (i + 1) for i in range(7))
        + tuple(100 * (1 + i % 7) for i in range(70)),
        queries,
        tuple(answers),
    )
    return sparse, fixed, balanced, mirror, descent, _two_arms(False, h), _two_arms(True, h), hubs

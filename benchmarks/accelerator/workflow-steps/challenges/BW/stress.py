"""Distinct starting positions on a single rotating workflow."""

from itertools import accumulate


def _ring(label, order, charges, requests):
    # Work in the planted order before exposing arbitrary state numbers.
    n = len(order)
    nxt = [0] * n
    cost = [0] * n
    for rank, state in enumerate(order):
        nxt[state] = order[(rank + 1) % n]
        cost[state] = charges[rank]

    prefix = tuple(accumulate(charges, initial=0))
    queries = []
    answers = []
    for rank, steps in requests:
        queries.append((order[rank], steps))
        # Subtract the cost before rank from the unrolled endpoint prefix.
        laps, end = divmod(rank + steps, n)
        total = laps * prefix[n] + prefix[end] - prefix[rank]
        answers.append((order[end], total))
    return label, tuple(nxt), tuple(cost), tuple(queries), tuple(answers)


def cases():
    huge = 10**15

    # Just nine charged steps across a ring of over four thousand states.
    n = 4099
    yield _ring(
        "few local moves",
        tuple(range(0, n, 2)) + tuple(range(1, n, 2)),
        tuple(3 * i - 7001 for i in range(n)),
        ((2049, 2), (0, 0), (n - 1, 1), (97, 2), (1, 1), (n - 2, 3), (2050, 0)),
    )

    # At ranks 9, 10 and 8, stop immediately before, on and after the wrap.
    yield _ring(
        "wrap neighbours",
        (4, 10, 0, 7, 2, 9, 1, 6, 8, 3, 5),
        (19, -2, 4, 0, 8, -13, 7, 2, -3, 5, -31),
        ((0, 14), (9, 1), (10, 1), (8, 4), (2, 22), (5, 11),
         (6, 10), (4, 12), (3, 0), (1, 20), (7, 23)),
    )

    # Every start returns to itself. The cost is far beyond signed 64 bits.
    yield _ring(
        "full turns for all",
        tuple((7 + 13 * i) % 64 for i in range(64)),
        tuple(1000000 - 9 * i for i in range(64)),
        tuple(((11 * i + 6) % 64, huge) for i in range(64)),
    )

    # A full lap contributes nothing, but the unpaid remainder can be large.
    n = 101
    base = (huge // n - 1) * n
    credits = tuple(1000000 - 17 * i for i in range(50))
    yield _ring(
        "balanced lap",
        tuple((53 + 19 * i) % n for i in range(n)),
        credits + (0,) + tuple(-x for x in reversed(credits)),
        ((50, base), (1, base - 1), (99, base + 2), (100, 1), (83, huge),
         (24, base + 76), (88, 0), (0, base + 50), (51, base + 50)),
    )

    # Rank r travels huge-r positions, so all answers end on the same
    # state. Their charges differ by the cost of their omitted prefixes.
    n = 257
    yield _ring(
        "common destination",
        tuple((13 + 73 * i) % n for i in range(n)),
        tuple(-1000000 + 7 * i for i in range(n)),
        tuple((i, huge - i) for i in range(0, 256, 4)),
    )

    # Mix lengths around one period with long walks ending near their starts.
    n = 6000
    base = huge // n * n
    lengths = (0, 1, 2, 3, 63, 64, 65, n - 1, n, n + 1, huge)
    lengths += tuple(base - n * i * i + (i if i % 2 else -i) for i in range(11, 64))
    yield _ring(
        "long mixed rotation",
        tuple((479 + 1099 * i) % n for i in range(n)),
        tuple((i - 3000) * 317 for i in range(n)),
        tuple(((91 + 811 * i) % n, length) for i, length in enumerate(lengths)),
    )

    yield _ring(
        "opposite parity",
        (1, 0),
        (-1000000, 999999),
        ((0, huge - 1), (1, huge)),
    )

    # Two large charges straddle the wrap. A third charge leaves a unit
    # balance. The selected cut points include and exclude each marker.
    n = 89
    base = (huge // n - 1) * n
    pulses = [0] * n
    pulses[0], pulses[44], pulses[-1] = 1000000, 1, -1000000
    cuts = (88, 0, 1, 44, 45)
    yield _ring(
        "sparse markers",
        tuple((26 + 31 * i) % n for i in range(n)),
        tuple(pulses),
        tuple((r, base + (cuts[r % 5] - r) % n) for r in range(0, n, 2)),
    )

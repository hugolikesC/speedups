"""Exact controls for simultaneous affine updates and partial periods."""


def _add_row(d, target, source, factor):
    # Column d represents the constant one.
    return tuple(
        int(j == target) + (factor if j == source else 0)
        for j in range(d + 1)
    )


def _digit_step(level, factor):
    return tuple(
        _add_row(4, i, level - 1, factor if i == level else 0)
        for i in range(4)
    )


def _lane_step(level, direction):
    # Level zero seeds both lanes. Later levels have opposite multipliers.
    def row(i):
        if i % 8 != level:
            return _add_row(16, i, 16, 0)
        if level == 0:
            return _add_row(16, i, 16, direction)
        base = 1_000_000 if i < 8 else -1_000_000
        return _add_row(16, i, i - 1, direction * base)

    return tuple(row(i) for i in range(16))


def cases():
    limit = 10**15
    turn = (
        ((0, 1, 5), (-1, 0, 12)),
        ((0, -1, 12), (1, 0, -5)),
    )
    # The third step undoes the first two together, in reverse order.
    undo = (
        ((1, 2, 7), (0, 1, 0)),
        ((1, 0, 0), (-3, 1, 4)),
        ((-5, -2, 1), (3, 1, -4)),
    )
    digits = (
        tuple(_digit_step(i, 1_000_000) for i in (1, 2, 3))
        + tuple(_digit_step(i, -1_000_000) for i in (3, 2, 1))
    )
    debit = (
        ((0, 1, 0), (1, 0, -10_000)),
        ((0, 1, -10_000), (1, 0, 0)),
    )
    lanes = (
        tuple(_lane_step(i, 1) for i in range(8))
        + tuple(_lane_step(i, -1) for i in range(7, -1, -1))
    )
    initial = (0, 1, 1, 1, 1, 1, 1, 1) * 2
    midway = tuple(
        (base**power - 1) // (base - 1)
        for base in (1_000_000, -1_000_000)
        for power in range(1, 9)
    )

    falling = (((1, 1, 0), (0, 1, -5)),)
    distance = -101 + 7 * limit - 5 * (limit * (limit - 1) // 2)

    swapped = (
        ((0, 1, 1, 0), (1, 1, 0, 0), (0, 0, 1, 2)),
        ((0, 1, 0, 0), (1, 0, 0, 0), (0, 0, 1, 0)),
    )
    ticks = limit - 5
    k = (ticks + 1) // 2
    pairs = k * (k - 1) // 2
    triples = k * (k - 1) * (k - 2) // 6
    amount = 11 - 7 * k + 3 * pairs + 2 * triples
    rate = -7 + 3 * k + 2 * pairs
    return (
        ("roundtrip", (17, -23), turn, 2, (17, -23)),
        ("reordered", (4, -3), undo, 5, (5, -14)),
        (
            "upperedge", (9, 223_372, 36_854, 775_807), digits, limit - 1,
            (9, 9_223_372, 9_223_372_036_854, 2**63 - 1),
        ),
        (
            "loweredge", (-5808, 13), debit, 922_337_203_685_477,
            (13, -(2**63)),
        ),
        ("widecycle", initial, lanes, limit, initial),
        ("widepartial", initial, lanes, limit - 8, midway),
        ("falling", (-101, 7), falling, limit, (distance, 7 - 5 * limit)),
        ("swappedtotals", (11, -7, 3), swapped, ticks, (rate, amount, 3 + 2 * k)),
    )

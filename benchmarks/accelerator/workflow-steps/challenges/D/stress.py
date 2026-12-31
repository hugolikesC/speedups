"""Boundary walks near fixed points, merging tails and free transitions."""

HUGE = 10**15
UNIT = 1_000_000


def _silent_weave():
    # Alternate between low and high labels. Even a long, cost-free walk
    # must reach the right label before it settles at the middle state.
    order = tuple(v for i in range(2048) for v in (i, 4095 - i))
    nxt = [0] * len(order)
    for u, v in zip(order, order[1:]):
        nxt[u] = v
    nxt[order[-1]] = order[-1]
    queries, expected = [], []
    for pos in (0, 100, 2047, 4094, 4095):
        for k in (0, 1, 2, 6, 7, 63, 511, 4094, 4095, 4096, HUGE - 1, HUGE):
            queries.append((order[pos], k))
            expected.append((order[min(pos + k, 4095)], 0))
    return "silent-weave", tuple(nxt), (0,) * len(order), tuple(queries), tuple(expected)


def _refunded_deposit():
    # The deposit is outstanding strictly between entry and arrival.
    end = 4097
    nxt = tuple(range(1, end + 1)) + (end,)
    cost = (UNIT,) + (0,) * (end - 2) + (-UNIT, 0)

    def balance(i):
        return UNIT if 0 < i < end else 0

    queries, expected = [], []
    for start in (0, 1, end - 2, end - 1, end, 0):
        d = end - start
        for k in (0, max(0, d - 1), d, d + 1, 1, 2, HUGE - 1, HUGE):
            target = min(end, start + k)
            queries.append((start, k))
            expected.append((target, balance(target) - balance(start)))
    return "refunded-deposit", nxt, cost, tuple(queries), tuple(expected)


def _interleaved_trees():
    # Parity identifies the tree. Halving the rank preserves that tree.
    # Successive differences of signed squares telescope down each path.
    nxt, cost, queries, expected = [], [], [], []
    for i in range(1024):
        parent = i // 2
        for bank, sign in enumerate((1, -1)):
            nxt.append(2 * parent + bank)
            cost.append(sign * (i * i - parent * parent))
    for i in (1023, 1022, 513, 512, 43, 1):
        d = i.bit_length()
        for k in (0, 1, d - 1, d, HUGE):
            rank = i >> min(k, d)
            for bank, sign in enumerate((1, -1)):
                queries.append((2 * i + bank, k))
                expected.append((2 * rank + bank, sign * (i * i - rank * rank)))
    return "interleaved-trees", tuple(nxt), tuple(cost), tuple(queries), tuple(expected)


def _lookalike_cycles():
    # The same two charges precede a free fixed point and a three-cycle.
    # The latter costs zero per lap but its first two steps cost -UNIT.
    nxt = (1, 2, 2, 4, 5, 6, 7, 5)
    cost = (19, -19, 0, 19, -19, 0, -UNIT, UNIT)
    queries, expected = [], []
    for k in (0, 1, 2, 3, 4, 5, 6, HUGE - 2, HUGE - 1, HUGE):
        queries.extend(((0, k), (3, k)))
        expected.append((min(k, 2), 19 if k == 1 else 0))
        if k < 2:
            expected.append((3 + k, 19 * k))
        else:
            phase = (k - 2) % 3
            expected.append((5 + phase, -UNIT if phase == 2 else 0))
    return "lookalike-cycles", nxt, cost, tuple(queries), tuple(expected)


def _sink_charges():
    # Three identical silent tails reach sinks with different charges.
    # Landing on a sink is free. Only subsequent departures incur its cost.
    length = 19
    nxt, cost, queries, expected = [], [], [], []
    for rate in (-UNIT, 0, UNIT):
        base = len(nxt)
        stop = base + length
        nxt.extend(range(base + 1, stop + 1))
        nxt.append(stop)
        cost.extend((0,) * length + (rate,))
        for start in (base, base + 5, stop):
            d = stop - start
            for k in (0, max(d - 1, 0), d, d + 1, HUGE):
                queries.append((start, k))
                expected.append((min(start + k, stop), max(0, k - d) * rate))
    return "sink-charges", tuple(nxt), tuple(cost), tuple(queries), tuple(expected)


def cases():
    idle = (
        "idle", (0,), (0,),
        ((0, 0), (0, HUGE), (0, 1), (0, HUGE)),
        ((0, 0),) * 4,
    )
    # Four literal steps suffice. The other 5,997 states form a separate ring.
    local = (
        "four-steps", (0, 0, 1) + tuple(range(4, 6000)) + (3,),
        (0, -7, 0) + (1,) * 5997,
        ((2, 1), (2, 2), (2, 1)),
        ((1, 0), (0, -7), (1, 0)),
    )
    # From 3 the partial totals are 9, 9, 0, 23. From 5 the same
    # continuation begins with -8, so it settles at 6 instead.
    fork = (
        "shared-suffix", (4, 1, 0, 2, 1, 2), (-9, 0, 0, 9, 23, -8),
        ((3, 0), (3, 1), (3, 2), (5, HUGE), (3, 3), (3, 4), (0, HUGE),
         (3, HUGE), (5, 3), (1, HUGE), (3, 3)),
        ((3, 0), (2, 9), (0, 9), (1, 6), (4, 0), (1, 23), (1, 14),
         (1, 23), (4, -17), (1, 0), (4, 0)),
    )
    return (idle, local, fork, _silent_weave(), _refunded_deposit(),
            _interleaved_trees(), _lookalike_cycles(), _sink_charges())

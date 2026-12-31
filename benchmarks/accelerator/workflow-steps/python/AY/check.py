"""Literal short walks and independent exact answers at long horizons."""

import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import _forest, solve


def literal(nxt, cost, queries):
    out = []
    for start, steps in queries:
        x = start
        total = 0
        for _ in range(steps):
            total += cost[x]
            x = nxt[x]
        out.append((x, total))
    return tuple(out)


def compare(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    got = solve(nxt, cost, queries)
    assert type(got) is tuple and len(got) == len(queries) == len(expected)
    for q, row, want in zip(queries, got, expected):
        assert type(row) is tuple and len(row) == 2
        assert type(row[0]) is int and type(row[1]) is int
        assert row == want, (nxt, cost, q, row, want)


def check_exposure(nxt, queries):
    # Verify the internal forest against a literal set of used edges,
    # including cut edges. Restrict this diagnostic to small horizons.
    needed = set()
    waiting = {}
    for i, (x, steps) in enumerate(queries):
        if not steps:
            continue
        if x not in waiting or steps > queries[waiting[x]][1]:
            waiting[x] = i
        for _ in range(steps):
            needed.add(x)
            x = nxt[x]
    child = [-1] * len(nxt)
    sibling = [-1] * len(nxt)
    cuts, ends = _forest(nxt, queries, waiting, child, sibling)
    exposed = set(cuts)
    assert len(exposed) == len(cuts)
    for target, x in enumerate(child):
        while x >= 0:
            assert x not in exposed and nxt[x] == target
            exposed.add(x)
            x = sibling[x]
    assert exposed == needed
    assert len(ends) == len(set(ends))
    assert set(ends) == {nxt[x] for x in needed} - needed


def random_small():
    rng = Random(321074)
    for _ in range(640):
        n = rng.randint(1, 64)
        shape = rng.randrange(7)
        if shape == 0:
            nxt = tuple(rng.randrange(n) for _ in range(n))
        elif shape == 1:
            nxt = tuple(rng.randrange(i + 1) for i in range(n))
        elif shape == 2:
            nxt = tuple(range(1, n)) + (rng.randrange(n),)
        elif shape == 3:
            nxt = tuple(rng.sample(range(n), n))
        elif shape == 4:
            nxt = tuple(i // 2 for i in range(n))
        elif shape == 5:
            nxt = tuple(rng.randrange(min(4, n)) for _ in range(n))
        else:
            nxt = tuple((i + 1) % n for i in range(n))
        cost = tuple(rng.choice((-1000000, 1000000, 0, rng.randint(-44, 44))) for _ in range(n))
        count = rng.randint(0, 27)
        horizon = rng.choice((6, 10, n - 1, n, 4 * n + 3))
        pool = rng.choice((1, min(n, 2), n, n))
        queries = tuple((rng.randrange(pool), rng.randint(0, horizon)) for _ in range(count))
        compare(nxt, cost, queries + queries[::4])
        check_exposure(nxt, queries)


def all_four_states():
    cost = (-1000000, 999999, -23, 47)
    batch = tuple((x, k) for x in (2, 0, 3, 1) for k in (7, 0, 19, 12, 7, 2))
    for nxt in product(range(4), repeat=4):
        compare(nxt, cost, batch)
        check_exposure(nxt, batch)
        check_exposure(nxt, ((2, 1), (3, 2), (0, 3)))


def boundaries():
    compare((0,), (-1,), ())
    compare((1, 0), (8, -13), tuple((s, k) for s in range(2) for k in range(14)))
    # Short requests collectively expose an entire cycle. Several walks
    # encounter endpoints left open by earlier requests.
    nxt = tuple(range(1, 49)) + (0,)
    cost = tuple(i * i - 35 for i in range(49))
    queries = ((0, 9), (19, 10), (5, 11), (28, 17), (15, 13),
               (45, 11), (37, 10), (13, 12), (0, 7), (45, 11))
    compare(nxt, cost, queries)
    compare(nxt, cost, queries[::-1])
    check_exposure(nxt, queries)
    check_exposure(nxt, queries[::-1])
    # Multiple merges into an endpoint, followed by an extension through
    # an existing segment. No walk reaches the terminal self-loop.
    nxt = tuple(range(1, 70)) + (69,) + (3, 6, 12, 19)
    cost = tuple(3 - i for i in range(len(nxt)))
    queries = ((0, 9), (70, 7), (71, 9), (24, 7), (72, 14), (73, 19),
               (14, 20), (2, 30), (20, 21), (70, 22))
    compare(nxt, cost, queries)
    check_exposure(nxt, queries)
    # Few requests touch only a small fraction of the graph.
    nxt = tuple(range(1, 1024)) + (0,)
    cost = tuple(-i for i in range(1024))
    compare(nxt, cost, ((0, 7), (1, 8), (503, 21), (1019, 27), (0, 13)))
    # One short group finishes before an incomplete orbit runs out of
    # budget. The remaining walks must share the forest, in original order.
    compare(nxt, cost, ((0, 10), (15, 71), (939, 340), (1001, 100), (939, 7)))
    # Several short cycles sit among many unused states.
    nxt = (1, 2, 0, 4, 5, 3, 7, 8, 6) + nxt[9:]
    compare(nxt, cost, ((0, 4096), (2, 1301), (3, 2048), (8, 2110), (8, 14)))


def huge_disconnected():
    h = 10**15
    nxt = (1, 2, 3, 0, 4, 6, 5)
    cost = (1000000, 999999, -5, 2, -1000000, 1000000, -1000000)
    queries = tuple((i, h) for i in range(7)) + ((5, h - 1), (2, h), (6, 0))
    total = (h // 4) * 1999996
    expected = tuple((i, total) for i in range(4)) + (
        (4, -1000000 * h), (5, 0), (6, 0), (6, 1000000), (2, total), (6, 0)
    )
    compare(nxt, cost, queries, expected)


def huge_tail():
    h = 10**15
    tail = 3001
    nxt = tuple(range(1, tail + 3)) + (tail,)
    cost = tuple(2 * i + 1 for i in range(tail)) + (-12, 35, -7)

    def answer(start, steps):
        # Odd increments telescope to a difference of squares. The
        # periodic section adds 16 per three steps, with signed remainders.
        used = min(steps, max(tail - start, 0))
        x = start + used
        total = x * x - start * start
        if used == steps:
            return x, total
        offset = x - tail
        laps, rem = divmod(offset + steps - used, 3)
        prefix = (0, -12, 23)
        return tail + rem, total + 16 * laps + prefix[rem] - prefix[offset]

    one = ((0, 8), (0, tail), (0, tail - 1), (0, h), (0, h), (0, 0), (0, tail + 2))
    more = ((4, h - 1), (tail, 7), (tail + 2, h), (tail - 7, 7),
            (tail - 3, tail + 2), (399, h - 5), (827, 300), (1, h))
    for requests in (one, one + more[:1], one + more, more[::-1] + one):
        compare(nxt, cost, requests, tuple(answer(*q) for q in requests))


def huge_tree():
    h = 10**15
    nxt = tuple(i // 2 for i in range(2048))
    cost = (-1000000,) + tuple(i - i // 2 for i in range(1, 2048))
    requests = []
    expected = []
    for x in range(0, len(nxt), 31):
        depth = x.bit_length()
        for steps in (h, 0, 7, depth, depth + 1, h - x):
            used = min(steps, depth)
            target = x >> used
            # Every non-root step pays the decrease in the state number.
            expected.append((target, x - target - (steps - used) * 1000000))
            requests.append((x, steps))
    compare(nxt, cost, tuple(requests), tuple(expected))


def huge_cycles():
    h = 10**15
    nxt, cost, queries, expected = [], [], [], []
    for length in (3, 5, 7, 8, 9, 11, 19):
        start = len(nxt)
        for offset in range(length):
            x = start + offset
            y = start + (offset + 1) % length
            nxt.append(y)
            cost.append(29 + x * x - y * y)
            for steps in (h, h - 7, length, length + 2, 1):
                target = start + (offset + steps) % length
                queries.append((x, steps))
                expected.append((target, 29 * steps + x * x - target * target))
    compare(tuple(nxt), tuple(cost), tuple(queries), tuple(expected))


if __name__ == "__main__":
    random_small()
    all_four_states()
    boundaries()
    huge_disconnected()
    huge_tail()
    huge_tree()
    huge_cycles()

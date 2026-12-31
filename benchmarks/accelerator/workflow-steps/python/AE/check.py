"""Small direct comparisons and analytic checks of very long walks."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


HUGE = 10**15


def literal(nxt, cost, queries):
    rows = []
    for x, steps in queries:
        value = 0
        for _ in range(steps):
            value += cost[x]
            x = nxt[x]
        rows.append((x, value))
    return tuple(rows)


def verify(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(expected)
    for i, pair in enumerate(actual):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is type(pair[1]) is int
        assert pair == expected[i], (i, queries[i], pair, expected[i])


def random_checks():
    rng = Random(893450)
    for trial in range(480):
        n = rng.randrange(1, 65)
        shape = trial % 6
        if shape == 0:
            nxt = tuple(rng.randrange(n) for _ in range(n))
        elif shape == 1:
            nxt = tuple(rng.randrange(i + 1) for i in range(n))
        elif shape == 2:
            nxt = tuple(rng.sample(range(n), n))
        elif shape == 3:
            nxt = tuple(max(0, i - 1) for i in range(n))
        elif shape == 4:
            nxt = tuple((i + 1) % n for i in range(n))
        else:
            nxt = tuple(rng.randrange(min(4, n)) for _ in range(n))
        cost = tuple(rng.choice((0, -1000000, 1000000, rng.randrange(-99, 100)))
                     for _ in range(n))
        queries = tuple((rng.randrange(n), rng.choice((0, 1, 6, 7, rng.randrange(3*n+1))))
                        for _ in range(rng.randrange(36)))
        verify(nxt, cost, queries + queries[:2])


def merging_checks():
    # Seed the cycle first. Every later chain starts at a different entry.
    # Reversing discovery order varies the number of crossed runs.
    links = list(range(1, 11)) + [0]
    for entry in (0, 4, 10):
        links.append(entry)
        for _ in range(21):
            links.append(len(links) - 1)
    links.extend((24, 26, 62, 75, 76))
    nxt = tuple(links)
    cost = tuple((i % 5 - 2) * 301 for i in range(len(nxt)))
    probes = tuple((i, k) for i in (32, 54, 76, 77, 78, 79, 80, 81)
                   for k in range(40))
    for order in (range(len(nxt)), reversed(range(len(nxt)))):
        verify(nxt, cost, tuple((i, 41) for i in order) + probes + probes[:45])

    # A narrow batch either fits its prefix budget or exhausts it.
    ring = tuple(range(1, 1024)) + (0,)
    weights = tuple(range(-512, 512))
    for length in (0, 1, 63, 64, 65, 1100):
        verify(ring, weights, ((997, length), (997, length // 2), (997, length)))
        verify(ring, weights, ((997, length), (753, 1), (997, length)))


def doubling_checks():
    # The independent oracle squares the transition, retaining a single
    # power at a time. It never locates a cycle or computes a prefix.
    rng = Random(194104)
    for trial in range(48):
        n = rng.randrange(4, 49)
        nxt = tuple(rng.randrange(n) for _ in range(n))
        cost = tuple(rng.randint(-1000000, 1000000) for _ in range(n))
        queries = tuple((i, rng.randrange(HUGE + 1)) for i in range(n))
        queries += ((n - 1, HUGE), (0, HUGE), queries[0])
        states = [x for x, _ in queries]
        totals = [0] * len(states)
        targets, amounts = nxt, cost
        for bit in range(HUGE.bit_length()):
            for q, (_, k) in enumerate(queries):
                if k & (1 << bit):
                    x = states[q]
                    states[q] = targets[x]
                    totals[q] += amounts[x]
            amounts = tuple(value + amounts[x] for value, x in zip(amounts, targets))
            targets = tuple(targets[x] for x in targets)
        verify(nxt, cost, queries, tuple(zip(states, totals)))


def analytic_checks():
    verify((0,), (-1000000,), ())
    verify((0,), (-1000000,), ((0, HUGE), (0, 0)),
           ((0, -1000000 * HUGE), (0, 0)))

    # Sparse cycles with both a zero lap and a positive lap.
    nxt = (1, 0, 3, 4, 2) + tuple(range(5, 512))
    cost = (-87, 87, 1000000, 1000000, 1000000) + (0,) * 507
    verify(nxt, cost, ((1, HUGE), (1, HUGE - 1), (4, HUGE), (2, HUGE), (1, HUGE)),
           ((1, 0), (0, 87), (2, HUGE * 1000000), (3, HUGE * 1000000), (1, 0)))

    # Discover the 4099-step tail one vertex at a time, forcing an
    # iterative reverse walk for requests ending several runs upstream.
    tail = 4099
    nxt = (0,) + tuple(range(tail))
    cost = (-1000000,) + tuple(3 * i - 500 for i in range(1, tail + 1))
    queries = tuple((i, HUGE) for i in range(1, tail + 1))
    queries += tuple((tail, k) for k in (0, 7, 8, 2001, tail - 1, tail, tail + 1, 7))
    queries += ((tail - 43, 157), (tail - 43, 112), (tail, HUGE))

    def partial(x):
        return 3 * x * (x + 1) // 2 - 500 * x

    def result(x, k):
        y = max(x - k, 0)
        return y, partial(x) - partial(y) - 1000000 * max(k - x, 0)

    verify(nxt, cost, queries, tuple(result(x, k) for x, k in queries))

    # The tail enters at the last state of a 5-cycle. Edge costs on
    # the cycle are potential differences plus a fixed charge per step.
    cycle = (4, -7, 9, 1, 61)
    nxt = (1, 2, 3, 4, 0) + tuple(range(4, 80))
    cost = tuple(13 + cycle[(i + 1) % 5] - cycle[i] for i in range(5)) + (-19,) * 76
    queries = ((0, HUGE), (15, HUGE), (42, HUGE), (80, HUGE), (80, 75), (80, 76))
    expected = []
    for x, k in queries:
        before = max(x - 4, 0)
        entry = min(x, 4)
        if k < before:
            expected.append((x - k, -19 * k))
        else:
            after = k - before
            y = (entry + after) % 5
            expected.append((y, -19 * before + 13 * after + cycle[y] - cycle[entry]))
    verify(nxt, cost, queries, tuple(expected))


if __name__ == "__main__":
    random_checks()
    merging_checks()
    doubling_checks()
    analytic_checks()
    print("Passed 480 literal and 48 doubling comparisons, merge and prefix cases, and four analytic families.")

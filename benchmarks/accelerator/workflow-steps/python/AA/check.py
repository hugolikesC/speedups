"""Independent literal and analytic checks for weighted walks."""

import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


HUGE = 10**15


def literal(nxt, cost, queries):
    result = []
    for vertex, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[vertex]
            vertex = nxt[vertex]
        result.append((vertex, total))
    return tuple(result)


def check(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries)
    for i, pair in enumerate(actual):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        assert pair == expected[i], (len(nxt), i, queries[i], pair, expected[i])


def small_graphs():
    check((0,), (-1,), ())
    check((1, 2, 0), (4, -9, 6), ((1, 0), (1, 1), (2, 11), (2, 11)),
          ((1, 0), (2, -9), (1, 13), (1, 13)))
    for n in range(1, 5):
        cost = (1000000, -1000000, 0, -3)[:n]
        queries = tuple((s, k) for s in range(n) for k in (9, 0, 1, 8, 10, 17, 22))
        for nxt in product(range(n), repeat=n):
            check(nxt, cost, queries)

    rng = Random(28475)
    for trial in range(480):
        n = rng.randrange(1, 40)
        if trial % 4 == 0:
            nxt = tuple(rng.sample(range(n), n))
        elif trial % 4 == 1:
            nxt = tuple(rng.randrange(x + 1) for x in range(n))
        elif trial % 4 == 2:
            nxt = tuple(range(1, n)) + (rng.randrange(n),)
        else:
            nxt = tuple(rng.randrange(n) for _ in range(n))
        cost = tuple(rng.randint(-1000000, 1000000) for _ in range(n))
        queries = tuple((rng.randrange(n), rng.randrange(90))
                        for _ in range(rng.randrange(1, 25)))
        if trial % 3:
            queries += (queries[0], (queries[-1][0], 0))
        check(nxt, cost, queries)


def tail_and_cycle():
    length = 4103
    ring = (1000000, 9, -1000000, -23, 7)
    nxt = tuple(range(1, length + len(ring))) + (length,)
    cost = tuple(2 * x - 4096 for x in range(length)) + ring

    def expected(start, steps):
        # Sum the arithmetic progression before wrapping the five costs.
        take = min(steps, max(0, length - start))
        value = take * (2 * start + take - 1 - 4096)
        if steps == take:
            return start + take, value
        offset = start + take - length
        turns, extra = divmod(steps - take, len(ring))
        value += turns * sum(ring) + sum((ring + ring)[offset:offset + extra])
        return length + (offset + extra) % len(ring), value

    tests = tuple((s, k) for s in (0, 2, 17, length - 1, length, length + 4)
                  for k in (HUGE, 0, 9, 1024, length - 1, length, length + 1,
                            length + 4, length + 5, HUGE - 1, HUGE))
    mixed = ((length + 1, HUGE), (0, HUGE))
    # From zero the omitted edge follows depth n-1. Exercise retaining
    # exactly one ancestor, zero ancestors and an interior prefix.
    edge = len(nxt) - 1
    boundary = ((0, edge), (0, edge + 1), (0, HUGE))
    interior = ((0, edge - 17), (0, edge - 1), (1, edge))
    for queries in (tests, tests[::-1], mixed, mixed[::-1], ((0, HUGE),),
                    ((0, length),), ((length, HUGE),), ((0, 129),),
                    boundary, boundary[1:], interior):
        check(nxt, cost, queries, tuple(expected(*q) for q in queries))


def disjoint_cycles():
    nxt, cost, requests, expected = [], [], [], []
    for ring in ((-1000000,), (7, -7), (-9, 0, 2), (1000000,) * 7, tuple(range(-9, 10))):
        base = len(nxt)
        count = len(ring)
        nxt.extend(range(base + 1, base + count))
        nxt.append(base)
        cost.extend(ring)
        for s in reversed(range(count)):
            rotated = ring[s:] + ring[:s]
            for k in (HUGE, HUGE - 7, 0, 8, 9, 21):
                laps, rem = divmod(k, count)
                requests.append((base + s, k))
                expected.append((base + (s + rem) % count, laps * sum(ring) + sum(rotated[:rem])))
    check(tuple(nxt), tuple(cost), tuple(requests), tuple(expected))


def branching_tree():
    # Parent steps remove the last binary digit of x+1 down to 1.
    # Potential differences telescope. The root continues to charge -37.
    nxt = (0,) + tuple((x - 1) // 2 for x in range(1, 8191))
    cost = tuple(17 * (x - parent) - 37 for x, parent in enumerate(nxt))
    queries = tuple((x, k) for x in range(8190, 4094, -31)
                    for k in (HUGE, 9, 10, 11, 12, 13, 0, HUGE - 1))
    expected = []
    for x, k in queries:
        end = 0 if k >= 12 else ((x + 1) >> k) - 1
        expected.append((end, 17 * (x - end) - 37 * k))
    check(nxt, cost, queries, tuple(expected))
    # An all-long batch still has to preserve pending sibling charges.
    check(nxt, cost, queries[::8], tuple(expected[::8]))


def mixed_horizons():
    # Compose one jump length at a time on tiny graphs only. This oracle
    # requires no cycle detection, discovery order or ancestry information.
    rng = Random(71005)
    for _ in range(32):
        n = rng.randrange(8, 35)
        nxt = tuple(rng.randrange(n) for _ in range(n))
        cost = tuple(rng.randint(-1000000, 1000000) for _ in range(n))
        queries = tuple((s, rng.randint(0, HUGE)) for s in range(n))
        expected = [(s, 0) for s, _ in queries]
        jump, charge = nxt, cost
        for bit in range(HUGE.bit_length()):
            for i, (_, steps) in enumerate(queries):
                if steps & (1 << bit):
                    x, subtotal = expected[i]
                    expected[i] = (jump[x], subtotal + charge[x])
            charge = tuple(charge[x] + charge[jump[x]] for x in range(n))
            jump = tuple(jump[jump[x]] for x in range(n))
        check(nxt, cost, queries, tuple(expected))
        check(nxt, cost, queries[:1], tuple(expected[:1]))


if __name__ == "__main__":
    small_graphs()
    tail_and_cycle()
    disjoint_cycles()
    branching_tree()
    mixed_horizons()
    print("Checked maps up to four states, 480 literal and 32 long random graphs, and three analytic families.")

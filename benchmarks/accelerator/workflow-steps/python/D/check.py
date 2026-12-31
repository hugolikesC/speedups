"""Differential tests and closed-form checks of long deterministic walks."""

import sys
from itertools import product
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


HUGE = 10**15


def literal(nxt, cost, queries):
    result = []
    for state, steps in queries:
        charge = 0
        for _ in range(steps):
            charge += cost[state]
            state = nxt[state]
        result.append((state, charge))
    return tuple(result)


def verify(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    observed = solve(nxt, cost, queries)
    assert type(observed) is tuple and len(observed) == len(queries)
    for query, answer, reference in zip(queries, observed, expected):
        assert type(answer) is tuple and len(answer) == 2
        assert type(answer[0]) is type(answer[1]) is int
        assert answer == reference, (query, answer, reference)
    assert observed == expected


def small():
    for n in range(1, 5):
        cost = (1_000_000, -1_000_000, 7, -31)[:n]
        queries = tuple(product(range(n), (0, 1, 6, 7, 8, 9, 12, 17)))
        for nxt in product(range(n), repeat=n):
            verify(nxt, cost, queries)

    rng = Random(45031)
    for trial in range(480):
        n = rng.randrange(1, 41)
        nxt = tuple(rng.randrange(n) for _ in range(n))
        if trial % 4 == 1:
            nxt = tuple(rng.sample(range(n), n))
        elif trial % 4 == 2:
            nxt = tuple(rng.randrange(i + 1) for i in range(n))
        cost = tuple(rng.randint(-1_000_000, 1_000_000) for _ in range(n))
        queries = tuple((rng.randrange(n), rng.randrange(65))
                        for _ in range(rng.randrange(21)))
        if trial % 3 == 0:
            queries += queries[:3]
        verify(nxt, cost, queries)


def probe_boundary():
    # At 256 states and four requests the probe holds exactly 16 states.
    # A 16-cycle fits, a 17-cycle forces the forest, then the first query
    # must still have the same answer when repeated in the new mode.
    nxt = tuple(range(1, 16)) + (0,) + tuple(range(17, 33)) + (16,) + (0,) * 223
    cost = tuple(i - 128 for i in range(256))
    verify(nxt, cost, ((0, 95), (16, 83), (32, 48), (0, 95)))


def tail():
    # A tail of odd costs has prefix t^2. Beyond it, extend that prefix by
    # a three-charge pattern. Subtract the prefix at the requested start.
    length = 4097
    nxt = tuple(range(1, length + 3)) + (length,)
    cost = tuple(2 * i + 1 for i in range(length)) + (1_000_000, -666_667, 500_000)

    def potential(t):
        if t <= length:
            return t * t
        turns, r = divmod(t - length, 3)
        return length**2 + turns * 833_333 + (0, 1_000_000, 333_333)[r]

    def expected(start, steps):
        t = start + steps
        end = t if t < length else length + (t - length) % 3
        return end, potential(t) - potential(start)

    # Single probes, a partial success followed by fallback, then many
    # queries spanning both sides of the entry and of the cut edge.
    for requests in (
        ((0, HUGE),),
        ((length - 1, HUGE), (0, HUGE), (length, HUGE)),
        tuple((s, k) for s in range(0, length + 3, 61)
              for k in (0, 7, length - s, length + 1 - s, length + 2 - s,
                        length + 3 - s, HUGE - 1, HUGE) if k >= 0),
    ):
        verify(nxt, cost, requests, tuple(expected(*q) for q in requests))
    verify(nxt, cost, ((length - 8, 7), (length, 63), (0, 513)))


def merging_branches():
    # Every edge adds a constant plus the decrease in a squared potential.
    n = 511
    nxt = tuple((i + 1) // 2 - 1 if i else 0 for i in range(n))
    drift = -375_001
    cost = tuple(drift + (i + 1)**2 - (p + 1)**2 for i, p in enumerate(nxt))
    queries = []
    expected = []
    for start in reversed(range(n)):
        for steps in (7, HUGE, 8, HUGE):
            end = max(1, (start + 1) >> steps) - 1
            queries.append((start, steps))
            expected.append((end, drift * steps + (start + 1)**2 - (end + 1)**2))
    verify(nxt, cost, tuple(queries), tuple(expected))


def independent_cycles():
    nxt, cost, queries, expected = [], [], [], []
    for period in (1, 2, 3, 4, 5, 7, 11, 17, 31, 61):
        base = len(nxt)
        drift = (0, -900_000, 900_000)[period % 3]
        for i in range(period):
            following = (i + 1) % period
            nxt.append(base + following)
            cost.append(drift + i * i - following * following)
            for steps in (0, 1, period - 1, period, period + 1, HUGE):
                target = (i + steps) % period
                queries.append((base + i, steps))
                expected.append((base + target, steps * drift + i * i - target * target))
    verify(tuple(nxt), tuple(cost), tuple(queries), tuple(expected))


if __name__ == "__main__":
    verify((0,), (-1_000_000,), ())
    verify((0,), (-1_000_000,), ((0, HUGE), (0, 0)), ((0, -(10**21)), (0, 0)))
    small()
    probe_boundary()
    tail()
    merging_branches()
    independent_cycles()
    print("Passed 288 exhaustive graphs, 480 random instances and long-walk checks.")

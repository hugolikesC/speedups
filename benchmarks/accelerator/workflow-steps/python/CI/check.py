"""Compare path sharing with direct simulation and exact large-walk identities."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def literal(nxt, cost, queries):
    result = []
    for state, left in queries:
        value = 0
        while left:
            state, value = nxt[state], value + cost[state]
            left -= 1
        result.append((state, value))
    return tuple(result)


def verify(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries)
    for query, got, want in zip(queries, actual, expected):
        assert type(got) is tuple and len(got) == 2
        assert type(got[0]) is type(got[1]) is int
        assert got == want, (query, got, want)
    assert actual == expected


def tiny():
    for n in range(1, 4):
        cost = (-1000000, 0, 1000000)[:n]
        queries = tuple(product(range(n), range(13)))
        for nxt in product(range(n), repeat=n):
            verify(nxt, cost, queries)
            for x in range(n):
                verify(nxt, cost, ((x, 19),))

    rng = Random(804311)
    for trial in range(480):
        n = rng.randint(1, 38)
        mode = trial % 6
        if mode == 0:
            nxt = tuple(rng.randrange(n) for _ in range(n))
        elif mode == 1:
            nxt = tuple(rng.randrange(i + 1) for i in range(n))
        elif mode == 2:
            nxt = tuple((i + 1) % n for i in range(n))
        elif mode == 3:
            nxt = tuple(rng.randrange(min(n, 3)) for _ in range(n))
        elif mode == 4:
            nxt = tuple(range(1, n)) + (rng.randrange(n),)
        else:
            split = rng.randint(1, n)
            nxt = tuple(rng.randrange(split) if i < split else rng.randrange(split, n)
                        for i in range(n))
        cost = tuple(rng.randint(-1000000, 1000000) for _ in range(n))
        queries = tuple((rng.randrange(n), rng.randrange(3 * n + 14))
                        for _ in range(rng.randint(0, 25)))
        if trial % 5 == 0:
            queries += ((n - 1, 0), (0, 1), (n - 1, 6), (0, 2 * n + 1)) + queries[:2]
        verify(nxt, cost, queries)
        if queries:
            verify(nxt, cost, queries[-1:])


def huge():
    h = 10**15
    verify((0, 1), (1000000, -1000000), ((1, h), (0, 0), (0, h), (1, h)),
           ((1, -h * 1000000), (0, 0), (0, h * 1000000), (1, -h * 1000000)))

    # All rotations of this four-cycle lose two units per circuit.
    ring = (1, 2, 3, 0)
    weights = (1000000, -999999, 7, -10)
    loss = -2 * (h // 4)
    verify(ring, weights, ((3, h), (1, h - 1), (2, h), (2, h - 2)),
           ((3, loss), (0, loss - weights[0]), (2, loss), (0, loss - 1)))
    verify(ring, weights, ((0, h),), ((0, loss),))
    verify((1, 2, 3, 2), (-9, 15, 29, -29), ((0, h), (1, h), (2, h - 1)),
           ((2, 6), (3, 44), (3, 29)))

    # Different paths join the middle of a tail or different points on
    # the same zero-cost cycle. After nine steps, triples cost nothing.
    shared = (1, 2, 3, 4, 5, 3, 2, 1, 7, 4, 9, 10)
    signed = (100, 20, 9, -8, 29, -21, -37, 10, -11, 8, -12, 44)
    queries = tuple((x, h - d) for x in range(len(shared)) for d in range(3))
    reduced = tuple((x, 9 + (k - 9) % 3) for x, k in queries)
    expected = literal(shared, signed, reduced)
    verify(shared, signed, queries, expected)
    verify(shared, signed, queries[::-1], expected[::-1])

    # Odd edge costs telescope to differences of squares until state zero.
    top = 4097
    nxt = (0,) + tuple(range(top))
    cost = (-1000000,) + tuple(2 * i - 1 for i in range(1, top + 1))

    def answer(x, k):
        y = max(0, x - k)
        return y, x * x - y * y - max(0, k - x) * 1000000

    # Increasing starts create thousands of consecutive one-node joins.
    queries = tuple((i, h) for i in range(1, top + 1))
    queries += tuple((top, k) for k in range(top + 3))
    queries += ((top - 1, h - 23), (top, 0), (top, h))
    verify(nxt, cost, queries, tuple(answer(*q) for q in queries))
    verify(nxt, cost, ((top, h),), (answer(top, h),))

    # A sparse batch exercises the independent short walk and dictionary.
    sparse = ((111, 106), (900, h), (2400, 1800), (top, 3180), (2800, 2800),
              (top, 4098), (top, h), (top, 5))
    verify(nxt, cost, sparse, tuple(answer(*q) for q in sparse))
    verify(nxt, cost, sparse[::-1], tuple(answer(*q) for q in sparse[::-1]))

    # The first longer request can use the shared reserve. The following
    # requests exceed what remains, create an index and cross the earlier path.
    mixed = ((top, 0),) * 100 + ((top, 225), (300, 180), (510, 400), (top, h))
    verify(nxt, cost, mixed, tuple(answer(*q) for q in mixed))


if __name__ == "__main__":
    tiny()
    huge()

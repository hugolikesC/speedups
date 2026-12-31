"""Independent checks of destinations, signed costs and query order."""

from itertools import product
from pathlib import Path
from random import Random
import sys


sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def literal(nxt, cost, queries):
    answers = []
    for state, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[state]
            state = nxt[state]
        answers.append((state, total))
    return tuple(answers)


def verify(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries)
    for i, pair in enumerate(actual):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        assert pair == expected[i], (nxt[:20], queries[i], pair, expected[i])


def small():
    verify((0,), (-1,), ())
    verify((1, 2, 0), (5, -8, 4), ((2, 4), (1, 1), (2, 4), (0, 0)),
           ((0, 5), (2, -8), (0, 5), (0, 0)))
    # Exhaust all successor assignments on four labels.
    queries = tuple((s, k) for s in (3, 1, 2, 0) for k in (8, 0, 2, 6, 7, 13))
    for nxt in product(range(4), repeat=4):
        verify(nxt, (-9, 0, 3, 7), queries)

    rng = Random(450871)
    for _ in range(512):
        n = rng.randint(1, 40)
        mode = rng.randrange(6)
        if mode == 0:
            nxt = tuple(rng.sample(range(n), n))
        elif mode == 1:
            # A chain leading to a cycle of arbitrary size.
            nxt = tuple(range(1, n)) + (rng.randrange(n),)
        elif mode == 2:
            nxt = tuple(rng.randrange(i + 1) for i in range(n))
        elif mode == 3:
            # Two isolated components when both halves are nonempty.
            mid = n // 2
            nxt = tuple(rng.randrange(mid) if i < mid else rng.randrange(mid, n)
                        for i in range(n))
        elif mode == 4:
            nxt = (rng.randrange(n),) * n
        else:
            nxt = tuple(rng.randrange(n) for _ in range(n))
        cost = tuple(rng.choice((-1000000, 0, 1000000, rng.randint(-31, 31)))
                     for _ in range(n))
        batch = [(rng.randrange(n), rng.randrange(100)) for _ in range(rng.randrange(1, 17))]
        batch.extend(((rng.randrange(n), 0), batch[0], (rng.randrange(n), 1)))
        rng.shuffle(batch)
        verify(nxt, cost, tuple(batch))
        verify(nxt, cost, (batch[0],))


def long_tail():
    # Walking towards the terminal accumulates an arithmetic progression.
    # Nearest-first starts create more nested attachments than a recursive
    # graph walk could handle with the usual Python recursion limit.
    end = 2603
    nxt = tuple(range(1, end + 1)) + (end,)
    cost = tuple(3 * i - 4000 for i in range(end)) + (1000000,)
    huge = 10**15

    def answer(s, k):
        used = min(k, end - s)
        total = used * (3 * (2 * s + used - 1) - 8000) // 2
        return s + used, total + (k - used) * 1000000

    queries = tuple((s, huge) for s in range(end, -1, -1))
    queries += tuple((0, k) for k in (0, 1, 6, 7, 2493, end - 1, end, end + 1, huge))
    expected = tuple(answer(*q) for q in queries)
    verify(nxt, cost, queries, expected)
    verify(nxt, cost, queries[::-1], expected[::-1])
    verify(nxt, cost, ((0, huge),), (answer(0, huge),))
    # Short isolated walks use no graph index.
    verify(nxt, cost, ((5, 221), (end - 29, 250)))


def joined_cycle():
    # Eleven descending ramps feed eleven distinct points of a zero-cost
    # cycle. Paths that leave the active stack must use the original ring.
    length, height = 11, 13
    nxt = list(range(1, length)) + [0]
    cost = list(range(-5, 6))
    queries = []
    expected = []
    for anchor in range(length):
        last = anchor
        for depth in range(1, height + 1):
            nxt.append(last)
            cost.append(depth - 2 * anchor)
            last = len(nxt) - 1
        for steps in (10**15, 7, 12, 13, 14, 20, 24, 25, 10**15 - 1):
            queries.append((last, steps))
            used = min(steps, height)
            total = used * (2 * height + 1 - used) // 2 - used * 2 * anchor
            if steps < height:
                expected.append((last - steps, total))
            else:
                dest = (anchor + steps - height) % length
                # Full turns cancel. Sum i-5 from anchor up to dest.
                total += (dest * (dest - 11) - anchor * (anchor - 11)) // 2
                expected.append((dest, total))
    verify(tuple(nxt), tuple(cost), tuple(queries), tuple(expected))
    # A common shift changes every path by a known amount and makes the
    # cycle total nonzero even after a branch overwrites the stack.
    shifted = tuple(c - 900000 for c in cost)
    shifted_expected = tuple((s, total - 900000 * k)
                             for (_, k), (s, total) in zip(queries, expected))
    verify(tuple(nxt), shifted, tuple(queries), shifted_expected)


def sibling_branches():
    # Distinct arms meet at 5 before joining the ring at 2. One arm
    # extends an earlier branch, and another meets a different ring state.
    nxt = (1, 2, 3, 4, 0, 2, 5, 5, 7, 4, 8, 5, 6, 0, 13)
    cost = (8, -2, 6, -3, 7, -5, 1, -4, 9, 0, -17, 33, 5, -9, 1)
    starts = (0, 8, 10, 5, 11, 2, 6, 9, 12, 14, 5, 8, 0)
    ordinary = tuple((s, k) for s in starts for k in (9, 7, 14, 55, 0, 8))
    verify(nxt, cost, ordinary)
    # Every route has reached the five-cycle after five transitions.
    huge = 10**15
    first = literal(nxt, cost, tuple((s, 5) for s in starts))
    extra = ((huge - 5) // 5) * sum(cost[:5])
    expected = tuple((dest, amount + extra) for dest, amount in first)
    verify(nxt, cost, tuple((s, huge) for s in starts), expected)


def signed_cycles():
    # Summing a rising sequence from -1000000 through -999996 has
    # a large negative answer even for a nonzero starting offset.
    nxt = (1, 2, 3, 4, 0)
    cost = tuple(i - 1000000 for i in range(5))

    def offset(index):
        rounds, tail = divmod(index, 5)
        return rounds * 10 + tail * (tail - 1) // 2

    queries = tuple((s, k) for s in (0, 4, 1, 3, 2)
                    for k in (10**15, 10**15 - 3, 9, 0, 15))
    expected = tuple(((s + k) % 5, offset(s + k) - offset(s) - 1000000 * k)
                     for s, k in queries)
    verify(nxt, cost, queries, expected)
    verify(nxt, cost, queries[:1], expected[:1])

    huge = 10**15
    queries = ((1, huge), (0, huge - 1), (2, huge), (1, huge), (0, 0))
    expected = ((1, huge), (1, huge - 2 + 1000000), (2, -1000000 * huge),
                (1, huge), (0, 0))
    verify((1, 0, 2), (1000000, -999998, -1000000), queries, expected)


if __name__ == "__main__":
    small()
    long_tail()
    joined_cycle()
    sibling_branches()
    signed_cycles()

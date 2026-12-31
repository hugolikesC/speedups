"""Differential and closed-form checks for deterministic walk queries."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def literal(nxt, cost, queries):
    results = []
    for start, length in queries:
        state = start
        score = 0
        while length:
            score += cost[state]
            state = nxt[state]
            length -= 1
        results.append((state, score))
    return tuple(results)


def compare(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries)
    for request, pair, correct in zip(queries, actual, expected):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        assert pair == correct, (request, pair, correct)
    assert actual == expected


def small():
    rng = Random(46123)
    for trial in range(420):
        n = rng.randrange(1, 44)
        nxt = tuple(rng.randrange(n) for _ in range(n))
        cost = tuple(rng.randint(-1000000, 1000000) for _ in range(n))
        count = rng.randrange(23)
        q = [(rng.randrange(n), rng.randrange(82)) for _ in range(count)]
        if q and trial % 3 == 0:
            q.extend(((q[0][0], 0), q[0]))
        compare(nxt, cost, tuple(q))
        compare(nxt, cost, ((rng.randrange(n), rng.randrange(13, 128)),))

    # Enumerate every map of at most four states, with mixed signs,
    # duplicates and steps immediately on both sides of the direct cutoff.
    for n in range(1, 5):
        costs = (9, -13, 0, 2)[:n]
        q = tuple(product(range(n), (0, 1, 2, 12, 13, 14, 23)))
        for nxt in product(range(n), repeat=n):
            compare(nxt, costs, q + q[:3])

    # Many branches attach to interiors of earlier stretches. Only part
    # of an older stretch is available after entering it in the middle.
    for _ in range(16):
        nxt = [1, 2, 0]
        entries = []
        for _ in range(34):
            first = len(nxt)
            target = rng.randrange(max(0, first - 10), first)
            width = rng.randrange(1, 9)
            entries.append((first, 130))
            nxt.extend(range(first + 1, first + width))
            nxt.append(target)
        costs = tuple(rng.randrange(-30, 31) for _ in nxt)
        probes = [(rng.randrange(len(nxt)), rng.randrange(13, 104)) for _ in range(45)]
        compare(tuple(nxt), costs, tuple(entries + probes))

    # Small isolated requests can occur before and after the first index.
    nxt = tuple(range(1, 127)) + (99,)
    costs = tuple(range(-63, 64))
    compare(nxt, costs, ((0, 24), (41, 13), (80, 135), (96, 29), (0, 13)))


def huge():
    h = 10**15
    compare((0,), (-1000000,), ((0, h), (0, 0)), ((0, -10**21), (0, 0)))

    # Interleave two disconnected cycles with opposite extreme charges.
    # Return to the first cycle after appending a negative prefix sum.
    cycles = (1, 2, 0, 4, 5, 6, 3)
    rates = (1000000,) * 3 + (-1000000,) * 4
    jumps = ((1, h), (5, h), (2, h - 1), (3, h - 1), (1, h))
    amounts = ((2, 10**21), (5, -10**21), (2, (h-1)*1000000),
               (6, -(h-1)*1000000), (2, 10**21))
    compare(cycles, rates, jumps, amounts)

    # At h = 3q + 1 there are q turns of weight -3 and one extra step.
    ring = (1, 2, 0, 4, 3)
    costs = (10, -17, 4, 3, -3)
    q = h // 3
    requests = ((0, h), (1, h), (2, h), (3, h), (4, h - 1), (0, h))
    expected = ((1, 10 - 3*q), (2, -17 - 3*q), (0, 4 - 3*q),
                (3, 0), (3, -3), (1, 10 - 3*q))
    compare(ring, costs, requests, expected)
    for request, answer in zip(requests, expected):
        compare(ring, costs, (request,), (answer,))

    # Approach a negative self-loop in decreasing order of start index.
    # This creates a long chain of short stretches. Reversing the
    # request order instead stores the whole approach in one stretch.
    end = 3073
    nxt = tuple(range(1, end + 1)) + (end,)
    cost = tuple(2*i - 7 for i in range(end)) + (-1000000,)
    starts = tuple((i, h) for i in range(end - 1, -1, -1))
    partial = tuple((0, i) for i in range(end + 2))
    mixed = ((0, h - 13), (end, h), (end - 1, h), (19, 1023), (19, 1023))
    requests = starts + partial + mixed
    answers = []
    for start, k in requests:
        taken = min(k, end - start)
        score = taken * (2*start + taken - 8) - (k - taken) * 1000000
        answers.append((start + taken, score))
    compare(nxt, cost, requests, tuple(answers))
    compare(nxt, cost, requests[::-1], tuple(reversed(answers)))
    compare(nxt, cost, (starts[-1],), (answers[len(starts) - 1],))

    # Long approach followed by a nontrivial cycle with nonzero sum.
    tail = 2137
    nxt = tuple(range(1, tail + 3)) + (tail,)
    cost = (8,) * tail + (-5, 8, 11)
    asks = ((0, h), (0, tail - 1), (0, tail), (0, tail + 3), (tail, h))
    answers = []
    for start, k in asks:
        before = min(k, tail - start)
        turns, r = divmod(k - before, 3)
        score = before * 8 + turns * 14 + (0, -5, 3)[r]
        answers.append((start + before + r, score))
    compare(nxt, cost, asks, tuple(answers))
    compare(nxt, cost, asks[:1], tuple(answers[:1]))


if __name__ == "__main__":
    small()
    huge()

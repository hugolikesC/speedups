"""Independent literal comparisons and closed-form tests for long walks."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def literal(nxt, cost, queries):
    replies = []
    for x, steps in queries:
        total = 0
        for _ in range(steps):
            total += cost[x]
            x = nxt[x]
        replies.append((x, total))
    return tuple(replies)


def check(nxt, cost, queries, expected=None):
    if expected is None:
        expected = literal(nxt, cost, queries)
    got = solve(nxt, cost, queries)
    assert type(got) is tuple and len(got) == len(queries) == len(expected)
    for i, pair in enumerate(got):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        assert pair == expected[i], (len(nxt), i, queries[i], pair, expected[i])


def tiny_graphs():
    for n in range(1, 5):
        cost = (1000000, -1000000, -17, 29)[:n]
        queries = tuple(product(range(n), (0, 1, 2, 7, 8, 9, 10, 11, 16, 27)))
        for nxt in product(range(n), repeat=n):
            check(nxt, cost, queries)


def random_graphs():
    rng = Random(450017)
    for trial in range(512):
        n = rng.randint(1, 48)
        shape = trial % 6
        if shape == 0:
            nxt = tuple(rng.randrange(i + 1) for i in range(n))
        elif shape == 1:
            nxt = tuple(range(1, n)) + (rng.randrange(n),)
        elif shape == 2:
            # A permutation gives a disjoint family of cycles.
            nxt = tuple(rng.sample(range(n), n))
        elif shape == 3:
            nxt = tuple(rng.randrange(min(4, n)) for i in range(n))
        else:
            nxt = tuple(rng.randrange(n) for i in range(n))
        cost = tuple(rng.randint(-1000000, 1000000) for i in range(n))
        starts = [rng.randrange(n)] if trial % 7 == 0 else range(n)
        queries = tuple((rng.choice(starts), rng.randrange(120))
                        for _ in range(rng.randrange(42)))
        check(nxt, cost, queries + queries[:3])
    check((0,), (-55,), ())


def sparse_batches():
    # A short orbit and a finite prefix may finish before the long
    # overlapping requests move to the shared traversal.
    n = 2048
    nxt = tuple(range(1, n)) + (n - 3,)
    cost = tuple(40 - i for i in range(n))
    queries = ((0, 700), (6, 350), (6, 64), (11, 30), (0, 9),
               (n - 4, 84), (n - 2, 92), (11, 10), (6, 350))
    check(nxt, cost, queries)
    check(nxt, cost, queries[::-1])
    check(nxt, cost, ((0, 11), (0, 63), (0, 18), (0, 63)))
    check(nxt, cost, ((17, 100), (0, 64), (5, 64)))


def random_long_walks():
    # Independent rolling composition. Keep only the current power of
    # the transition, without constructing paths or detecting cycles.
    rng = Random(451031)
    for n in (5, 11, 31, 67, 127, 521):
        for starts in (1, 3, n):
            nxt = tuple(rng.randrange(n) for _ in range(n))
            cost = tuple(rng.randint(-1000000, 1000000) for _ in range(n))
            queries = tuple((rng.randrange(starts), rng.randrange(10**15 + 1))
                            for _ in range(72))
            queries += ((0, 10**15), (0, 0), (0, 10**15)) + queries[::7]
            states = [start for start, steps in queries]
            totals = [0] * len(queries)
            jump, gain = nxt, cost
            bit = 1
            while bit <= 10**15:
                for i, (_, steps) in enumerate(queries):
                    if steps & bit:
                        x = states[i]
                        totals[i] += gain[x]
                        states[i] = jump[x]
                gain = tuple(gain[i] + gain[jump[i]] for i in range(n))
                jump = tuple(jump[x] for x in jump)
                bit *= 2
            check(nxt, cost, queries, tuple(zip(states, totals)))


def long_tail():
    # Each departure at i < end adds 2*i-7000. The sink adds -1000000.
    end = 4097
    nxt = tuple(range(1, end + 1)) + (end,)
    cost = tuple(2 * i - 7000 for i in range(end)) + (-1000000,)
    queries, expected = [], []
    for start in (0, 1, 1985, 4096, end, 7, 0):
        remaining = end - start
        for k in (0, 1, 9, max(0, remaining - 1), remaining, remaining + 1, 10**15):
            count = min(k, remaining)
            total = count * (2 * start + count - 1 - 7000) - (k - count) * 1000000
            queries.append((start, k))
            expected.append((start + count, total))
    check(nxt, cost, tuple(queries), tuple(expected))
    check(nxt, cost, tuple(queries[:7]), tuple(expected[:7]))


def disconnected_cycles():
    # On each cycle the charges form an arithmetic progression.
    nxt, cost, queries, expected = [], [], [], []
    for length, base in ((1, 1000000), (2, -1000000), (3, 16),
                          (17, -8), (35, -1000000), (91, 999910)):
        first = len(nxt)
        nxt.extend(range(first + 1, first + length))
        nxt.append(first)
        cost.extend(range(base, base + length))
        lap = length * base + length * (length - 1) // 2
        for pos in reversed(range(length)):
            prior = pos * base + pos * (pos - 1) // 2
            for k in (0, 8, 9, length, length + 1, 10**15 - 1, 10**15):
                laps, finish = divmod(pos + k, length)
                total = laps * lap + finish * base + finish * (finish - 1) // 2
                queries.append((first + pos, k))
                expected.append((first + finish, total - prior))
    check(tuple(nxt), tuple(cost), tuple(queries), tuple(expected))


def merged_branches():
    # Every positive tree label loses one binary digit per step. After
    # arriving at zero the walk enters a three-state cycle of total one.
    size = 4096
    nxt = (size,) + tuple(i // 2 for i in range(1, size)) + (size + 1, 0)
    cost = (-1000000,) + tuple(i.bit_length() for i in range(1, size)) + (1, 1000000)
    queries, expected = [], []
    for start in range(1, size, 13):
        depth = start.bit_length()
        for k in (0, 9, depth - 1, depth, depth + 1, 10**15):
            count = min(k, depth)
            total = count * (2 * depth - count + 1) // 2
            final = start >> count
            if k > depth:
                laps, offset = divmod(k - depth, 3)
                final = (0, size, size + 1)[offset]
                total += laps + (0, -1000000, -999999)[offset]
            queries.append((start, k))
            expected.append((final, total))
    check(nxt, cost, tuple(queries), tuple(expected))
    check(nxt, cost, tuple(reversed(queries)), tuple(reversed(expected)))


def every_cycle_entry():
    # Three chains merge at each cycle vertex. Their signed charges grow
    # by a fixed amount per level, so any tail cost is a trapezoid sum.
    ring = (77, -90, 1, 4, 31)
    period = len(ring)
    nxt = list(range(1, period)) + [0]
    cost = list(ring)
    queries, expected = [], []
    for origin in (3, 4, 0, 1, 2):
        for scale in (13, -19, 0):
            start = origin
            for level in range(1, 24):
                nxt.append(start)
                cost.append(level * scale)
                start = len(nxt) - 1
            for k in (0, 9, 22, 23, 24, 28, 47, 10**15, 10**15):
                taken = min(k, 23)
                total = scale * taken * (47 - taken) // 2
                if k < 23:
                    target = start - k
                else:
                    laps, remainder = divmod(k - 23, period)
                    total += laps * sum(ring) + sum((ring + ring)[origin:origin + remainder])
                    target = (origin + remainder) % period
                queries.append((start, k))
                expected.append((target, total))
    check(tuple(nxt), tuple(cost), tuple(queries), tuple(expected))
    check(tuple(nxt), tuple(cost), tuple(queries[:9]), tuple(expected[:9]))


if __name__ == "__main__":
    tiny_graphs()
    random_graphs()
    sparse_batches()
    random_long_walks()
    long_tail()
    disconnected_cycles()
    merged_branches()
    every_cycle_entry()

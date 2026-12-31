"""Literal small walks and independent huge-step identities."""

from itertools import product
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


def literal(nxt, cost, queries):
    output = []
    for state, count in queries:
        assert count <= 300
        total = 0
        for _ in range(count):
            total += cost[state]
            state = nxt[state]
        output.append((state, total))
    return tuple(output)


def check(nxt, cost, queries, expected=None):
    n = len(nxt)
    assert type(nxt) is tuple and type(cost) is tuple and type(queries) is tuple
    assert 1 <= n <= 200000 and len(cost) == n and len(queries) <= 200000
    assert all(type(x) is int and 0 <= x < n for x in nxt)
    assert all(type(c) is int and abs(c) <= 1000000 for c in cost)
    for request in queries:
        assert type(request) is tuple and len(request) == 2
        s, k = request
        assert type(s) is type(k) is int and 0 <= s < n and 0 <= k <= 10**15
    if expected is None:
        expected = literal(nxt, cost, queries)
    actual = solve(nxt, cost, queries)
    assert type(actual) is tuple and len(actual) == len(queries)
    for request, received, wanted in zip(queries, actual, expected, strict=True):
        assert type(received) is tuple and len(received) == 2
        assert type(received[0]) is type(received[1]) is int
        assert received == wanted, (n, request, received, wanted)


def exhaustive_graphs():
    for n in range(1, 5):
        cost = tuple((-1)**i * (i+3) for i in range(n))
        queries = tuple((i, k) for i in reversed(range(n))
                        for k in (0, 1, 4, 5, 7, 13, 21, 42))
        for nxt in product(range(n), repeat=n):
            check(nxt, cost, queries)


def random_checks():
    rng = Random(2408115)
    for trial in range(512):
        n = rng.randrange(1, 48)
        kind = trial % 8
        if kind == 0:
            nxt = tuple(range(n))
        elif kind == 1:
            nxt = tuple((i+1) % n for i in range(n))
        elif kind == 2:
            nxt = tuple(min(i+1, n-1) for i in range(n))
        elif kind == 3:
            nxt = tuple(i // 2 for i in range(n))
        elif kind == 4:
            nxt = tuple(i ^ 1 if (i ^ 1) < n else i for i in range(n))
        elif kind == 5:
            # Independent subgraphs with both short and long cycles.
            nxt = tuple(5*(i//5) + (i+1) % 5 if i//5 < n//5 else i for i in range(n))
        else:
            nxt = tuple(rng.randrange(n) for _ in range(n))
        # Shuffle state numbers to separate adjacency from numeric order.
        order = list(range(n))
        rng.shuffle(order)
        shuffled = [0] * n
        for i in range(n):
            shuffled[order[i]] = order[nxt[i]]
        cost = tuple(rng.choice((-1000000, 1000000, 0, rng.randrange(-39, 40)))
                     for _ in range(n))
        common = rng.randrange(n)
        requests = []
        for _ in range(rng.randrange(1, 44)):
            state = common if trial % 9 == 0 else rng.randrange(n)
            count = rng.choice((0, 1, 2, 3, 7, 16, n, n+1, rng.randrange(180)))
            requests.append((state, count))
        requests.extend((requests[0], requests[-1], (common, 0)))
        if trial % 37 == 0:
            requests.clear()
        check(tuple(shuffled), cost, tuple(requests))


def short_checks():
    nxt = tuple(range(1, 601)) + (573,)
    cost = tuple(3*i-900 for i in range(len(nxt)))
    # Several bounded prefixes, a single prefix ending before a revisit,
    # and a shared start landing on both sides of its first return.
    check(nxt, cost, ((0, 70), (200, 60), (550, 92), (600, 100), (0, 70)))
    check(nxt, cost, ((92, 24), (92, 87), (92, 90), (92, 0)))
    check(nxt, cost, ((573, 27), (573, 28), (573, 29), (573, 87)))
    # Discover the middle of a tail first, then splice in its predecessors.
    check(nxt, cost, tuple((s, k) for s in (570, 598, 412, 350, 490, 392, 410)
                          for k in (1, 20, 56, 100, 160, 180, 223, 280)))
    # A few starts find a cycle inside their allowance. Others must fall
    # back to the forest, including an earlier repeated start.
    nxt = tuple(range(1, 769)) + (765,)
    cost = tuple(i-155 for i in range(769))
    check(nxt, cost, ((0, 225), (765, 300), (16, 255), (45, 255), (764, 281),
                      (0, 255), (766, 299), (767, 16)))
    check(nxt, cost, ((764, 280), (765, 255), (766, 255), (765, 220)))


def long_tail():
    length = 4097
    huge = 10**15
    nxt = tuple(range(1, length+1)) + (length,)
    cost = tuple(2*i-4000 for i in range(length)) + (-1000000,)

    def expected(start, steps):
        moving = min(length-start, steps)
        total = moving * (2*start + moving - 1 - 4000) - (steps-moving)*1000000
        return start+moving, total

    for starts in ((0,), (2048, 3971, 99, 0, 1, length, 0, 3017)):
        queries = tuple((s, k) for s in starts for k in
                        (huge, 0, 3, max(0, length-s-1), length-s, length-s+1, huge-7))
        check(nxt, cost, queries, tuple(expected(*q) for q in queries))


def many_cycles():
    # Independent rings with negative, positive and zero net cost.
    huge = 10**15
    nxt, cost, queries, expected = [], [], [], []
    for values in ((1000000,), (4, -9), (8, -1, -7), (-5, 2, 4, -8),
                   (9, 7, 2, -1, -3, 2, 4), (0, 0, 0)):
        base, length = len(nxt), len(values)
        for j in range(length):
            nxt.append(base + (j+1) % length)
            cost.append(values[j])
            rotated = values[j:] + values[:j]
            for k in (huge, huge-1, 0, 1, 2, 27, 28, huge-26):
                turns, remainder = divmod(k, length)
                queries.append((base+j, k))
                expected.append((base + (j+remainder) % length,
                                 turns * sum(values) + sum(rotated[:remainder])))
    check(tuple(nxt), tuple(cost), tuple(queries), tuple(expected))


def branching():
    # Costs telescope. The final state is found by integer halving to
    # the first ring vertex, then advancing within the three-vertex ring.
    n = 1023
    nxt = (1, 2, 0) + tuple((i-1)//2 for i in range(3, n))
    potential = tuple(i*i//3 - 10*i for i in range(n))
    bias = 100000
    cost = tuple(bias + potential[i] - potential[p] for i, p in enumerate(nxt))
    order = list(range(n))
    Random(7443).shuffle(order)
    queries = tuple((s, k) for s in order for k in (10**15, 5, 6, 7, 8, 9))
    expected = []
    for start, steps in queries:
        state, left = start, steps
        while left and state >= 3:
            state = (state-1)//2
            left -= 1
        if left:
            state = (state + left) % 3
        expected.append((state, steps*bias + potential[start] - potential[state]))
    check(nxt, cost, queries, tuple(expected))


if __name__ == "__main__":
    exhaustive_graphs()
    random_checks()
    short_checks()
    long_tail()
    many_cycles()
    branching()
    print("Verified 288 small graphs, 512 random instances, long tails, rings and branches")

"""Small direct comparisons for the interval admission policy."""
from bisect import bisect_right
from operator import lt, le, gt, ge, eq, ne
from random import Random

import policy


MAX = (1 << 63) - 1
HUGE = 1 << 300
EXTREMES = (0, 1, 2, 3, 5, 6, 7, 8, 16, 31, 32, MAX - 1, MAX)


class Manifest(tuple):
    """Immutable reply with no usable truth test, comparison or hash."""
    __slots__ = ()
    __hash__ = None

    def forbidden(self, other=None):
        raise AssertionError("opaque reply operation")

    __eq__ = __ne__ = __lt__ = __le__ = __gt__ = __ge__ = __bool__ = forbidden


def same(got, expected):
    if type(got) is not type(expected):
        return False
    if type(expected) in (tuple, Manifest):
        return len(got) == len(expected) and all(
            same(a, b) for a, b in zip(got, expected))
    return got == expected


def counted(solve):
    # Passive test instrumentation. Decisions never read this counter.
    calls = [0]

    def evaluate(x):
        calls[0] += 1
        return solve(x)

    return policy.make(evaluate), calls


def replay(name, solve, inputs, report=False):
    wrapped, calls = counted(solve)
    saved = []
    for step, x in enumerate(inputs):
        expected = solve(x)
        got = wrapped(x)
        if not same(got, expected):
            raise AssertionError((name, step, x, got, expected))
        saved.append((got, expected))
    del wrapped
    for step, (got, expected) in enumerate(saved):
        if not same(got, expected):
            raise AssertionError(("saved", name, step, got, expected))
    if report:
        print(name, "queries", len(inputs), "distinct", len(set(inputs)),
              "direct solves", len(inputs), "policy solves", calls[0])
    return calls[0]


def comparisons():
    bounds = (-HUGE, -1, 0, 1, 6, 7, MAX - 1, MAX, MAX + 1, HUGE)
    ops = (lt, le, gt, ge, eq, ne)
    cases = 0
    for op in ops:
        for k in bounds:
            for reverse in (False, True):
                def decide(x):
                    return op(k, x) if reverse else op(x, k)

                name = (op.__name__, k, reverse)
                # A miss on each side of equality must leave the point out.
                replay(name, decide, EXTREMES + EXTREMES[::-1])
                replay(name, decide, EXTREMES[::-1] + EXTREMES)
                cases += 2
    print("single comparison streams", cases)


def nested(x):
    if not (-HUGE <= x < HUGE):
        return None
    if 7 == x or x == MAX:
        return False
    if x < 32:
        k = 6 if 3 < x else 1
    else:
        k = MAX - 1 if x > MAX // 2 else 45
    if k != x:
        if k - 2 <= x <= k + 2:
            return Manifest((x > k, k))
        return None
    return 0


def predicates():
    if replay("empty", nested, ()) != 0:
        raise AssertionError("unexpected empty solve")
    for value in (None, False, 0, Manifest((0, True))):
        def constant(x):
            return value
        if replay("constant", constant, EXTREMES) != 1:
            raise AssertionError("unconstrained interval")
    rng = Random(1)
    replay("nested", nested, EXTREMES + (45, MAX // 2, MAX // 2 + 1)
           + tuple(rng.randrange(64) for _ in range(256)))

    # Each comparison selects the next test and its bound in a decision tree.
    for case in range(12):
        tree = tuple((rng.choice((lt, le, gt, ge, eq, ne)), rng.randrange(-2, 68),
                      rng.randrange(2)) for _ in range(31))

        def decide(x):
            node = 0
            while node < len(tree):
                op, k, reverse = tree[node]
                flag = op(k, x) if reverse else op(x, k)
                node = 2 * node + 1 + int(flag)
            return Manifest((node, node % 2 == 0))

        values = list(range(68)) + list(EXTREMES)
        rng.shuffle(values)
        replay(("tree", case), decide, values + values[::-1])


def dispatch(volumes):
    """Pack orders in input order under a variable load limit."""
    def solve(x):
        if x < 9000:
            return None
        loads = []
        used = 0
        for i, volume in enumerate(volumes):
            if used + volume > x:
                loads.append((i, used))
                used = 0
            used += volume
        loads.append((len(volumes), used))
        return Manifest(loads)
    return solve


def interleaved():
    pair = (dispatch((9000, 1000, 7000)), dispatch((1000, 9000, 8000)))
    first, second = map(policy.make, pair)
    saved = []
    for x in (9000, 18000, 9999, 0, 17000, MAX, 9500, 9998):
        for fn, direct in zip((first, second), pair):
            actual, expected = fn(x), direct(x)
            if not same(actual, expected):
                raise AssertionError(("two engines", x, actual, expected))
            saved.append((actual, expected))
    del first, second, fn
    if not all(same(a, b) for a, b in saved):
        raise AssertionError("interleaved saved replies")


def examples():
    rng = Random(2)
    volumes = tuple(1000 * rng.randrange(1, 10) for _ in range(128))
    settings = rng.sample(range(9000, 65000), 1200)
    replay("dispatch", dispatch(volumes), settings, True)

    # Cheap threshold lookup with mostly singleton certificates.
    edges = tuple(range(1, 1025))
    replay("unique", lambda x: bisect_right(edges, x),
           rng.sample(range(1024), 768), True)

    bands = tuple(i * 64 for i in edges)

    def category(x):
        return bisect_right(bands, x)

    # The same 160 intervals return in order, always with a fresh argument.
    cycle = [64 * i + lap for lap in range(6) for i in range(160)]
    replay("returning", category, cycle, True)

    # Pollute the cache, revisit proven intervals, then change the hot set.
    scan = [64 * i + j for i in range(80) for j in (0, 1)]
    scan.extend(64 * i for i in range(80, 480))
    scan.extend(64 * i + 2 for i in range(80))
    replay("scan", category, scan, True)
    shift = [64 * i + lap for start in (0, 200, 0)
             for lap in range(6) for i in range(start, start + 128)]
    replay("shift", category, shift, True)
    repeat = [7, 9, 31, MAX, 6, 45, 32, MAX - 1] * 32
    replay("repeat", nested, repeat, True)


if __name__ == "__main__":
    comparisons()
    predicates()
    interleaved()
    examples()
    print("PASS including saved replies and exact result types")

"""Deterministic differential and retention tests. No arguments required."""

from operator import eq, ge, gt, le, lt, ne
from random import Random

import policy


MAX = (1 << 63) - 1
HUGE = 1 << 300
OPS = (lt, le, eq, ne, ge, gt)
BOUNDS = (-HUGE, -1, 0, 1, 7, 30, MAX - 1, MAX, MAX + 1, HUGE)
EDGES = (0, MAX, MAX - 1, MAX - 2, 1, 2, 6, 7, 8, 29, 30, 31, 1 << 62)


class Opaque(tuple):
    """The oracle can inspect the tuple fields, the cache must pass them through."""

    __slots__ = ()
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("reply equality")

    __ne__ = __eq__

    def __bool__(self):
        raise AssertionError("reply truth test")


def same(actual, expected, where):
    assert type(actual) is type(expected), (where, type(actual), type(expected))
    if type(expected) is Opaque:
        actual, expected = tuple(actual), tuple(expected)
    assert actual == expected, (where, actual, expected)


class Calls:
    """Instrumentation around a pure solver. Counts play no part in decisions."""

    def __init__(self, solve):
        self.solve = solve
        self.count = 0

    def __call__(self, x):
        self.count += 1
        return self.solve(x)


def structure(fn):
    book = fn.book
    assert len(book) <= 128
    assert sorted(k for k in book if k >= 0) == fn.starts
    first = next(iter(book))
    assert fn.front is book[first]
    assert fn.rank == (-1 if first < 0 else fn.starts.index(first))
    end = 0
    for key in fn.starts:
        lo, stop, holes, _ = book[key]
        assert key == lo and end <= lo and lo + 1 < stop <= MAX + 1
        assert len(holes) <= 4 and all(0 <= h <= MAX for h in holes)
        end = stop
    for key, (lo, stop, holes, _) in book.items():
        if key < 0:
            assert ~key == lo and stop == lo + 1 and not holes


def exercise(name, solve, queries, *, inspect=False, expected=None, report=False):
    meter = Calls(solve)
    fn = policy.make(meter)
    saved = []
    for i, x in enumerate(queries):
        answer, oracle = fn(x), solve(x)
        same(answer, oracle, (name, i, x))
        if i < 4 or i % 97 == 0:
            saved.append((answer, oracle, x))
        if inspect:
            structure(fn)
    if queries:
        structure(fn)
    del fn
    for answer, oracle, x in saved:
        same(answer, oracle, (name, "saved", x))
    if expected is not None:
        assert meter.count == expected, (name, meter.count, expected)
    if report:
        print(f"{name}   {len(set(queries))} distinct   "
              f"{meter.count} policy evaluations   {len(queries)} direct evaluations")


def comparisons():
    exercise("no queries", lambda x: False, (), expected=0)
    for value in (None, False, 0, (), Opaque(())):
        exercise("no comparisons", lambda x: value, EDGES, expected=1)
    for op in OPS:
        for bound in BOUNDS:
            for reverse in (False, True):
                def solve(x):
                    return op(bound, x) if reverse else op(x, bound)
                cases = EDGES + EDGES[::-1]
                exercise((op, bound, reverse), solve, cases, inspect=True,
                         expected=len({solve(q) for q in cases}))

    def specials(x):
        if x != 7 and 9 != x and x != 7 and x != MAX and 0 != x:
            return Opaque(("regular",))
        if x == 0:
            return None
        if x == MAX:
            return False
        if 7 == x:
            return 0
        return Opaque(("nine",))

    sequence = (1, MAX, 0, 7, 9, 4, 10, 6, MAX - 1) * 3
    exercise("exceptions", specials, sequence, inspect=True, expected=5)
    exercise("point first", specials, (7, 0, 9, MAX) + sequence,
             inspect=True, expected=5)

    def many(x):
        for i in (3, 5, 3, 9, 11, 1, 7, 13, 15, 17, 99, MAX):
            if i == x:
                return Opaque(("special", i))
        if 6 <= x < 40:
            return None
        return False

    exercise("overflow", many, (EDGES + tuple(range(105))) * 2, inspect=True)


def random_programs():
    for seed in (1, 2):
        rng = Random(seed)
        for trial in range(32):
            constants = BOUNDS + tuple(rng.randrange(64) for _ in range(15))
            plan = tuple((rng.choice(OPS), rng.choice(constants), rng.randrange(2))
                         for _ in range(rng.randrange(1, 23)))

            def solve(x):
                state = 1
                for op, base, rev in plan:
                    k = base + state % 5 - 2
                    outcome = op(k, x) if rev else op(x, k)
                    state = 2 * state + outcome
                return Opaque((state,))

            xs = list(EDGES) + list(range(72)) + [MAX - i for i in range(8)]
            rng.shuffle(xs)
            exercise(("random", seed, trial, plan), solve, xs + xs[::-1], inspect=True)


def layout(x):
    if x < 320:
        return None
    if 320 <= x < 900:
        tile, gutter = 140, 12
    else:
        tile, gutter = 200, 20
    columns = 1
    for count in range(2, 9):
        if count * tile + (count - 1) * gutter <= x:
            columns = count
        else:
            break
    return Opaque(divmod(i, columns) for i in range(36))


def dense(x):
    if x >= 1024:
        return None
    lo, hi = 0, 1024
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if x < mid:
            hi = mid
        else:
            lo = mid
    return lo % 3


def bands(x):
    lo, hi = 0, 256
    while hi - lo > 1:
        mid = (lo + hi) // 2
        if x < 16 * mid:
            hi = mid
        else:
            lo = mid
    return Opaque(("zone", lo))


def mixed(x):
    if x < 1024:
        return dense(x)
    if x == 1047 or 1054 == x:
        return False
    if x < 1300:
        return None
    return bands(x)


def streams():
    exercise("layout", layout, list(range(280, 2328)), report=True)
    rng = Random(2)
    xs = list(range(1024))
    rng.shuffle(xs)
    exercise("dense thresholds", dense, xs, expected=1024, report=True)
    # All 32 present points remain accessible while inference is throttled.
    exercise("points to broad range", mixed,
             list(range(33)) + list(range(1100, 1140)) + list(range(32)),
             expected=49, inspect=True)
    exercise("exact repeats", dense, xs[:64] * 5, expected=64, report=True)
    for width in (128, 129):
        qs = [16 * i + r for r in range(4) for i in range(width)]
        exercise(f"cycle of {width}", bands, qs, inspect=True,
                 expected=128 if width == 128 else len(qs), report=True)
    # Promote band 0 just before overflowing. Band 1 must be the victim.
    warm = [16 * i for i in range(128)]
    exercise("promotion", bands, warm + [1, 2048, 2, 17], inspect=True,
             expected=130)
    # Start in point-only mode, then change to a wide region with exceptions.
    mixed_qs = xs[:40] + list(range(1024, 1100)) + [1047, 1054, 1040, 1041] * 5
    mixed_qs += [rng.randrange(4300) for _ in range(720)] + list(EDGES)
    exercise("mixed", mixed, mixed_qs, inspect=True, report=True)

    first, second = policy.make(layout), policy.make(mixed)
    saved = []
    for i, x in enumerate(mixed_qs):
        a, b = first(x), second(x)
        same(a, layout(x), ("first", i, x))
        same(b, mixed(x), ("second", i, x))
        if i % 31 == 0:
            saved.append((x, a, b))
    del first, second
    for x, a, b in saved:
        same(a, layout(x), ("saved first", x))
        same(b, mixed(x), ("saved second", x))


if __name__ == "__main__":
    comparisons()
    random_programs()
    streams()
    print("All checks passed")

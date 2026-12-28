"""Bounded differential checks. Run as a script with no arguments."""

from operator import eq, ge, gt, le, lt, ne
from random import Random
from weakref import ref

import policy

MAX = (1 << 63) - 1
HUGE = 1 << 4096
OPS = (lt, le, eq, ne, ge, gt)


class Opaque:
    __slots__ = ("__weakref__",)
    __hash__ = None

    def __eq__(self, other):
        raise AssertionError("compared an opaque answer")

    def __bool__(self):
        raise AssertionError("truth tested an opaque answer")


class Meter:
    """Count evaluations at the test boundary without examining arguments."""

    def __init__(self, solve):
        self.solve = solve
        self.calls = 0

    def __call__(self, x):
        self.calls += 1
        return self.solve(x)


def same(got, want):
    if got is want:
        return True
    if type(got) is not type(want) or isinstance(want, Opaque):
        return False
    if type(want) is tuple:
        return len(got) == len(want) and all(same(a, b) for a, b in zip(got, want))
    return got == want


def exercise(label, solve, xs, expected=None, report=False):
    meter = Meter(solve)
    fn = policy.make(meter)
    saved = []
    for i, x in enumerate(xs):
        got = fn(x)
        want = solve(x)
        assert same(got, want), (label, i, x, got, want)
        if i % 31 == 0:
            saved.append((x, got))
    del fn
    for x, got in saved:
        assert same(got, solve(x)), (label, "saved", x)
    assert meter.calls <= len(xs)
    if expected is not None:
        assert meter.calls == expected, (label, meter.calls, expected)
    if report:
        print(label, "direct", len(xs), "distinct", len(set(xs)), "policy", meter.calls)


def comparisons():
    points = [0, 1, 2, 3, 4, 5, 6, 1 << 62, MAX - 2, MAX - 1, MAX]
    for op in OPS:
        for b in (-HUGE, -1, 0, 1, 5, 1 << 62, MAX - 1, MAX, MAX + 1, HUGE):
            for reverse in (False, True):
                def solve(x):
                    return op(b, x) if reverse else op(x, b)

                count = len({solve(x) for x in points})
                for order in (points, points[::-1], points[4:] + points[:4]):
                    exercise((op, b, reverse), solve, order * 2, count)
    for answer in (None, False, (), Opaque()):
        exercise("constant", lambda x: answer, points, 1)
    exercise("empty", lambda x: None, [], 0)


def holes():
    missing = Opaque()

    def table(x):
        for b in (41, 7, 40, 7, 0, -HUGE, HUGE):
            if b == x:
                return b
        return missing

    exercise("four holes", table, [17, 1, MAX, 42, 0, 7, 40, 41], 5)

    def exclusions(x):
        for b in (18, 36, 3, 4, 5, 13, 36, 7, 45, 29, 2, 1, 0, 46, 14, 11):
            if x != b:
                continue
            return b
        if 9 < x <= 43:
            return None
        return False

    xs = list(range(52)) + [MAX]
    for i in range(10):
        exercise("overflow", exclusions, xs[i:] + xs[:i] + xs[::-1])


def randomized():
    for seed in (1, 2):
        rng = Random(seed)
        values = list(range(64)) + [MAX, MAX - 1, MAX - 2, 1 << 62]
        bounds = values + [-1, MAX + 1, HUGE, -HUGE]
        for case in range(24):
            rules = tuple((rng.choice(OPS), rng.choice(bounds), rng.choice(bounds),
                           rng.randrange(2)) for _ in range(19))

            def solve(x):
                previous = 3 < x <= 39
                results = [previous]
                for op, a, b, reflected in rules:
                    cut = a if previous else b
                    flag = op(cut, x) if reflected else op(x, cut)
                    if flag and 1 != x:
                        previous = 6 <= x < b
                    else:
                        previous = a < x or x == MAX
                    results.append((flag, previous))
                return tuple(results)

            rng.shuffle(values)
            exercise((seed, case), solve, values + rng.choices(values, k=130))


def classify(x, cuts):
    lo, hi = 0, len(cuts)
    while lo < hi:
        mid = (lo + hi) // 2
        if x < cuts[mid]:
            hi = mid
        else:
            lo = mid + 1
    return lo


def fragmented_ranges():
    rng = Random(1)
    cuts = tuple(range(32, 5760, 32))
    exceptions = tuple(tuple(rng.sample(range(start, start + 32), 7))
                       for start in range(0, 5760, 32))

    def solve(x):
        band = classify(x, cuts)
        for i, point in enumerate(exceptions[band]):
            if point == x:
                return band, i
        return band, None

    xs = [x for start in range(0, 5760, 32) for x in (start, start, start + 17)]
    exercise("fragmented", solve, xs + rng.choices(range(5760), k=3000) + xs[::-1])


def phase_checks():
    # The first 16 misses are probes. The first skipped key then recurs.
    cuts = tuple(range(1, 33))
    exercise("repeat wake", lambda x: classify(x, cuts),
             list(range(16)) + [16, 16, 16, 0, 15, 16], 17)
    # Fill the cache with proved entries. No spare slot for the repeat.
    cuts = tuple(range(1, 161))
    full = [x for x in range(128) for _ in range(2)]
    exercise("full repeat wake", lambda x: classify(x, cuts),
             full + list(range(128, 144)) + [144, 144, 144, 143], 146)
    # A probe at 17 also certifies the skipped key 16, so 24 is traced.
    cuts = tuple(range(1, 17)) + (24, 32)
    exercise("range wake", lambda x: classify(x, cuts),
             list(range(16)) + [16, 17, 24, 25, 16, 17], 19)
    exercise("old hit wake", lambda x: classify(x, cuts),
             list(range(16)) + [16, 0, 24, 25], 18)

    # Invalidate some pieces of a split entry while keeping its siblings.
    cuts = tuple(range(101, 231))

    def solve(x):
        if x < 100:
            for b in (10, 20, 30, 40):
                if x == b:
                    return b
            return None
        return classify(x, cuts)

    xs = [1] + [x for x in range(100, 223) for _ in range(2)]
    xs += [11, 31, 223, 223, 224, 224, 1, 11, 21, 31, 41]
    exercise("partial eviction", solve, xs + list(range(100)), 131)


def interleaved():
    tickets = (Opaque(), Opaque())
    cuts = tuple(range(1, 480, 2))

    def left(x):
        return (tickets[0], classify(x, cuts))

    def right(x):
        if 9 <= x <= 425 and x != 40:
            return tickets[1]
        return False

    a, b = policy.make(left), policy.make(right)
    saved = []
    for x in list(range(490)) + [MAX, 9, 2, 40, 327]:
        va, vb = a(x), b(x)
        assert same(va, left(x)) and same(vb, right(x)), x
        saved.append((x, va, vb))
    del a, b
    for x, va, vb in saved:
        assert same(va, left(x)) and same(vb, right(x)), x


def retention():
    # Equal labels from different evaluations have separate lifetimes.
    class Label(str):
        __slots__ = ("__weakref__",)
        __hash__ = None

    cuts = tuple(range(1, 512))

    def solve(x):
        return Label(classify(x, cuts))

    fn = policy.make(solve)
    live = []
    peak = 0
    xs = list(range(160)) + [v for v in range(160, 352) for _ in range(2)]
    for x in xs + list(range(352, 512)):
        result = fn(x)
        assert same(result, solve(x))
        if not live or live[-1]() is not result:
            live.append(ref(result))
        del result
        peak = max(peak, sum(w() is not None for w in live))
        assert peak <= 128, x
    assert peak == 128
    del fn
    assert all(w() is None for w in live)


def examples():
    rng = Random(2)
    offers = tuple((i % 64 * 256, (i % 64 + 1 + i % 8) * 256,
                    100 + i * 31 % 179, i) for i in range(256))
    offers += tuple((16384 + i, 16385 + i, 50, 256 + i) for i in range(256))

    def quotes(x):
        valid = ((fee, code) for start, end, fee, code in offers if start <= x < end)
        return tuple(sorted(valid)[:5])

    xs = [zone * 256 + delta for zone in range(64) for delta in range(64)]
    rng.shuffle(xs)
    exercise("quotes", quotes, xs, report=True)
    bursts = list(range(16384, 16512)) + xs[:2048] + list(range(16512, 16640)) + xs[2048:]
    exercise("quote changes", quotes, bursts, report=True)

    cuts = tuple(range(1, 1025)) + tuple(range(1152, 5121, 128)) + tuple(range(5121, 6145))

    def tier(x):
        return classify(x, cuts)

    first, second = list(range(1024)), list(range(5120, 6144))
    wide = list(range(1024, 5120))
    rng.shuffle(first)
    rng.shuffle(second)
    rng.shuffle(wide)
    exercise("phase changes", tier, first + wide[:2048] + second + wide[2048:], report=True)
    exercise("distinct singletons", tier, first, len(first), report=True)
    exercise("singleton repeats", tier, first[:96] * 12, report=True)
    # Each range is used twice, then revisited just beyond the cache capacity.
    cuts = tuple(range(2, 260, 2))
    exercise("eviction cycle", tier, list(range(258)) * 6, 129 * 6, report=True)

    # Separate a periodic stream from an adversary that tracks every probe.
    cuts = tuple(range(1, 513))
    for label, gaps in (("periodic groups", (31,) * 12),
                        ("probe alignment", (31, 30) * 6)):
        xs = list(range(16))
        hot = 10000
        for i, gap in enumerate((1, 3, 7, 15) + gaps):
            xs.extend(range(hot, hot + gap))
            hot += gap
            xs.append(16 + i)
        exercise(label, tier, xs, report=True)


if __name__ == "__main__":
    comparisons()
    holes()
    randomized()
    fragmented_ranges()
    phase_checks()
    interleaved()
    retention()
    examples()
    print("checks passed")

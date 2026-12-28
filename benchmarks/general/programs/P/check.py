"""Run with python3 -B check.py. No timings or external data."""
from bisect import bisect_right
from collections import Counter
from importlib.util import module_from_spec, spec_from_file_location
from itertools import permutations
from pathlib import Path

spec = spec_from_file_location("trial_under_test", Path(__file__).with_name("trial.py"))
trial = module_from_spec(spec)
spec.loader.exec_module(trial)


def tree(v, depth=0):
    if type(v) is tuple:
        assert depth < 12
        for item in v:
            tree(item, depth + 1)
    elif type(v) is int:
        assert v.bit_length() <= 256
    elif type(v) is str:
        assert v.isascii()
    else:
        assert v is None or type(v) in (bytes, bool)


def oracle(kind, row, x):
    if kind == "wrap":
        chars, pad, cell = row
        width = max((x - pad) // cell, 1)
        lines, tail = divmod(chars, width)
        return lines + bool(tail)
    if kind == "ship":
        units, waste, stock, carton, pallet = row
        raw = x * units
        needed = raw - (-raw * waste // 1000) - stock
        return max(0, -(-needed // (carton * pallet)))
    if kind == "next":
        return next((r for r in row if x < r[0]), None)
    start, trim, hz, num, den, size = row
    position = (trim * 1000 * den + (x - start) * hz * num) // (1000 * den)
    return 0 if position < 0 else size - 1 if position >= size else position


def compare(payload):
    kind, rows, xs = payload
    expected = tuple(tuple(oracle(kind, row, x) for row in rows) for x in xs)
    # Inspect complete saved replies only after all methods have returned.
    methods = (trial.optimized, trial.strong, trial.direct)
    saved = tuple(method(payload) for method in methods)
    for method, got in zip(methods, saved, strict=True):
        assert got == expected, (kind, method.__name__)
        tree(got)
        assert len(repr(got)) < 2**20
    return expected


def boundaries():
    # Narrow columns, rounding, large slopes, clipping, duplicate departures.
    examples = {
        "wrap": tuple((n, p, c) for n in (1, 2, 3, 15, 123)
                      for p in (0, 7) for c in (1, 2, 5)),
        "ship": tuple((u, w, s, c, p) for u in (1, 4, 120)
                      for w in (0, 17) for s in (0, 1, 24)
                      for c, p in ((1, 1), (3, 4))),
        "audio": tuple((s, trim, hz, num, den, size)
                       for s in (0, 4) for trim in (0, 7) for hz in (125, 44100)
                       for num, den in ((1, 1), (3, 4)) for size in (1, 2, 400)),
        "next": ((), ((0, 1),), ((4, 3), (4, 2), (9, 2)), ((1, 3), (8, 2))) * 4,
    }
    xs = (-10**28,) + tuple(range(-6, 33)) + (1, 2, 1, 0, 10**28, 5, 8, 7, -1)
    checks = 0
    for kind, rows in examples.items():
        data, _, span = trial._compile(kind, rows)
        for raw, row in zip(rows, data, strict=True):
            for x in xs:
                v, lo, hi = span(row, x)
                assert v == oracle(kind, raw, x)
                if lo is not None:
                    assert lo <= x and oracle(kind, raw, lo - 1) != v == oracle(kind, raw, lo)
                else:
                    assert oracle(kind, raw, -10**30) == v
                if hi is not None:
                    assert x < hi and oracle(kind, raw, hi - 1) == v != oracle(kind, raw, hi)
                else:
                    assert oracle(kind, raw, 10**30) == v
                checks += 1
        for size in (0, 1, 7, 8, len(rows)):
            compare((kind, rows[:size], xs))
        compare((kind, rows, ()))
    return checks


def reversals():
    # A row can return to the same value across an uncertified gap.
    rows = ((1, 2, 4), (2, 4), (0,), (0, 1, 4), (2,), (2,)) + ((),) * 58
    xs = (-2, -1, 3, 3, -1, 0, 4, 1, 5, 2, -3, 30, 31, 0, 29)
    calls = []

    def direct(x):
        calls.append(x)
        return tuple(sum(t <= x for t in row) % 2 for row in rows)

    def span(row, x):
        j = bisect_right(row, x)
        return j % 2, row[j - 1] if j else None, row[j] if j < len(row) else None

    wanted = tuple(direct(x) for x in xs)
    calls.clear()
    assert trial._sweep(rows, direct, span, iter(xs)) == wanted
    assert calls == [-2, 30]
    table = {x: direct(x) for x in range(-1, 4)}
    for a, b, c, d, e in permutations(table):
        xs = (a, b, a, c, d, b, e)
        calls.clear()
        assert trial._sweep(rows, direct, span, iter(xs)) == tuple(table[x] for x in xs)
        assert calls == [a]
    # Exactly one quarter crossing remains repairable. One more forces fallback.
    for width in (8, 9):
        rows = ((2,),) * width + ((),) * (32 - width)
        xs = (0, 1, 2, 3, 2, 1, 4)
        wanted = tuple(direct(x) for x in xs)
        calls.clear()
        assert trial._sweep(rows, direct, span, iter(xs)) == wanted
        assert calls == ([0] if width == 8 else [0, 2, 3, 4])


def counts(payload, wanted):
    kind, rows, xs = payload
    data, at, interval = trial._compile(kind, rows)
    visits, full, links = Counter(), [], 0

    def batch(x):
        full.append(x)
        return at(x)

    def witness(row, x):
        nonlocal links
        visits[x] += 1
        v, lo, hi = interval(row, x)
        links += (lo is not None) + (hi is not None)
        return v, lo, hi

    saved = trial._sweep(data, batch, witness, iter(xs))
    assert saved == wanted
    n = len(rows)
    builds = sum(k == n for k in visits.values())
    repairs = sum(visits.values()) - n * builds
    vectors = len(set(map(id, saved)))
    return (len(xs) * n, len(set(xs)) * n, n * len(full) + sum(visits.values()),
            len(full), builds, repairs, links, vectors * n)


def main():
    if not __debug__:
        raise RuntimeError("Run without -O")
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    reversals()
    print("Checked intervals", boundaries())
    print("seed case direct_rows strong_rows sweep_rows full builds repairs links tuple_slots")
    previous = None
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        for name, payload in cases.items():
            before = repr(payload)
            tree(payload)
            assert len(before) < 2**20
            if previous:
                assert payload != previous[name]
            wanted = compare(payload)
            print(seed, name, *counts(payload, wanted))
            kind, rows, xs = payload
            extra = xs[:7] + (10**20, 0, 1, 2, 3, 0, 5) + xs[-1:-15:-1]
            compare((kind, rows[::-1], extra))
            assert trial.optimized(payload) == wanted
            assert repr(payload) == before
        assert cases == trial.cases(seed)
        previous = cases


if __name__ == "__main__":
    main()

"""Compare all implementations with a separate, per-position interpreter."""

from itertools import product
from random import Random

import trial


def oracle(payload):
    kind, initial, steps = payload
    out = []
    for i, raw in enumerate(initial):
        value = raw
        for lo, hi, old, u, v in steps:
            if lo <= i < hi:
                if kind == 'paint':
                    shade = (u + v * i) // 256
                    value = (old * value + (256 - old) * shade + 128) // 256
                elif kind == 'quotes':
                    base = value if old else raw
                    value = v + (500 + u * base) // 1000
                else:
                    value = u + (value if old else raw) + v
        out.append(value)
    return tuple(out)


def valid(x, depth=0):
    if type(x) is tuple:
        assert depth < 12
        for item in x:
            valid(item, depth + 1)
    elif type(x) is int:
        assert x.bit_length() <= 256
    elif type(x) is str:
        assert x.isascii()
    else:
        assert type(x) in (bytes, bool, type(None))


def check(payload):
    expected = oracle(payload)
    for fn in (trial.direct, trial.strong, trial.optimized):
        actual = fn(payload)
        assert type(actual) is tuple and actual == expected, fn.__name__
        assert all(type(x) is type(y) for x, y in zip(actual, expected))
    return expected


def shared():
    titles = trial.label()
    assert type(titles) is tuple and len(titles) == len(set(titles)) == 4
    assert all(type(t) is str and t.isascii() and 0 < len(t) <= 80 for t in titles)
    saved = []
    previous = None
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert type(cases) is dict and tuple(cases) == ('first', 'second', 'third', 'adverse')
        assert cases == trial.cases(seed)
        for name, job in cases.items():
            if previous is not None:
                assert previous[name] != job
            expected = check(job)
            for obj in (job, expected):
                valid(obj)
                assert len(repr(obj)) < 2**20
            saved.append((trial.optimized(job), expected))
        previous = cases
    for answer, expected in saved:
        assert answer == expected


def edges():
    for kind in ('format', 'paint', 'quotes'):
        check((kind, (), ()))
    # Every pattern of isolated resets on nine positions, including five
    # surviving runs and both sides of the four-run clipping threshold.
    for bits in product((False, True), repeat=9):
        resets = tuple((i, i + 1, False, '<', '>') for i, flag in enumerate(bits) if flag)
        steps = ((0, 9, True, '[', ']'),) + resets + ((1, 8, True, '(', ')'),)
        check(('format', tuple('abcdefghi'), steps))
    # Nonzero clipping offsets, repeated writes, touching and empty intervals.
    check(('paint', tuple(range(65)), (
        (0, 65, 0, 200 << 8, -300), (0, 65, 123, 80 << 8, 33),
        (28, 40, 0, 70 << 8, 14), (40, 40, 55, 900, 0),
        (40, 60, 0, 110 << 8, 0), (28, 40, 0, 0, 0))))
    for seed in (1, 2):
        rand = Random(seed).random
        for n in (1, 3, 31, 32, 33, 63, 64, 65, 127, 129):
            initial = tuple(range(500, 500 + n))
            edits = []
            for _ in range(45):
                lo = int(rand() * (n + 1))
                hi = lo + int(rand() * (n - lo + 1))
                edits.append((lo, hi, rand() < 0.6, 910 + int(rand() * 180),
                              int(rand() * 21)))
            check(('quotes', initial, tuple(edits)))


if __name__ == '__main__':
    shared()
    edges()
    print('All checks passed')

"""Differential, interval and format checks. Run with python3 -B check.py."""

from itertools import product
from random import Random

import trial


def shape(x, depth=0):
    assert depth <= 12
    if type(x) is tuple:
        for item in x:
            shape(item, depth + 1)
    elif type(x) is int:
        assert x.bit_length() <= 256
    elif type(x) is str:
        assert x.isascii()
    else:
        assert type(x) in (bytes, bool, type(None))


def check(payload):
    shape(payload)
    snapshot = repr(payload)
    expected = trial.direct(payload)
    answer = trial.optimized(payload)
    assert trial.strong(payload) == expected == answer
    assert trial.optimized(payload) == answer and repr(payload) == snapshot
    shape(answer)
    return expected, answer


def intervals(op, data, maximum):
    xs = tuple(range(maximum + 1))
    expected = trial.direct((op, data, xs))
    prove = {"route": trial._path_band, "wrap": trial._layout_band,
             "sensor": trial._sample_band, "asof": trial._count_band}[op]
    prepared = tuple(trial.accumulate(data, initial=0)) if op == "wrap" else data
    for x in xs:
        lo, hi, value = prove(prepared, x)
        assert 0 <= lo <= x <= hi
        assert all(v == value for v in expected[lo:min(hi, maximum) + 1])
    check((op, data, (xs + xs[::-1]) * 3))


def boundaries():
    for tokens in product((1, 2, 5), repeat=4):
        intervals("wrap", tokens, 16)
    for trace in product((-3, 0, 2), repeat=5):
        intervals("sensor", trace, 6)
    for op in ("wrap", "sensor", "asof"):
        intervals(op, (), 5)
    intervals("asof", (0, 0, 2, 9, 11, 11), 15)
    intervals("route", ((),), 5)
    # Earlier tied path disappears, then both alternatives fail.
    graph = (((2, 7), (1, 2)), ((3, 2),), ((0, 0), (3, 1)), ())
    answers, _ = check(("route", graph, (8, 7, 6, 1, 2, 9)))
    assert answers == ((0, 2, 3), (0, 2, 3), (0, 1, 3), (),
                       (0, 1, 3), (0, 2, 3))
    intervals("route", graph, 10)
    # Parallel roads can appear on either side of a competing first hop.
    intervals("route", (((1, 8), (2, 4), (1, 2)),
                        ((3, 1),), ((3, 2),), ()), 10)
    for op, data in (("wrap", (5,)), ("sensor", (0, -7)),
                     ("route", graph), ("asof", (7, 8))):
        check((op, data, ()))
        check((op, data, (0, 1, (1 << 256) - 1) * 15))


def main():
    names = trial.label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(s) is str and 0 < len(s) <= 80 and s.isascii() for s in names)
    held = []
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert tuple(cases) == ("first", "second", "third", "adverse")
        assert cases == trial.cases(seed)
        rng = Random(seed)
        for payload in cases.values():
            expected, actual = check(payload)
            assert max(len(repr(payload)), len(repr(actual))) < 1 << 20
            held.append((expected, actual))
            op, data, xs = payload
            check((op, data, xs[::-1] + (xs[0],) * 35 + xs))
        for _ in range(24):
            graph = tuple(tuple((u, int(rng.random() * 10)) for u in range(8)
                                if rng.random() < 0.31) for _ in range(8))
            intervals("route", graph, 10)
    boundaries()
    assert all(expected == actual for expected, actual in held)
    job = ("wrap", (3, 2, 4, 1), (5, 7, 4, 5))
    assert check(job)[0] == ((2, 4), (2, 4), (1, 2, 3, 4), (2, 4))
    assert all(a != b for a, b in zip(trial.cases(1).values(), trial.cases(2).values()))
    print("format, ordered results, intervals and saved answers passed")


if __name__ == "__main__":
    main()

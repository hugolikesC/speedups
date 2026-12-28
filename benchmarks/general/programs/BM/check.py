"""Differential, boundary and contract checks for the interval trial."""

from itertools import product
from random import Random

import trial


def allowed(x, depth=0):
    assert depth <= 12
    if type(x) is tuple:
        for item in x:
            allowed(item, depth + 1)
    elif type(x) is int:
        assert x.bit_length() <= 256
    elif type(x) is str:
        assert x.isascii()
    else:
        assert type(x) in (bytes, bool, type(None))


def reference(tag, data, x):
    if tag == "wrap":
        start = 0
        ends = []
        while start < len(data):
            stop = start + 1
            while stop < len(data) and sum(data[start:stop+1]) <= x:
                stop += 1
            ends.append(stop)
            start = stop
        return tuple(ends)
    if tag == "admit":
        clock = x
        jobs = []
        for i, (cost, due) in enumerate(data):
            if clock + cost <= due:
                clock += cost
                jobs.append((i, clock - x))
        return tuple(jobs)
    if len(data) < 2:
        return data
    result = [data[0]]
    for p in data[1:-1]:
        if sum((a-b)**2 for a, b in zip(result[-1], p)) >= x**2:
            result.append(p)
    return tuple(result) + data[-1:]


def verify(payload, check_ranges=False):
    tag, rows, queries = payload
    expected = tuple(reference(tag, rows, x) for x in queries)
    allowed(payload)
    allowed(expected)
    assert len(repr(payload)) < 1 << 20 and len(repr(expected)) < 1 << 20
    saved = trial.optimized(payload)
    for fn in (trial.strong, trial.direct, trial.optimized):
        actual = fn(payload)
        assert actual == expected, (tag, rows, queries)
        allowed(actual)
    assert saved == expected
    if check_ranges:
        solve, data, params = trial._job(payload)
        for x, value in zip(params, expected):
            guard = trial._Range(x)
            assert solve(data, guard) == value and guard.lo <= x < guard.hi
            for y, other in zip(params, expected):
                if guard.lo <= y < guard.hi:
                    assert value == other
    return saved, expected


def main():
    names = trial.label()
    assert type(names) is tuple and len(names) == len(set(names)) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in names)
    history = []
    first = trial.cases(1)
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert type(cases) is dict and tuple(cases) == ("first", "second", "third", "adverse")
        for key, payload in cases.items():
            assert seed == 1 or payload != first[key]
            history.append(verify(payload))
        assert cases == trial.cases(seed)

    limits = (0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 5, 2, 0)
    for tag in ("wrap", "admit", "route"):
        verify((tag, (), ()))
        verify((tag, (), limits), True)
    for words in product((1, 2, 5), repeat=4):
        verify(("wrap", words, limits), True)
    verify(("admit", ((2, 3), (4, 3), (2, 3), (1, 8), (5, 12)), limits), True)
    verify(("route", ((3, 4),), limits), True)
    verify(("route", ((0, 0), (3, 4), (3, 4), (0, 0), (0, 0)), limits), True)
    huge = (1 << 256) - 1
    verify(("route", ((0, 0), (huge, 0), (0, 0)), (huge, 0, huge-1)), True)
    # Consecutive misses trigger one fallback, alternating repeats fill the index.
    for repeats in (1, 2):
        verify(("wrap", (1,) * 40, tuple(x for x in range(1, 39) for _ in range(repeats))))

    for seed in (1, 2):
        rng = Random(seed)
        for _ in range(30):
            n = rng.randrange(25)
            q = tuple(rng.randrange(50) for _ in range(24))
            verify(("wrap", tuple(rng.randrange(1, 30) for _ in range(n)), q), True)
            jobs = tuple((rng.randrange(1, 20), rng.randrange(100)) for _ in range(n))
            verify(("admit", jobs, q), True)
            path = tuple((rng.randrange(-30, 31), rng.randrange(-30, 31)) for _ in range(n))
            verify(("route", path, q), True)
    assert all(saved == answer for saved, answer in history)
    print("Four jobs on both seeds, interval checks and differential cases passed.")


if __name__ == "__main__":
    main()

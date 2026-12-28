"""Run with python3 -B check.py. Checks do not use clocks."""

from itertools import product
from random import Random

import trial


def valid(x, depth=0):
    if type(x) is tuple:
        return depth < 12 and all(valid(a, depth + 1) for a in x)
    if type(x) is str:
        return x.isascii()
    if type(x) is int:
        return x.bit_length() <= 256
    return x is None or type(x) in (bytes, bool)


def compare(payload):
    raw = repr(payload)
    reference = trial.direct(payload)
    before = repr(reference)
    for engine in (trial.strong, trial.optimized):
        result = engine(payload)
        if result != reference or repr(result) != before:
            raise AssertionError((engine.__name__, payload[0]))
    assert valid(reference) and valid(payload)
    assert max(len(raw), len(before)) < 1024 * 1024 and repr(payload) == raw
    return result, before


def oracle(job, a):
    if not a:
        return None
    if job == 0:
        def deliver(level):
            for delta in a:
                level = min(100, max(0, level + delta))
            return level
        return sum(a), deliver(0), deliver(100)
    if job == 1:
        n = len(a)
        return (sum(a), max(sum(a[:k]) for k in range(n+1)),
                max(sum(a[k:]) for k in range(n+1)),
                max(sum(a[i:j]) for i in range(n+1) for j in range(i, n+1)))

    # Enumerate every interior line choice independently of matrix products.
    def cost(route):
        return sum(s[2*x + y] for s, x, y in zip(a, route, route[1:]))

    return tuple(min(cost((x,) + path + (y,))
                     for path in product((0, 1), repeat=len(a)-1))
                 for x in (0, 1) for y in (0, 1))


def small():
    for job, pattern in enumerate(((165, -160, 7, 7, -12, 3, -80, 98),
                                   (5, -9, 4, 4, 0, -1, -1, 7),
                                   ((2, 6, 4, 1), (0, 5, 2, 8), (2, 6, 4, 1),
                                    (1, 3, 8, 4), (7, 0, 5, 2)))):
        compare((job, (), ()))
        compare((job, (), ((0, 0, 0),)))
        n = len(pattern)
        state = list(pattern)
        events, expected = [], []
        for pos in (0, n//2, n//2-1, n-1):
            for l in range(n+1):
                for r in range(l, n+1):
                    events.append((0, l, r))
                    expected.append(oracle(job, state[l:r]))
            state[pos] = pattern[(pos+1) % n]
            events.append((1, pos, state[pos]))
        result, _ = compare((job, pattern, tuple(events)))
        assert result == tuple(expected)


def stress(seed):
    draw = Random(seed).random

    def item(job):
        if job == 2:
            return tuple(int(draw()*21) for _ in range(4))
        return int(draw()*301) - 150

    for job in range(3):
        for n in (1, 2, 3, 7, 16, 39, 65, 123):
            data = tuple(item(job) for _ in range(n))
            events = [(0, 0, n)] * 4
            for i in (0, max(0, n//2-1), n//2, n-1):
                events.extend(((1, i, item(job)), (0, 0, n), (0, i, i+1)))
            for i in range(90):
                if i % 5 == 0:
                    events.append((1, int(draw()*n), item(job)))
                l = int(draw()*(n+1))
                r = l + int(draw()*(n-l+1))
                events.append((0, l, r))
            compare((job, data, tuple(events)))


def main():
    keys = ("first", "second", "third", "adverse")
    labels = trial.label()
    assert type(labels) is tuple and len(labels) == len(set(labels)) == 4
    assert all(type(x) is str and x.isascii() and 0 < len(x) <= 80 for x in labels)
    saved = []
    small()
    for seed in (1, 2):
        cases = trial.cases(seed)
        assert type(cases) is dict and tuple(cases) == keys
        assert cases == trial.cases(seed)
        for key in keys:
            assert cases[key] != trial.cases(3-seed)[key]
            saved.append(compare(cases[key]))
        stress(seed)
    assert all(repr(result) == snapshot for result, snapshot in saved)
    print("All workloads, exhaustive small oracles, edits and saved replies passed.")


if __name__ == "__main__":
    main()

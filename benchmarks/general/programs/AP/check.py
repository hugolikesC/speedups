"""Independent truth checks for every row and the online probe bound."""

from itertools import product
from random import Random

import trial


def _allowed(value, depth=0):
    if depth > 12:
        return False
    if type(value) is tuple:
        return all(_allowed(x, depth + 1) for x in value)
    if type(value) is str:
        return value.isascii()
    if type(value) is int:
        return value.bit_length() <= 256
    return value is None or type(value) in (bool, bytes)


def _truth(job):
    kind, rules, rows = job
    if kind == 'notes':
        return tuple(all(word not in row for word in rules) for row in rows)
    if kind == 'clip':
        return tuple(all(a*x + b*y <= bound for a, b, bound in rules)
                     for x, y in rows)
    return tuple(all(a & b == 0 for a, b in zip(rules, row)) for row in rows)


def _check(job):
    expected = _truth(job)
    for run in (trial.optimized, trial.strong, trial.direct):
        result = run(job)
        assert type(result) is tuple and all(type(v) is bool for v in result)
        assert result == expected
    find, order, rows = trial._scanner(job)
    visited = []
    totals = [0, 0, 0]  # direct calls, predictive calls, positive excess

    def observed(row, indices):
        hit = find(row, indices)
        end = len(indices) if hit is None else indices.index(hit) + 1
        visited.extend(indices[:end])
        return hit

    def stream():
        base = order.copy()
        for row in rows:
            visited.clear()
            yield row
            assert order == base and len(set(visited)) == len(visited)
            first = find(row, base)
            d = len(base) if first is None else first + 1
            a = len(visited)
            totals[0] += d
            totals[1] += a
            totals[2] += max(0, a - d)
            assert a <= d + 1 and trial._BUDGET * totals[2] <= totals[0]
    assert trial._predict(observed, order, stream()) == expected
    return expected, totals


def _edge_cases():
    for job in [
        ('clip', (), ()),
        ('clip', (), ((0, 0), (2, -1))),
        ('clip', ((-2, 3, 1),), ((1, 1), (-2, 0), (-2, -1))),
        ('notes', ('', 'abc'), ('abc', '', '123')),
        ('notes', ('abc', 'bc', 'abc'), ('ab', 'abc', 'bc', 'ABC') * 64),
        ('calendar', (0, 1 << 255), ((1, 1 << 255), (1, 0)) * 90),
    ]:
        _check(job)
    # Every four-row stream of the eight possible three-test outcomes.
    raw = tuple(product((0, 1), repeat=3))
    for rows in product(raw, repeat=4):
        _check(('calendar', (1, 1, 1), rows))
    # Warm a late blocker, then move the only failure to the front.
    # Next switch to intersecting failures, passes, then another cycle.
    rules = (1,) * 16
    def row(mask):
        return tuple((mask >> i) & 1 for i in range(16))
    stream = ((row(32768),) * 8 + (row(1),) * 12
              + (row(2), row(6), row(0), row(12)) * 16
              + (row(512), row(4096), row(16)) * 48)
    _, counts = _check(('calendar', rules, stream))
    assert counts[2] > 0 and counts[1] < counts[0]


def _random(seed):
    rng = Random(seed)
    for n in (1, 2, 7, 23, 68):
        rows = tuple(tuple(int(rng.random() < 0.15) for _ in range(n))
                     for _ in range(200))
        _check(('calendar', (1,) * n, rows))
        planes = tuple((i - n // 2, i % 5 - 2, int(rng.random()*120) - 30)
                       for i in range(n))
        points = tuple((int(rng.random()*21)-10, int(rng.random()*21)-10)
                       for _ in range(180))
        _check(('clip', planes, points))


def main():
    names = trial.label()
    assert _allowed(names) and len(names) == len(set(names)) == 4
    assert all(type(name) is str and len(name) <= 80 for name in names)
    saved = []
    _edge_cases()
    for seed in (1, 2):
        _random(seed)
        data = trial.cases(seed)
        assert data == trial.cases(seed)
        assert tuple(data) == ('first', 'second', 'third', 'adverse')
        for name, job in data.items():
            assert _allowed(job) and len(repr(job)) < 2**20
            expected, counts = _check(job)
            assert _allowed(expected) and len(repr(expected)) < 2**20
            saved.append((trial.optimized(job), expected))
            print(seed, name, 'direct / predicted / excess', *counts)
    assert all(got == want for got, want in saved)
    print('All ordered answers checked.')


if __name__ == '__main__':
    main()

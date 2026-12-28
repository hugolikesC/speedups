"""Differential and work checks. Run with python3 -B check.py."""

from itertools import accumulate, product
from random import Random

import trial


def allowed(value, depth=0):
    if type(value) is tuple:
        assert depth < 12
        for v in value:
            allowed(v, depth + 1)
    elif type(value) is str:
        assert value.isascii()
    elif type(value) is int:
        assert value.bit_length() <= 256
    else:
        assert type(value) in (bytes, bool) or value is None


def oracle(payload):
    kind, initial, requests = payload
    rows = list(initial)
    result = []
    for patch, k in requests:
        assert 0 <= k <= len(rows)
        for i, row in patch:
            assert 0 <= i < len(rows)
            rows[i] = row
        out = []
        x = 32 if kind == "stock" else 0
        for row in rows[:k]:
            if kind == "stock":
                total = x + row
                x = min(64, max(0, total))
                out.append((x, total - x))
            elif kind == "document":
                x = x + 1 if row[:2] == "* " else 0
                out.append(f"{x}. {row[2:]}" if x else row)
            else:
                anchor, *deltas = row
                readings = tuple(accumulate(deltas, initial=x if anchor is None else anchor))[1:]
                x = readings[-1]
                out.append(readings)
        result.append(tuple(out))
    return tuple(result)


def check(payload):
    expected = oracle(payload)
    results = []
    for function in (trial.optimized, trial.direct, trial.strong):
        result = function(payload)
        assert result == expected
        allowed(result)
        results.append(result)
    assert all(v == expected for v in results)
    return expected


def count(payload, sparse, expected):
    kind, rows, requests = payload
    start, step = trial._scan(kind)
    calls = 0

    def counted(state, row):
        nonlocal calls
        calls += 1
        return step(state, row)

    assert trial._reports(rows, requests, start, counted, sparse) == expected
    return calls


def generated():
    labels = trial.label()
    assert type(labels) is tuple and len(set(labels)) == len(labels) == 4
    assert all(type(s) is str and s.isascii() and 0 < len(s) <= 80 for s in labels)
    saved = []
    earlier = {}
    print("seed case jobs patches updates output_rows span_steps sparse_steps")
    for seed in (1, 2):
        samples = trial.cases(seed)
        assert type(samples) is dict and tuple(samples) == ("first", "second", "third", "adverse")
        assert samples == trial.cases(seed)
        for name, payload in samples.items():
            allowed(payload)
            assert payload != earlier.get(name)
            earlier[name] = payload
            expected = check(payload)
            assert max(len(repr(payload)), len(repr(expected))) < 2**20
            jobs = payload[2]
            print(seed, name, len(jobs), sum(bool(p) for p, k in jobs),
                  sum(len(p) for p, k in jobs), sum(map(len, expected)),
                  count(payload, False, expected), count(payload, True, expected))
            saved.append((trial.optimized(payload), expected))
    assert all(result == expected for result, expected in saved)


def boundaries():
    for kind in ("stock", "document", "sensor"):
        check((kind, (), ()))
        check((kind, (), (((), 0),)))
    # A changed result with unchanged outgoing state, then another pending
    # edit. Exercise a cut inside propagation and a write behind the cut.
    check(("stock", (64, -10, -10, -10, 64, -7, -1), (
        ((), 7), (((0, 80), (5, -1)), 1), (((1, -12),), 2), ((), 3),
        (((1, -10), (1, -14)), 0), ((), 6), ((), 7), ((), 1))))
    # All pairs of subsets of three lines and all pairs of requested lengths.
    initial = ("* a", "* b", "* c")
    options = [(tuple((i, "body") for i in range(3) if mask & (1 << i)), k)
               for mask in range(8) for k in range(4)]
    restore = (tuple(enumerate(initial)), 3)
    for a, b in product(options, repeat=2):
        toggle = tuple((i, initial[i]) for i, line in b[0])
        check(("document", initial, (((), 3), a, (toggle, b[1]), ((), 3), restore)))


def stress(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    for kind, make in (
            ("stock", lambda: pick(201) - 100),
            ("document", lambda: ("", "*", "* ", "* item", "end", " * text")[pick(6)]),
            ("sensor", lambda: (None if pick(5) else pick(99), 1, pick(7) - 3, -2, 5))):
        n = 73
        rows = tuple(make() for _ in range(n))
        jobs = [((), n)]
        for j in range(100):
            indices = range(n) if j % 17 == 0 else tuple(pick(n) for _ in range(pick(8)))
            patch = tuple((i, make()) for i in indices)
            jobs.append((patch, pick(n + 1)))
        jobs.extend(((), k) for k in (0, 1, 29, 30, 31, 63, 64, 65, n, 1, n))
        check((kind, rows, tuple(jobs)))


if __name__ == "__main__":
    if not __debug__:
        raise SystemExit("Run with assertions enabled.")
    generated()
    boundaries()
    for test_seed in (1, 2):
        stress(test_seed)
    print("All checks passed.")

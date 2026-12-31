"""Small deterministic differential checks against literal interval selection."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


LOW = -(1 << 31)
HIGH = (1 << 31) - 1


def reference(rows, requests):
    result = []
    for start, stop, lo, hi in requests:
        weights = [w for i, (key, w) in enumerate(rows)
                   if start <= i < stop and lo <= key < hi]
        result.append((len(weights), sum(weights)))
    return tuple(result)


def check(rows, requests, expected=None):
    wanted = reference(rows, requests)
    if expected is not None:
        assert wanted == expected
    got = solve(rows, requests)
    assert type(got) is tuple and len(got) == len(requests)
    for request, pair, answer in zip(requests, got, wanted):
        assert type(pair) is tuple and len(pair) == 2
        assert type(pair[0]) is int and type(pair[1]) is int
        assert pair == answer, (rows, request, pair, answer)


def boundaries():
    check((), ())
    check((), ((0, 0, LOW, HIGH), (0, 0, HIGH, LOW)))
    rows = ((LOW, LOW), (-1, HIGH), (0, -5), (0, 8), (HIGH, 11))
    queries = ((0, 5, LOW, HIGH), (0, 2, LOW, 0), (2, 4, 0, 1),
               (3, 4, 0, 1), (1, 1, LOW, HIGH), (0, 5, HIGH, LOW),
               (0, 5, 0, 0), (0, 1, LOW, LOW + 1), (4, 5, HIGH - 1, HIGH))
    expected = ((4, 2), (2, -1), (2, 3), (1, 8), (0, 0),
                (0, 0), (0, 0), (1, LOW), (0, 0))
    check(rows, queries, expected)
    check(rows, queries[::-1] * 57)
    for query in queries:
        check(rows, (query,))
    check(((3, LOW),), ((0, 1, 3, 4),) * 1000)
    for n in (31, 32, 33, 63, 64, 65, 128):
        rows = tuple((i % 17, LOW) for i in range(n))
        queries = ((0, n, LOW, HIGH),) + tuple(
            (i % 4, n - i % 6, i, i + 11) for i in range(-6, 23)
        )
        check(rows, queries)
        check(rows, ((0, n, 20, -20),) * 64)
    for classes in (1, 2, 3, 4, 7, 8, 9, 15, 16, 17, 31, 32, 33, 63, 64, 65):
        body = tuple(((i * 67) % classes, LOW if i % 4 else HIGH) for i in range(99))
        rows = ((LOW, 25),) + body + ((HIGH, -19),)
        windows = tuple((1 + i % 5, 100 - i % 3, lo, hi)
                        for i in range(classes + 2)
                        for lo, hi in ((-1, i), (i, i + 1), (i, HIGH), (3, i)))
        check(rows, windows)
        check(rows, tuple((1, 100, i - 3, i + 5) for i in range(32)))
        check(rows, tuple((i, 100 - i, 0, 1) for i in range(30)))


def seeded(seed):
    rng = Random(seed)
    n = rng.randrange(97)
    domain = (LOW, HIGH, -1, 0, 1, 2, -2)
    narrow = seed % 2 == 0
    rows = tuple((rng.choice(domain) if narrow else rng.randint(LOW, HIGH),
                  rng.choice(domain) if i % 2 else rng.randint(LOW, HIGH)) for i in range(n))
    queries = []
    for i in range(rng.randrange(90)):
        if i and rng.randrange(7) == 0:
            queries.append(rng.choice(queries))
            continue
        left, right = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        if i % 3:
            left //= 2
            right = n - (n - right) // 2
        if narrow or i % 4 == 0:
            lo, hi = rng.choice(domain), rng.choice(domain)
        else:
            lo, hi = rng.randint(LOW, HIGH), rng.randint(LOW, HIGH)
        if i % 5 and hi < lo:
            lo, hi = hi, lo
        queries.append((left, right, lo, hi))
    check(rows, tuple(queries))


if __name__ == "__main__":
    boundaries()
    for seed in range(300):
        seeded(seed)
    print("Boundary checks and 300 seeded comparisons passed")

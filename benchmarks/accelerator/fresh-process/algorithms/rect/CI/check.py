"""Compare complete answers with direct selection on small synthetic batches."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


MIN = -(1 << 31)
MAX = (1 << 31) - 1


def reference(rows, requests):
    result = []
    for left, right, lo, hi in requests:
        weights = [rows[i][1] for i in range(left, right)
                   if lo <= rows[i][0] < hi]
        result.append((len(weights), sum(weights)))
    return tuple(result)


def check(rows, requests):
    expected = reference(rows, requests)
    result = solve(rows, requests)
    assert type(result) is tuple and len(result) == len(requests)
    for query, answer, wanted in zip(requests, result, expected):
        assert type(answer) is tuple and len(answer) == 2
        assert all(type(x) is int for x in answer)
        assert answer == wanted, (len(rows), query, answer, wanted)


def boundaries():
    check((), ())
    check((), ((0, 0, MIN, MAX), (0, 0, 1, -1)))
    check(((0, 1),), ())
    check(((MIN, MIN),), ((0, 1, MIN, MIN + 1),))
    rows = ((MIN, MAX), (-2, -6), (-1, 4), (0, -2), (0, -2), (MAX, MIN))
    queries = ((1, 5, -2, 0), (0, 6, MIN, MAX), (3, 5, 0, 1),
               (2, 2, MIN, MAX), (0, 6, -1, -2), (4, 6, 0, 0))
    assert solve(rows, queries) == ((2, -2), (5, MAX - 6), (2, -4),
                                    (0, 0), (0, 0), (0, 0))
    check(rows, queries * 500)
    check(rows, (queries[0],) * 4097)

    # Fill a whole region at power-of-two lengths and cross signed word sizes.
    for n in (63, 64, 65, 127, 128, 129, 255, 256, 257):
        broad = tuple((i % 17, n - i % 13, -i - 1, i + 1) for i in range(80))
        check(((0, MIN),) * n, ((0, n, MIN, MAX),) + broad)
        check(((0, MAX),) * n, broad[::-1])
    # Two separated regions, a touching boundary and a gap between key intervals.
    rows = tuple(((i * 7 % 29) - 14, i - 215) for i in range(400))
    jobs = tuple((a + i % 9, a + 124 - i % 11, b, b + 4)
                 for a in (0, 124, 276) for i in range(65) for b in (-12, 7))
    check(rows, jobs[::2] + jobs[1::2] + jobs[:5])
    # A row may reach one, two or three candidate key ranges. The third
    # pattern must not expand per-bin request lists without a bound.
    rows = tuple((i - 135, MIN if i % 3 else MAX) for i in range(256))
    for width in (1, 2, 3, 4, 5, 17):
        jobs = tuple((i % 17, 256 - i % 23, i, i + width)
                     for i in range(-135, 121, 2))
        check(rows, jobs + jobs[::-1])


def generated(seed):
    rng = Random(seed)
    mode = seed % 7
    n = rng.randrange(81) if mode == 0 else rng.randrange(144, 241)
    edge = (MIN, MIN + 1, -2, -1, 0, 1, MAX - 1, MAX)

    def number():
        if rng.randrange(3) == 0:
            return rng.choice(edge)
        return rng.randint(MIN, MAX)

    rows = tuple((number(), number()) for _ in range(n))
    jobs = []
    for index in range(rng.randrange(55) if mode == 0 else 100):
        left = rng.randrange(n // 5 + 1)
        right = n - rng.randrange(n // 5 + 1)
        lo, hi = sorted((number(), number()))
        if mode == 0:
            left, right = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        elif mode == 1:
            lo, hi = -2, MAX
        elif mode == 2:
            left, right = 1, n - 1
        elif mode == 3:
            lo, hi = sorted(rng.sample(edge, 2))
        elif mode == 4:
            left, right = rng.randrange(3), n - rng.randrange(3)
        elif mode == 6:
            lo = index * 40000000 - 2000000000
            hi = lo + rng.randint(1, 80000000)
        jobs.append((left, right, lo, hi))
    jobs.extend(jobs[:7])
    jobs.extend(((0, n, MAX, MIN), (n, n, MIN, MAX), (0, n, 0, 0)))
    rng.shuffle(jobs)
    check(rows, tuple(jobs))


if __name__ == "__main__":
    boundaries()
    for seed in range(240):
        generated(seed)
    print("Boundary checks and 240 seeded batches passed")

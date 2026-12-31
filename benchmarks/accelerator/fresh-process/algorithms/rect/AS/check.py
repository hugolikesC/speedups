"""Compare weighted rectangle answers with direct filtering."""

import sys
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


MIN = -(1 << 31)
MAX = (1 << 31) - 1


def reference(rows, requests):
    result = []
    for l, r, lo, hi in requests:
        weights = [w for k, w in rows[l:r] if lo <= k < hi]
        result.append((len(weights), sum(weights)))
    return tuple(result)


def check(rows, requests, expected=None):
    answers = solve(rows, requests)
    assert type(answers) is tuple and len(answers) == len(requests)
    assert all(type(pair) is tuple and len(pair) == 2
               and type(pair[0]) is int and type(pair[1]) is int for pair in answers)
    if expected is None:
        expected = reference(rows, requests)
    for q, actual, wanted in zip(requests, answers, expected):
        assert actual == wanted, (len(rows), q, actual, wanted)
    assert len(expected) == len(answers)


def boundaries():
    check((), ())
    check((), ((0, 0, MIN, MAX), (0, 0, 2, -3)))
    check(((1, 7),), ())
    check(((1, 7),), ((0, 1, 4, -4),) * 5)
    check(((MIN, MIN),), ((0, 1, MIN, MAX),))
    check(((1, 7),), ((0, 1, 1, 2),) * 8192, ((1, 7),) * 8192)
    rows = ((MIN, MIN), (-1, 7), (0, -2), (0, MAX), (MAX - 1, 10), (MAX, MAX))
    queries = ((0, 6, MIN, MAX), (2, 4, 0, 1), (0, 1, MIN, MIN + 1),
               (5, 6, MAX - 1, MAX), (1, 5, -1, 0), (1, 4, 1, 1),
               (2, 4, 5, -5), (0, 0, MIN, MAX), (0, 6, MIN, MAX))
    expected = ((5, 14), (2, MAX - 2), (1, MIN), (0, 0), (1, 7),
                (0, 0), (0, 0), (0, 0), (5, 14))
    check(rows, queries, expected)
    check(rows, queries[::-1] * 11)
    check(rows, ((6, 6, 1, 1), (1, 3, 9, -7)) * 13)


def fixed_windows():
    rows = tuple(((i % 11) - 5, MAX if i % 3 else MIN) for i in range(411))
    check(rows, tuple((7, 387, i, i + 5) for i in range(-18, 19)))
    check(rows, tuple((i, 380 - i, -3, 5) for i in range(100)))
    check(((0, MAX),) * 130, tuple((i % 3, 130, -i, i + 1) for i in range(40)))
    # Duplicate keys with different weights straddle both positional cuts.
    grouped = tuple((i // 64 - 8, (i * 73) % 101 - 50) for i in range(1200))
    ranges = tuple((9 + i, 1187 - i, i % 14 - 11, i % 7 + 2) for i in range(95))
    check(grouped, ranges)
    check(grouped[::-1], ranges)
    check(grouped[601:] + grouped[:601], ranges)


def tiles():
    rows = tuple(((i * 79) % 673 - 336, (i % 9 - 4) * 123456789)
                 for i in range(4260))
    # Nonzero origin and enough covered positions to exercise every level.
    wide = tuple((5, 4101 + i % 149, i - 350, 350 - i // 2)
                 for i in range(300))
    cuts = (0, 1, 62, 63, 64, 65, 511, 512, 513, 1023, 4095, 4096, 4097, 4245)
    edges = tuple((5 + a, 5 + b, -100, 100) for a in cuts for b in cuts if a <= b)
    check(rows, wide + edges + edges[::7])
    # Only one request reaches both edges of a complete block.
    thin = tuple((1, 64, i - 30, i + 5) for i in range(40))
    check(rows, thin + ((0, 64, -200, 200),))


def random_case(seed):
    rng = Random(seed)
    n = rng.randrange(193)
    keys = (MIN, MIN + 1, -2, -1, 0, 1, 2, MAX - 1, MAX)
    rows = tuple((rng.choice(keys), rng.randint(MIN, MAX)) for _ in range(n))
    queries = []
    for _ in range(rng.randrange(81)):
        l, r = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        lo, hi = rng.choice(keys), rng.choice(keys)
        if rng.randrange(4) and hi < lo:
            lo, hi = hi, lo
        queries.append((l, r, lo, hi))
    queries.extend(queries[::5])
    rng.shuffle(queries)
    check(rows, tuple(queries))


if __name__ == "__main__":
    boundaries()
    fixed_windows()
    tiles()
    for seed in range(240):
        random_case(seed)
    print("Boundary, shared interval, multilevel and 240 seeded checks passed.")

"""Small deterministic comparisons with independent filtering and summation."""

from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from candidate import solve


MIN = -(1 << 31)
MAX = (1 << 31) - 1


def reference(rows, requests):
    result = []
    for l, r, low, high in requests:
        weights = [rows[i][1] for i in range(l, r) if low <= rows[i][0] < high]
        result.append((len(weights), sum(weights)))
    return tuple(result)


def check(rows, requests, manual=None):
    expected = reference(rows, requests)
    if manual is not None:
        assert expected == manual
    result = solve(rows, requests)
    assert type(result) is tuple and len(result) == len(requests)
    for q, got, want in zip(requests, result, expected):
        assert type(got) is tuple and len(got) == 2
        assert type(got[0]) is int and type(got[1]) is int
        assert got == want, (q, got, want, len(rows))


def boundaries():
    check((), (), ())
    check((), ((0, 0, MIN, MAX),), ((0, 0),))
    check(((MAX, MAX),), ((0, 1, MIN, MAX),), ((0, 0),))
    rows = ((MIN, MAX), (-2, -5), (-1, MIN), (0, 0), (1, 7), (1, -3), (MAX, MAX))
    requests = ((0, 7, MIN, MAX), (0, 7, MAX, MIN), (1, 1, -1, 2),
                (0, 3, MIN, -1), (2, 3, -1, 0), (3, 6, 1, 2), (1, 7, 0, 0))
    check(rows, requests, ((6, -2), (0, 0), (0, 0), (2, MAX - 5),
                           (1, MIN), (2, 4), (0, 0)))
    check(rows, requests[:1] * 4096)
    check(rows, requests + requests[::-1])
    check(rows, ())


def sweeps():
    # The count 256 needs nine bits even though the last row index fits in eight.
    for value in (MAX, MIN):
        rows = ((-1, value),) * 256
        requests = tuple((l, 256 - r, -1, 0) for l in range(8) for r in range(8))
        check(rows, requests + ((0, 256, 0, 1), (1, 255, MIN, -1)))

    # All events at the two endpoints. Include every interval of a small key grid.
    rows = tuple((i % 32 - 16, i * (-1) ** i) for i in range(160))
    requests = tuple((0, 160, a, b) for a in range(-16, 16) for b in range(a + 1, 17))
    check(rows, requests)

    # Many more distinct row keys than query bounds, with both dense and short gaps.
    rows = tuple((i - 192, MIN if i % 3 else MAX) for i in range(384))
    queries = tuple((i, 384 - i, i % 19 - 11, 11 + i % 20) for i in range(80))
    check(rows, queries[::-1] + queries[:4])
    check(rows, tuple((i + 3, 375 - i, -40, 40) for i in range(64)))
    repeated = tuple((i % 31 - 15, 3 - i) for i in range(384))
    check(repeated, tuple((i, 384 - i, -6, 7 + i % 2) for i in range(80)))

    # Two clusters, with an inactive gap whose weights must never leak through.
    rows = tuple((i % 13, MAX if 192 <= i < 320 else -i) for i in range(512))
    requests = tuple((base + i % 16, base + 192 - i // 16, i % 7, 7 + i % 8)
                     for base in (0, 320) for i in range(96))
    check(rows, requests + requests[::-1])

    # Several windows close exactly when others open, in either input order.
    rows = tuple((i % 4 - 2, MIN if i < 128 else MAX) for i in range(256))
    left = tuple((i, 128, -2, i % 4 - 1) for i in range(32))
    right = tuple((128, 256 - i, i % 4 - 2, 2) for i in range(32))
    check(rows, left + right + ((0, 256, MIN, MAX),))
    check(rows, right + left)
    check(rows, tuple((i, 256, 100 + i, MAX) for i in range(32)))


def seeded(seed):
    rng = Random(seed)
    n = rng.randrange(256) if seed % 3 else rng.randrange(128, 257)
    span = (3, 29, 5000, 1 << 31)[seed % 4]
    extreme = (MIN, -2, -1, 0, 1, MAX)
    rows = tuple((rng.choice(extreme) if rng.randrange(7) == 0 else rng.randrange(-span, span),
                  rng.choice(extreme) if rng.randrange(3) == 0 else rng.randint(MIN, MAX))
                 for _ in range(n))
    requests = []
    for i in range(80 if seed % 3 == 0 else rng.randrange(51)):
        if i and rng.randrange(9) == 0:
            requests.append(rng.choice(requests))
            continue
        if seed % 3 == 0:
            l, r = rng.randrange(n // 8 + 1), n - rng.randrange(n // 8 + 1)
        else:
            l, r = sorted((rng.randrange(n + 1), rng.randrange(n + 1)))
        choices = extreme + (rng.randrange(-span, span), rng.randrange(-span, span))
        if rows:
            choices += (rng.choice(rows)[0], rng.choice(rows)[0])
        lo, hi = rng.sample(choices, 2)
        if i % 5 and lo > hi:
            lo, hi = hi, lo
        requests.append((l, r, lo, hi))
    check(rows, tuple(requests))


if __name__ == "__main__":
    boundaries()
    sweeps()
    for seed in range(240):
        seeded(seed)

"""Run python3 -B check.py from this directory."""

from random import Random

from workload import cases, special


_LIMIT = 10**12


def validate(job):
    initial, k, batches = job
    n, b = len(initial), len(batches)
    assert type(job) is type(initial) is type(batches) is tuple
    assert 256 <= n <= 8192 and type(k) is int and 1 <= k <= n
    assert 4 <= b <= 64 and n * b <= 240000 and k * b <= 80000
    assert all(type(v) is int and -_LIMIT <= v <= _LIMIT for v in initial)
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        assert len({i for i, _ in batch}) == len(batch)
        for change in batch:
            i, v = change
            assert type(change) is tuple and type(i) is type(v) is int
            assert 0 <= i < n and -_LIMIT <= v <= _LIMIT


def check(job):
    validate(job)
    initial, k, batches = job
    first = special(initial, k)
    other = special(initial[::-1], k)
    scores, peer = list(initial), list(reversed(initial))
    saved = []

    def step(board, values, update):
        for i, v in update:
            values[i] = v
        expected = tuple(sorted(range(len(values)), key=lambda i: -values[i])[:k])
        got = board.apply(update)
        assert type(got) is tuple and all(type(i) is int for i in got)
        assert got == expected
        saved.append((got, expected))

    for batch, opposite in zip(batches, reversed(batches)):
        step(first, scores, batch)
        step(other, peer, opposite[::-1])
    del first, other
    assert all(result == expected for result, expected in saved)


def boundaries():
    # Tied cutoff, promotions by lower ID, exhausted reserve, bulk replacement.
    tied = (0,) * 256
    changes = (
        (), ((0, -1), (1, -1)), ((255, 1), (1, 0)),
        ((2, 1), (0, 1), (1, 1)), tuple((i, -_LIMIT) for i in range(160)),
        tuple((i, _LIMIT) for i in reversed(range(256))),
        ((0, -_LIMIT), (3, _LIMIT)), (), ((0, _LIMIT),),
    )
    for k in (1, 2, 11, 32, 255, 256):
        check((tied, k, changes))

    n = 8192
    initial = tuple(i % 5 for i in range(n))
    refresh = tuple((i, n - i) for i in range(n))
    changes = (refresh, (), ((0, -_LIMIT),), ((n-1, _LIMIT),), (),
               tuple((i, 0) for i in range(n-1, -1, -1)))
    for k in (1, 13, n):
        check((initial, k, changes))


def varied(seed):
    draw = Random(seed).random

    def score():
        return int(draw() * 11) - 5

    initial = tuple(score() for _ in range(509))
    batches = []
    for step in range(48):
        count = (0, 1, 4, 9, 77, 509)[step % 6]
        start = int(draw() * 509)
        batches.append(tuple(((start + 23 * i) % 509, score()) for i in range(count)))
    for k in (3, 19, 134):
        check((initial, k, tuple(batches)))


def main():
    first, second = cases(1), cases(2)
    assert type(first) is type(second) is dict
    assert tuple(first) == tuple(second) and len(first) == 1
    name, = first
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in ' -' for c in name)
    assert first[name] != second[name]
    for seed, result in ((1, first), (2, second)):
        check(result[name])
        assert cases(seed) == result
        batches = result[name][2]
        print(seed, 'replacements', sum(map(len, batches)),
              'empty polls', batches.count(()), 'refreshes',
              tuple(len(b) for b in batches if len(b) > 7))
        varied(seed)
    boundaries()
    print('OK')


if __name__ == '__main__':
    main()

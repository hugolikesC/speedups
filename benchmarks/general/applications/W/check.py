"""Compare complete online dispatch boards with a fresh stable sort."""

from random import Random

from workload import cases, special


def validate(payload):
    assert type(payload) is tuple
    initial, k, batches = payload
    assert type(initial) is tuple and type(batches) is tuple
    n = len(initial)
    assert 256 <= n <= 8192 and 4 <= len(batches) <= 64
    assert type(k) is int and 1 <= k <= n
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    assert all(type(x) is int and abs(x) <= 10**12 for x in initial)
    for batch in batches:
        assert type(batch) is tuple
        ids = set()
        for pair in batch:
            assert type(pair) is tuple
            i, value = pair
            assert type(i) is int and 0 <= i < n and i not in ids
            assert type(value) is int and abs(value) <= 10**12
            ids.add(i)


def step(board, scores, k, batch, saved):
    for i, value in batch:
        scores[i] = value
    expected = tuple(sorted(range(len(scores)), key=lambda i: -scores[i])[:k])
    answer = board.apply(batch)
    assert type(answer) is tuple and all(type(i) is int for i in answer)
    assert answer == expected
    saved.append((answer, expected))


def verify(payload):
    validate(payload)
    initial, k, batches = payload
    board = special(initial, k)
    other = special(initial, 1)
    scores, shadow = list(initial), list(initial)
    saved = []
    for j, batch in enumerate(batches):
        step(board, scores, k, batch, saved)
        if j % 4 == 0:
            step(other, shadow, 1, ((j, 10**12 - j),), saved)
    step(other, shadow, 1, (), saved)
    step(board, scores, k, (), saved)
    del board, other
    assert all(a == b for a, b in saved)


def boundaries():
    # Exhaust the reserve, grow past its limit, remove the boundary ID,
    # and enter a tie on opposite sides of the old boundary.
    verify(((0,) * 256, 4, (
        (), tuple((i, -1) for i in range(8)),
        tuple((i, 9) for i in range(255, 167, -1)),
        ((175, -10**12), (168, 1), (1, 9)),
        ((255, 9), (2, 9), (0, 9)), (), ((0, -1), (1, -1), (2, -1)),
    )))
    # The first request itself replaces the whole manifest.
    verify((tuple(range(8192)), 8192, (
        tuple((i, 0) for i in range(8191, -1, -1)),
        ((0, -10**12), (8191, 10**12)), (), ((8191, 0), (0, 0)),
    )))


def main():
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        name, = jobs
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in ' -' for c in name)
        if previous is not None:
            assert tuple(previous) == (name,) and jobs[name] != previous[name]
        verify(jobs[name])
        previous = jobs

        rng = Random(seed)
        for k in (1, 7, 64, 257):
            initial = tuple(int(rng.random() * 9) - 4 for _ in range(257))
            batches = []
            for length in (1, 257, 3, 0, 9, 32, 2, 248, 4, 1, 0, 100):
                start = int(rng.random() * 257)
                batches.append(tuple(((start - j) % 257, int(rng.random() * 9) - 4)
                                     for j in range(length)))
            verify((initial, k, tuple(batches)))
    boundaries()
    print('ok')


if __name__ == '__main__':
    main()

"""Compare every dispatch request with an independent stable full sort."""

from itertools import product

from workload import cases, special


def _step(board, scores, k, batch, saved):
    original = tuple((i, value) for i, value in batch)
    for i, value in batch:
        scores[i] = value
    # IDs enter in increasing order, so stable descending sort resolves ties.
    expected = tuple(sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k])
    got = board.apply(batch)
    assert batch == original
    assert type(got) is tuple and all(type(i) is int for i in got)
    assert got == expected, (batch, expected, got)
    saved.append((got, expected))


def _exercise(initial, k, batches):
    untouched = tuple(v for v in initial)
    scores = list(initial)
    board = special(initial, k)
    other_k = min(k + 1, len(initial))
    other_scores = list(initial)
    other = special(initial, other_k)
    saved = []
    for change in batches:
        _step(board, scores, k, change, saved)
        mirrored = tuple((i, -value) for i, value in reversed(change))
        _step(other, other_scores, other_k, mirrored, saved)
    del board, other
    assert initial == untouched
    assert all(got == want for got, want in saved)


def _examples():
    first = cases(1)
    second = cases(2)
    assert tuple(first) == tuple(second) and first != second
    for seed, jobs in ((1, first), (2, second)):
        assert type(jobs) is dict and len(jobs) == 1
        label, = jobs
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 60
        assert all(c.isalnum() or c in " -" for c in label)
        assert type(jobs[label]) is tuple
        initial, k, batches = jobs[label]
        n = len(initial)
        assert type(initial) is tuple and 256 <= n <= 8192
        assert all(type(v) is int and abs(v) <= 10**12 for v in initial)
        assert type(k) is int and 1 <= k <= n
        assert type(batches) is tuple and 4 <= len(batches) <= 64
        assert n * len(batches) <= 240000 and k * len(batches) <= 80000
        assert sum(map(len, batches)) <= 60000 and batches[0] == ()
        for batch in batches:
            assert type(batch) is tuple
            assert len({i for i, v in batch}) == len(batch)
            for pair in batch:
                assert type(pair) is tuple and len(pair) == 2
                i, value = pair
                assert type(i) is int and 0 <= i < n
                assert type(value) is int and abs(value) <= 10**12
        _exercise(initial, k, batches)
        assert cases(seed) == jobs


def _edges():
    limit = 10**12
    _exercise((0,), 1, (((0, -limit),), (), ((0, limit),), ()))
    tiny = tuple(product((-1, 0, 1), repeat=3))
    for start in tiny:
        for k in (1, 2, 3):
            board, scores, saved = special(start, k), list(start), []
            _step(board, scores, k, (), saved)
            for target in tiny:
                batch = tuple((i, target[i]) for i in (2, 0, 1))
                _step(board, scores, k, batch, saved)
                _step(board, scores, k, tuple(enumerate(start)), saved)
            assert all(got == want for got, want in saved)

    n = 257
    batches = (
        (),
        ((250, -limit), (256, -1)),
        ((251, limit), (0, -1), (1, 0)),
        tuple((i, -limit) for i in reversed(range(250))) + ((251, -limit),),
        (),
        tuple((i, 0) for i in reversed(range(n))),
        ((0, -limit), (1, -limit), (2, -limit), (3, -limit)),
        ((0, 0), (256, limit), (2, 0)),
    )
    for k in (1, 2, 17, 128, 256, n):
        _exercise((0,) * n, k, batches)
    large = tuple((i % 19) - 9 for i in range(8192))
    _exercise(large, 40, (((0, limit), (7999, -limit)), (),
                          tuple((i, (i % 7) - 3) for i in range(8192)), ()))


if __name__ == "__main__":
    _examples()
    _edges()
    print("ok")

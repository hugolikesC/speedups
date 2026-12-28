"""Verify complete leaderboards with a stable full sort on every refresh."""

from itertools import product

from workload import cases, special


def full(scores, k):
    return tuple(sorted(range(len(scores)), key=lambda i: -scores[i])[:k])


def check_stream(initial, k, batches):
    scores = list(initial)
    board = special(initial, k)
    saved = []
    for batch in batches:
        for i, value in batch:
            scores[i] = value
        expected = full(scores, k)
        result = board.apply(batch)
        assert type(result) is tuple and all(type(i) is int for i in result)
        assert result == expected
        saved.append((result, expected))
    del board
    assert all(result == expected for result, expected in saved)


def validate(job):
    assert type(job) is tuple
    initial, k, batches = job
    n, count = len(initial), len(batches)
    assert type(initial) is type(batches) is tuple
    assert type(k) is int and 256 <= n <= 8192 and 1 <= k <= n
    assert 4 <= count <= 64 and n * count <= 240000 and k * count <= 80000
    assert all(type(v) is int and abs(v) <= 10**12 for v in initial)
    assert sum(map(len, batches)) <= 60000 and () in batches
    for batch in batches:
        assert type(batch) is tuple
        assert len(set(i for i, _ in batch)) == len(batch)
        for pair in batch:
            assert type(pair) is tuple
            i, value = pair
            assert type(i) is type(value) is int and 0 <= i < n and abs(value) <= 10**12


def edges():
    # All transitions among three close contenders, with other entries below.
    triples = tuple(product((-1, 0, 1), repeat=3))
    for start in triples:
        batches = [()]
        for end in triples:
            changed = [i for i in (2, 1, 0) if start[i] != end[i]]
            batches.append(tuple((i, end[i]) for i in changed))
            batches.append(tuple((i, start[i]) for i in changed))
        for k in (1, 2, 3):
            check_stream(start + (-2,) * 253, k, tuple(batches))

    initial = (0,) * 256
    batches = ((), ((0, -10**12),), ((255, 10**12), (2, -3), (1, 0)),
               ((0, 0), (255, 0)), tuple((i, i % 7) for i in reversed(range(256))),
               ((255, -10**12), (0, 10**12)), ())
    for k in (1, 32, 127, 128, 256):
        check_stream(initial, k, batches)

    a, b = special(initial, 2), special(initial, 1)
    old = a.apply(((9, 7),))
    assert b.apply(()) == (0,)
    assert b.apply(((7, 20),)) == (7,)
    assert a.apply(()) == (9, 0)
    assert a.apply(((9, -1),)) == (0, 1)
    assert b.apply(()) == (7,) and old == (9, 0)


def main():
    jobs = []
    for seed in (1, 2):
        sample = cases(seed)
        assert type(sample) is dict and len(sample) == 1 and sample == cases(seed)
        name, job = next(iter(sample.items()))
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        validate(job)
        check_stream(*job)
        jobs.append((name, job))
        initial, k, batches = job
        print(seed, len(initial), k, len(batches), sum(map(len, batches)))
    assert jobs[0][0] == jobs[1][0] and jobs[0][1] != jobs[1][1]
    edges()
    print("OK")


if __name__ == "__main__":
    main()

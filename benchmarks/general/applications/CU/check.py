"""Compare each online answer with a fresh stable sort of all IDs."""

from random import Random

from workload import cases, special


LIMIT = 10 ** 12


def valid(job):
    assert type(job) is tuple
    initial, k, batches = job
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert all(type(x) is int and abs(x) <= LIMIT for x in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        assert len({i for i, _ in batch}) == len(batch)
        for pair in batch:
            assert type(pair) is tuple
            i, score = pair
            assert type(i) is int and 0 <= i < n
            assert type(score) is int and abs(score) <= LIMIT


def replay(*jobs):
    # Alternate independent boards and check old replies after disposal.
    boards = []
    for job in jobs:
        valid(job)
        initial, k, batches = job
        boards.append((special(initial, k), list(initial), k, batches))
    saved = []
    for t in range(max(len(job[2]) for job in jobs)):
        for board, scores, k, batches in boards:
            if t >= len(batches):
                continue
            batch = batches[t]
            for i, value in batch:
                scores[i] = value
            expected = tuple(sorted(range(len(scores)), key=scores.__getitem__,
                                    reverse=True)[:k])
            result = board.apply(batch)
            assert type(result) is tuple and all(type(i) is int for i in result)
            assert result == expected, (t, result, expected)
            saved.append((result, expected))
    del board, boards
    assert all(answer == expected for answer, expected in saved)


def edges(n, k):
    tie = (0,) * n
    # Move high IDs into the lead, demote a whole prefix, then restore ties.
    return tie, k, (
        (),
        ((n - 1, LIMIT), (n - 2, LIMIT), (0, -LIMIT)),
        tuple((i, -LIMIT) for i in range(n // 2)),
        ((n - 1, 0), (0, 0), (n - 2, 0)),
        tuple((i, i % 7 - 3) for i in reversed(range(n))),
        tuple((i, 0) for i in range(n)),
        ((0, 0), (n - 1, 0)),
        (),
    )


def irregular(seed):
    rng = Random(seed)
    n = 701
    initial = tuple(rng.randrange(-4, 5) for _ in range(n))
    batches = []
    for width in (n, 2, 0, 45, 1, 193, 120, 0, 6, n - 1) * 3:
        ids = rng.sample(range(n), width)
        batches.append(tuple((i, rng.choice((-LIMIT, -1, 0, 1, LIMIT))) for i in ids))
    return initial, 37, tuple(batches)


def check():
    a, b = cases(1), cases(2)
    assert type(a) is type(b) is dict and len(a) == 1 and a.keys() == b.keys()
    name = next(iter(a))
    assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    assert a[name] != b[name]
    for job in (a[name], b[name]):
        assert () in job[2]
    replay(a[name], b[name])
    assert a == cases(1) and b == cases(2)
    replay(edges(256, 1), edges(257, 17), edges(257, 257))
    replay(edges(8192, 8192), edges(8192, 9))
    replay(irregular(1), irregular(2))
    print("OK")


if __name__ == "__main__":
    check()

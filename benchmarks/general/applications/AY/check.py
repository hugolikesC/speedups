"""Replay every batch against an independent stable sort."""

from random import Random

from workload import cases, special


LIMIT = 10**12


def valid_score(score):
    return type(score) is int and abs(score) <= LIMIT


def step(archive, state, k, batch):
    assert type(batch) is tuple
    assert all(type(pair) is tuple and len(pair) == 2 for pair in batch)
    assert len({doc for doc, _ in batch}) == len(batch)
    for doc, stamp in batch:
        assert type(doc) is int and 0 <= doc < len(state) and valid_score(stamp)
        state[doc] = stamp
    order = sorted(range(len(state)), key=state.__getitem__, reverse=True)
    expected = tuple(order[:k])
    result = archive.apply(batch)
    assert type(result) is tuple and all(type(doc) is int for doc in result)
    assert result == expected
    return result, expected


def replay(job):
    assert type(job) is tuple
    initial, k, batches = job
    n = len(initial)
    assert type(initial) is tuple and all(map(valid_score, initial))
    assert 256 <= n <= 8192 and type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    board, state = special(initial, k), list(initial)
    saved = [step(board, state, k, batch) for batch in batches]
    del board
    assert all(result == expected for result, expected in saved)


def independent_instances():
    initial = (0,) * 256
    a, b = special(initial, 3), special(initial, 3)
    x, y = list(initial), list(initial)
    saved = []
    for one, two in (
        ((), ((7, LIMIT), (255, LIMIT))),
        (((1, -LIMIT), (0, -LIMIT), (3, 1)), ()),
        (((1, 1), (0, 1), (4, 1)), ((255, 0), (7, 0))),
        (((3, 0), (1, 0), (0, 0), (4, 0)), ((1, 0),)),
        (((255, -1),), ((2, -1),)),
        ((), ()),
    ):
        saved.append(step(a, x, 3, one))
        saved.append(step(b, y, 3, two))
    del a, b
    assert all(result == expected for result, expected in saved)


def stress(seed):
    random = Random(seed).random
    values = (-LIMIT, -2, 0, 0, 1, LIMIT)
    n = 513
    for k in (1, 27, n):
        batches = []
        for size in (0, 1, 9, 128, 129, n, 17, 0) * 3:
            start = int(random() * n)
            batches.append(tuple(((start - i) % n, values[int(random() * len(values))])
                                 for i in range(size)))
        replay((tuple(range(n)), k, tuple(batches)))


def main():
    independent_instances()
    first = cases(1)
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and len(data) == 1 and data == cases(seed)
        assert tuple(data) == tuple(first)
        if seed == 2:
            assert data != first
        (name, job), = data.items()
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        replay(job)
        batches = job[2]
        assert len(batches) == 40 and () in batches
        for start in range(0, 40, 8):
            day = batches[start:start + 8]
            assert len(day[0]) + len(day[6]) > sum(map(len, day[2:6]))
        stress(seed)
    n = 8192
    full = tuple((i, 0) for i in reversed(range(n)))
    replay((tuple(range(n)), n, ((), full, ((n - 1, LIMIT),), ((0, -LIMIT),))))
    print("OK")


if __name__ == "__main__":
    main()

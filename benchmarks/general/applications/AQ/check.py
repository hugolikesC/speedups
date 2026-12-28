"""Verify every poll against a stable full sort."""

from random import Random

from workload import cases, special


def validate(payload):
    assert type(payload) is tuple and len(payload) == 3
    initial, k, batches = payload
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    assert all(type(x) is int and abs(x) <= 10**12 for x in initial)
    for batch in batches:
        assert type(batch) is tuple
        assert all(type(pair) is tuple and len(pair) == 2 for pair in batch)
        assert len({i for i, _ in batch}) == len(batch)
        assert all(type(i) is int and 0 <= i < n and type(x) is int
                   and abs(x) <= 10**12 for i, x in batch)


def step(board, scores, k, batch, saved):
    for i, value in batch:
        scores[i] = value
    ids = sorted(range(len(scores)), key=scores.__getitem__, reverse=True)
    expected = tuple(ids[:k])
    result = board.apply(batch)
    assert type(result) is tuple and all(type(i) is int for i in result)
    assert result == expected
    saved.append((result, expected))
    return expected


def check(payload):
    validate(payload)
    initial, k, batches = payload
    first, second = special(initial, k), special(initial, k)
    assert first is not second
    left, right = list(initial), list(initial)
    saved = []
    prior = tuple(sorted(range(len(left)), key=left.__getitem__, reverse=True)[:k])
    empty = repeated = changed = 0
    for batch in batches:
        if not batch:
            empty += 1
        elif all(left[i] == value for i, value in batch):
            repeated += 1
        current = step(first, left, k, batch, saved)
        changed += current != prior
        prior = current
        # A different online sequence on the other instance.
        step(second, right, k, batch[1::2], saved)
    del first, second
    assert all(result == expected for result, expected in saved)
    return empty, repeated, changed


def edges():
    limit = 10**12
    n = 256
    # An ignored change below the reserve must survive a later refill.
    check((tuple(1000 - i for i in range(n)), 3, (
        (), ((230, 900),), tuple((i, -limit) for i in range(115)),
        ((230, 900), (22, 900), (23, 900)), ((22, -limit), (230, limit)), (),
    )))
    tied = (6,) * n
    batches = (
        ((255, limit), (0, -limit)), ((1, 6),), (),
        tuple((i, limit) for i in reversed(range(n))),
        tuple((i, 0) for i in range(0, n, 2)),
        ((0, limit), (255, 0)), tuple(enumerate(tied)), (),
    )
    for k in (1, 16, 255, 256):
        check((tied, k, batches))


def random_batches(seed):
    rng = Random(seed)
    for n, k in ((419, 8), (531, 111), (8192, 8192)):
        initial = tuple(int(17 * rng.random()) - 8 for _ in range(n))
        batches = []
        for density in (0.02, 0.5, 1.0, 0.01, 0.8, 0.0):
            batches.append(tuple((i, int(29 * rng.random()) - 14)
                                 for i in range(n) if rng.random() < density))
        check((initial, k, tuple(batches)))


def main():
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1 and jobs == cases(seed)
        name, payload = next(iter(jobs.items()))
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        if previous is not None:
            assert previous[0] == name and previous[1] != payload
        previous = name, payload
        empty, repeated, changed = check(payload)
        assert empty and changed
        print(seed, len(payload[0]), len(payload[2]), sum(map(len, payload[2])),
              empty, repeated, changed)
        random_batches(seed)
    edges()
    print("All polls, interleaved instances and saved replies passed")


if __name__ == "__main__":
    main()

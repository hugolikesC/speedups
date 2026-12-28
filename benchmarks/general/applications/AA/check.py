"""Differential checks against a stable full sort after every request."""

from random import Random

from workload import cases, special


def validate(payload):
    assert type(payload) is tuple and len(payload) == 3
    initial, k, batches = payload
    assert type(initial) is tuple and 256 <= len(initial) <= 8192
    assert all(type(v) is int and abs(v) <= 10**12 for v in initial)
    assert type(k) is int and 1 <= k <= len(initial)
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert len(initial) * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        ids = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            team, value = pair
            assert type(team) is int and 0 <= team < len(initial) and team not in ids
            assert type(value) is int and abs(value) <= 10**12
            ids.add(team)


def interleave(*jobs):
    active = []
    saved = []
    for job in jobs:
        validate(job)
        initial, k, batches = job
        active.append((special(initial, k), list(initial), k, iter(batches)))
    while active:
        continuing = []
        for entry in active:
            board, scores, k, updates = entry
            batch = next(updates, None)
            if batch is None:
                continue
            for team, value in batch:
                scores[team] = value
            ranked = sorted(range(len(scores)), key=lambda i: -scores[i])
            expected = tuple(ranked[:k])
            actual = board.apply(batch)
            assert type(actual) is tuple and all(type(i) is int for i in actual)
            assert actual == expected
            saved.append((actual, expected))
            continuing.append(entry)
        active = continuing
    return saved


def edges():
    low, high = -(10**12), 10**12
    tied = (-1,) + (0,) * 255
    updates = ((), ((0, 0), (5, 0)), ((0, low), (1, low), (2, high)),
               ((2, 0), (3, 0), (4, high)), (), ((4, 0), (1, 0), (0, 0)))
    for k in (1, 2, 127, 128, 256):
        yield tied, k, updates

    # Remove the entire leading group at once, then restore it in reverse order.
    initial = tuple(range(8192, 0, -1))
    drop = tuple((i, low) for i in range(100))
    restore = tuple((i, initial[i]) for i in reversed(range(100)))
    yield initial, 50, (drop, (), restore, ((8191, high),))

    initial = tuple(range(257))
    replace = tuple((i, -i) for i in reversed(range(257)))
    equalize = tuple((i, high) for i in range(257))
    yield initial, 31, (replace, equalize, (), replace, ((0, low), (1, high)))


def varied(seed):
    draw = Random(seed).random
    n = 311
    initial = tuple(int(draw() * 9) - 4 for _ in range(n))
    batches = []
    for r in range(32):
        size = (0, 1, 11, 45, 2, n, 9, 73)[r % 8]
        ids = list(range(n))
        batch = []
        for _ in range(size):
            i = ids.pop(int(draw() * len(ids)))
            batch.append((i, int(draw() * 9) - 4))
        batches.append(tuple(batch))
    for k in (3, 34, 96, 156, n):
        yield initial, k, tuple(batches)


def main():
    jobs = []
    for seed in (1, 2):
        result = cases(seed)
        assert type(result) is dict and len(result) == 1 and result == cases(seed)
        name, = result
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        if jobs:
            assert name == previous and result[name] != jobs[0]
        previous = name
        jobs.append(result[name])
        initial, k, batches = result[name]
        print(seed, len(initial), "teams, top", k, len(batches), "requests,",
              sum(map(len, batches)), "replacements,", sum(not b for b in batches), "empty")
    saved = interleave(*jobs)
    saved.extend(interleave(*edges()))
    for seed in (1, 2):
        saved.extend(interleave(*varied(seed)))
    assert all(actual == expected for actual, expected in saved)
    print(len(saved), "ordered replies matched full sorting and remained valid")


if __name__ == "__main__":
    main()

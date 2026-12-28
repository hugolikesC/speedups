"""Differential checks of the entire ordered board after each update."""

from random import Random

from workload import cases, special


LIMIT = 10**12


def validate(job):
    assert type(job) is tuple and len(job) == 3
    initial, k, batches = job
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert all(type(score) is int and abs(score) <= LIMIT for score in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        ids = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, value = pair
            assert type(i) is int and 0 <= i < n and i not in ids
            assert type(value) is int and abs(value) <= LIMIT
            ids.add(i)


def exercise(job):
    validate(job)
    initial, k, batches = job
    left, right = special(initial, k), special(initial, k)
    assert left is not right
    forward, backward = list(initial), list(initial)
    saved = []
    for first, last in zip(batches, reversed(batches)):
        for engine, scores, batch in ((left, forward, first), (right, backward, last)):
            for i, value in batch:
                scores[i] = value
            # Stable full sort starts with IDs in ascending order.
            expected = tuple(sorted(range(len(scores)), key=lambda i: -scores[i])[:k])
            actual = engine.apply(batch)
            assert type(actual) is tuple and all(type(i) is int for i in actual)
            assert actual == expected
            saved.append((actual, expected))
    del engine, left, right
    assert all(answer == expected for answer, expected in saved)


def boundaries():
    n = 256
    batches = (
        (),
        tuple((i, -LIMIT) for i in range(n // 2)),
        ((255, LIMIT), (254, LIMIT), (253, LIMIT)),
        ((255, 0), (2, LIMIT), (0, LIMIT)),
        (),
        tuple((i, LIMIT) for i in reversed(range(n))),
        tuple((i, -LIMIT) for i in range(0, n, 2)),
        ((255, LIMIT), (0, -LIMIT)),
        tuple((i, 0) for i in reversed(range(n))),
        (),
    )
    for k in (1, 2, 24, 127, 128, 255, 256):
        exercise(((0,) * n, k, batches))

    n = 8192
    initial = tuple(i % 41 - 20 for i in range(n))
    full = tuple((i, LIMIT - i % 7) for i in reversed(range(n)))
    for k in (1, 31, n):
        exercise((initial, k, (full, (), ((n - 1, LIMIT), (0, -LIMIT)), ())))


def varied(seed):
    draw = Random(seed).random
    n = 257
    initial = tuple(int(draw() * 17) - 8 for _ in range(n))
    batches = []
    for _ in range(32):
        ids = list(range(n))
        updates = []
        for _ in range(int(draw() * (n + 1))):
            j = int(draw() * len(ids))
            ids[j], ids[-1] = ids[-1], ids[j]
            updates.append((ids.pop(), int(draw() * 33) - 16))
        batches.append(tuple(updates))
    for k in (5, 64, 128, 129):
        exercise((initial, k, tuple(batches)))


def main():
    previous = None
    for seed in (1, 2):
        samples = cases(seed)
        assert type(samples) is dict and len(samples) == 1
        name, = samples
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        job = samples[name]
        if previous is not None:
            assert name == previous[0] and job != previous[1]
        previous = name, job
        exercise(job)
        assert cases(seed) == samples
        initial, k, batches = job
        sizes = tuple(map(len, batches))
        assert 0 in sizes and len(set(sizes)) > 3
        print("seed", seed, "zones", len(initial), "k", k, "requests", len(batches),
              "empty", sizes.count(0), "edits", sum(sizes))
        varied(seed)
    boundaries()
    print("Checks passed.")


if __name__ == "__main__":
    main()

"""Differential checks against a stable sort of every zone after every batch."""

from random import Random

from workload import cases, special


_LIMIT = 10**12


def check_step(board, scores, k, batch, saved):
    for i, value in batch:
        scores[i] = value
    expected = tuple(sorted(range(len(scores)), key=lambda i: -scores[i])[:k])
    actual = board.apply(batch)
    assert type(actual) is tuple and all(type(i) is int for i in actual)
    assert actual == expected
    saved.append((actual, expected))


def replay(initial, k, batches):
    # Give the two instances different update histories from the same initial data.
    a, b = special(initial, k), special(initial, k)
    left, right = list(initial), list(initial)
    saved = []
    for i, batch in enumerate(batches):
        check_step(a, left, k, batch, saved)
        other = () if i % 3 == 0 else tuple(reversed(batch[::2]))
        check_step(b, right, k, other, saved)
    del a, b
    assert all(answer == expected for answer, expected in saved)


def edges():
    n = 256
    ties = (0,) * n
    for k in (1, 4, n // 2, n):
        replay(ties, k, (
            (), ((0, 0),), ((0, -1), (n - 1, 1)), ((n - 1, 0), (0, 0)),
            tuple((i, -_LIMIT) for i in range(12)),
            ((8, 0), (7, 0), (4, 0), (2, 0)),
            tuple((i, _LIMIT if i % 5 else -_LIMIT) for i in reversed(range(n))),
            tuple((i, 0) for i in range(n)), (),
        ))
    # Drain only the reserve, add a new reserve member, then drop the leaders.
    replay(tuple(range(n, 0, -1)), 6, (
        (), tuple((i, -i) for i in range(6, 12)), ((155, 249),),
        ((0, -1),), ((1, -1),), tuple((i, -10) for i in range(2, 6)),
        ((0, _LIMIT), (255, _LIMIT)), (),
    ))


def stress(seed):
    draw = Random(seed).random
    n = 349
    scores = (-_LIMIT, -50, -1, 0, 0, 1, 7, 7, _LIMIT)
    initial = tuple(scores[int(draw() * len(scores))] for _ in range(n))
    batches = []
    for j in range(48):
        offset = int(draw() * n)
        count = n if j % 13 == 0 else int(draw() * (n + 1))
        batches.append(tuple(((offset + 17 * i) % n, scores[int(draw() * len(scores))])
                             for i in range(count)))
    for k in (1, 23, 160, n - 1):
        replay(initial, k, tuple(batches))


def generated(seed):
    sample = cases(seed)
    assert type(sample) is dict and len(sample) == 1 and sample == cases(seed)
    (name, job), = sample.items()
    assert type(name) is str and name.isascii() and 0 < len(name) <= 60
    assert all(c.isalnum() or c in " -" for c in name)
    assert type(job) is tuple and len(job) == 3
    initial, k, batches = job
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert type(k) is int and 1 <= k <= n
    assert all(type(v) is int and abs(v) <= _LIMIT for v in initial)
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    total = sum(map(len, batches))
    assert total <= 60000 and () in batches
    for j, batch in enumerate(batches):
        assert type(batch) is tuple and len({i for i, _ in batch}) == len(batch)
        assert len(batch) == 320 if j % 8 in (0, 7) else len(batch) <= 5
        for change in batch:
            i, value = change
            assert type(change) is tuple and type(i) is int and 0 <= i < n
            assert type(value) is int and abs(value) <= _LIMIT
    replay(initial, k, batches)
    print(seed, n, k, len(batches), total, batches.count(()))
    return name, initial, batches


def main():
    edges()
    stress(1)
    stress(2)
    a, initial_a, batches_a = generated(1)
    b, initial_b, batches_b = generated(2)
    assert a == b and initial_a != initial_b and batches_a != batches_b
    print("All ranking checks passed.")


if __name__ == "__main__":
    main()

"""Compare all snapshots and saved replies with independent stable sorts."""

from itertools import product
from random import Random
from string import ascii_letters, digits

import workload


LIMIT = 10**12


def validate(initial, k, batches):
    n, count = len(initial), len(batches)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert all(type(v) is int and abs(v) <= LIMIT for v in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= count <= 64
    assert n * count <= 240000 and k * count <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        seen = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, v = pair
            assert type(i) is int and 0 <= i < n and i not in seen
            assert type(v) is int and abs(v) <= LIMIT
            seen.add(i)


def replay(initial, k, batches):
    validate(initial, k, batches)
    n = len(initial)
    mirror = tuple(-v for v in reversed(initial))
    widths = (k, 3 if k != 3 else 2)
    jobs = (workload.special(initial, k), workload.special(mirror, widths[1]))
    assert jobs[0] is not jobs[1]
    scores = (list(initial), list(mirror))
    saved = []
    for batch in batches:
        reflected = tuple((n - 1 - i, -v) for i, v in reversed(batch))
        for job, values, width, edits in zip(jobs, scores, widths, (batch, reflected)):
            for i, v in edits:
                values[i] = v
            expected = tuple(sorted(range(n), key=values.__getitem__, reverse=True)[:width])
            result = job.apply(edits)
            assert type(result) is tuple and all(type(i) is int for i in result)
            assert result == expected, (result[:12], expected[:12])
            saved.append((result, expected))
    assert all(result == expected for result, expected in saved)
    return tuple(result for result, _ in saved[::2])


def generated():
    payloads = []
    labels = []
    for seed in (1, 2):
        cases = workload.cases(seed)
        assert type(cases) is dict and len(cases) == 1
        (name, payload), = cases.items()
        assert type(name) is str and 1 <= len(name) <= 60
        assert all(c in ascii_letters + digits + " -" for c in name)
        assert type(payload) is tuple and len(payload) == 3
        initial, k, batches = payload
        assert len(initial) == 512 and k == 8 and len(batches) == 5
        assert batches[0] == () and all(len(b) == 128 for b in batches[1:])
        assert sorted(i for b in batches for i, _ in b) == list(range(512))
        assert all(0 <= v <= 4000 for v in initial)
        assert all(0 <= v <= 4000 for b in batches for _, v in b)
        replay(*payload)
        assert cases == workload.cases(seed)
        labels.append(name)
        payloads.append(payload)
    assert labels[0] == labels[1]
    assert payloads[0][0] != payloads[1][0] and payloads[0][2] != payloads[1][2]


def rollback():
    # Page 3 has two live copies of the same key after a hidden score
    # returns to its initial value. Only one may appear in the answer.
    initial = (1000, 900, 800, 700) + (0,) * 253
    edits = ((3, 700), (2, -1), (0, -1), (1, -1))
    replies = replay(initial, 3, ((), ((3, 600),), edits, (), ((3, 700),)))
    assert replies == ((0, 1, 2),) * 2 + ((3, 4, 5),) * 3

    # All four-update paths through a three-score alphabet. The first
    # batch already changes scores, so a cold reply must include that edit.
    for path in product((-1, 0, 1), repeat=4):
        batches = tuple(((i % 2, v),) for i, v in enumerate(path))
        replay((0,) * 256, 2, batches)


def edge_cases():
    dense = tuple((i, LIMIT if i % 3 else -LIMIT) for i in reversed(range(256)))
    for k in (1, 63, 64, 256):
        replay((0,) * 256, k, ((), (), dense, dense, (), ((255, LIMIT),)))
    replay((0,) * 8192, 8192, (((8191, LIMIT),), ((0, -LIMIT),), (), ((0, LIMIT),)))

    # Updates hidden below the leaders accumulate obsolete heap entries.
    # A later demotion makes the discarded tail relevant again.
    hidden = tuple(tuple((i, -t) for i in range(16, 112)) for t in range(1, 11))
    demote = tuple((i, -LIMIT) for i in range(16))
    replay((2,) * 16 + (0,) * 96 + (-100,) * 145, 8, ((),) + hidden + (demote, ()))

    for seed in (1, 2):
        rng = Random(seed)
        values = (-LIMIT, -10, -1, 0, 0, 1, 10, LIMIT)
        initial = tuple(rng.choice(values) for _ in range(257))
        sizes = (1, 0, 13, 3, 127, 128, 129, 257) * 8
        batches = tuple(
            tuple((i, rng.choice(values)) for i in rng.sample(range(257), size))
            for size in sizes
        )
        for k in (1, 7, 64, 65, 257):
            replay(initial, k, batches)


if __name__ == "__main__":
    generated()
    rollback()
    edge_cases()
    print("Passed both catalog seeds, rollback paths, boundary cases and interleaved jobs.")

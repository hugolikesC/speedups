"""Compare each dispatch board update to a fresh stable full sort."""

from random import Random

from workload import cases, special


def validate(job):
    assert type(job) is tuple and len(job) == 3
    initial, k, batches = job
    assert type(initial) is tuple and 256 <= len(initial) <= 8192
    assert all(type(x) is int and abs(x) <= 10**12 for x in initial)
    assert type(k) is int and 1 <= k <= len(initial)
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert len(initial) * len(batches) <= 240000
    assert k * len(batches) <= 80000 and sum(map(len, batches)) <= 60000
    assert () in batches
    for batch in batches:
        assert type(batch) is tuple
        assert len({i for i, _ in batch}) == len(batch)
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, x = pair
            assert type(i) is int and 0 <= i < len(initial)
            assert type(x) is int and abs(x) <= 10**12


def interleave(*jobs):
    active = [(special(initial, k), list(initial), k, batches)
              for initial, k, batches in jobs]
    saved = []
    for t in range(max(len(job[2]) for job in jobs)):
        for board, values, k, batches in active:
            if t >= len(batches):
                continue
            batch = batches[t]
            for i, x in batch:
                values[i] = x
            ids = sorted(range(len(values)), key=values.__getitem__, reverse=True)
            expected = tuple(ids[:k])
            actual = board.apply(batch)
            assert type(actual) is tuple and all(type(i) is int for i in actual)
            assert actual == expected
            saved.append((actual, expected))
    del board, active
    assert all(a == b for a, b in saved)


def stress(seed):
    pick = Random(seed).random
    n = 511
    scores = tuple(int(pick() * 7) - 3 for _ in range(n))
    batches = [()]
    for t in range(24):
        stride = (1, 5, 89, 2, 17, 127)[t % 6]
        ids = range(int(pick() * stride), n, stride)
        batches.append(tuple((i, int(pick() * 41) - 20) for i in reversed(ids)))
    return scores, 37, tuple(batches)


def main():
    jobs = []
    for seed in (1, 2):
        data = cases(seed)
        assert type(data) is dict and list(data) == ["Delivery dispatch by predicted lateness"]
        assert data == cases(seed)
        job, = data.values()
        validate(job)
        jobs.append(job)
        initial, k, batches = job
        print(seed, len(initial), "stops", k, "shown", len(batches), "batches",
              sum(map(len, batches)), "updates")
    assert jobs[0][0] != jobs[1][0] and jobs[0][2] != jobs[1][2]
    interleave(*jobs)
    interleave(stress(1), stress(2))

    # Growth, loss of the entire leading group, refills and equal-score entries.
    initial = tuple(range(256))
    limit = 10**12
    edits = ((), ((0, 255), (2, 254)), ((1, 255), (0, 255)),
             tuple((i, limit) for i in range(100)),
             tuple((i, -limit) for i in range(99, -1, -1)),
             tuple((i, -limit) for i in range(100, 256)),
             ((255, -limit + 1), (3, 0)), ((3, -limit),), ())
    interleave(*((initial, k, edits) for k in (1, 4, 85, 86, 255, 256)))
    interleave(((0,) * 8192, 20, ((), ((8191, 1),), ((8191, 0),), ())),
               ((0,) * 256, 1, ((), ((255, 1),), ((0, 1),), ())))
    print("All ordered replies and saved answers passed.")


if __name__ == "__main__":
    main()

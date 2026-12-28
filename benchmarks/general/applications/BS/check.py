"""Compare each complete leaderboard with a fresh stable sort."""

from workload import cases, special


def validate(job):
    assert type(job) is tuple and len(job) == 3
    initial, k, batches = job
    assert type(initial) is tuple and type(batches) is tuple
    n, count = len(initial), len(batches)
    assert 256 <= n <= 8192 and 4 <= count <= 64
    assert type(k) is int and 1 <= k <= n
    assert n * count <= 240000 and k * count <= 80000
    assert sum(map(len, batches)) <= 60000
    assert all(type(v) is int and 0 <= v <= 60 for v in initial)
    assert () in batches and sum(len(b) == n for b in batches) >= 3
    for batch in batches:
        assert type(batch) is tuple
        seen = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, points = pair
            assert type(i) is int and 0 <= i < n and i not in seen
            assert type(points) is int and 0 <= points <= 60
            seen.add(i)


def exercise(jobs, report=False):
    # Keep independent score copies and alternate calls across live boards.
    sessions = [(special(initial, k), list(initial), k, batches, [])
                for initial, k, batches in jobs]
    saved = []
    for t in range(max(len(batches) for _, _, batches in jobs)):
        for board, scores, k, batches, full_changes in sessions:
            if t >= len(batches):
                continue
            batch = batches[t]
            if len(batch) == len(scores):
                full_changes.append(sum(scores[i] != v for i, v in batch))
            for i, v in batch:
                scores[i] = v
            # Stable ascending sort of negated scores preserves ascending IDs.
            order = sorted(range(len(scores)), key=lambda i: -scores[i])
            expected = tuple(order[:k])
            actual = board.apply(batch)
            assert type(actual) is tuple and all(type(i) is int for i in actual)
            assert actual == expected, (t, actual, expected)
            saved.append((actual, expected))
    if report:
        for _, scores, _, batches, changes in sessions:
            print(len(scores), "entries", len(batches), "requests",
                  sum(map(len, batches)), "writes, full-batch changes", changes)
    return saved


def main():
    jobs = []
    for seed in (1, 2):
        sample = cases(seed)
        assert type(sample) is dict and len(sample) == 1
        name, job = next(iter(sample.items()))
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        validate(job)
        if jobs:
            assert name == first_name and job != jobs[0]
        else:
            first_name = name
        jobs.append(job)
    saved = exercise(jobs, True)
    assert all(cases(seed) == {first_name: job} for seed, job in enumerate(jobs, 1))

    bound = 10**12
    initial = tuple(range(61)) * 3
    updates = ((), ((182, 0), (1, 60), (0, 60)), (),
               tuple((i, 10) for i in reversed(range(len(initial)))), (),
               ((0, 0), (5, 60), (87, -bound), (2, bound), (90, bound)), (),
               ((87, 45), (2, 45), (90, 45)), ())
    extra = [(initial, k, updates) for k in (1, 2, 61, len(initial))]
    extra.extend([
        ((0,), 1, ((), ((0, 60),), ((0, 61),), ((0, -1),), ())),
        ((-bound, bound, bound, 0), 3, ((), ((3, bound), (1, -bound)), ())),
        ((60, 60, 60, 60), 2, ((), ((3, 60),), ((0, 59), (1, 59)), ())),
        ((0, 0, 0), 3, ((), ((1, 0),), ((1, 1),), ((1, 0),), ())),
    ])
    saved.extend(exercise(extra))
    assert all(reply == expected for reply, expected in saved)
    print("Ordered replies verified after release", len(saved))


if __name__ == "__main__":
    main()

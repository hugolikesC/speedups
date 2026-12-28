"""Differential checks against stable full sorting after every request."""

from random import Random

from workload import cases, special


_LIMIT = 10**12


def score(x):
    return type(x) is int and -_LIMIT <= x <= _LIMIT


def validate(job):
    assert type(job) is tuple and len(job) == 3
    initial, k, batches = job
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192 and all(map(score, initial))
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        seen = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, value = pair
            assert type(i) is int and 0 <= i < n and i not in seen and score(value)
            seen.add(i)


def interleave(*jobs):
    streams = []
    saved = []
    for job in jobs:
        validate(job)
        initial, k, batches = job
        streams.append((special(initial, k), list(initial), k, batches))
    for t in range(max(len(job[2]) for job in jobs)):
        for panel, values, k, batches in streams:
            if t >= len(batches):
                continue
            batch = batches[t]
            for i, value in batch:
                values[i] = value
            # Stable sorting of initially ascending IDs resolves every tie.
            expected = tuple(sorted(range(len(values)), key=lambda i: -values[i])[:k])
            answer = panel.apply(batch)
            assert type(answer) is tuple and all(type(i) is int for i in answer)
            assert answer == expected, (t, k, answer, expected)
            saved.append((answer, expected))
    return saved


def boundaries():
    # Cross the shortlist threshold both ways, including ties and cold edits.
    start = (3, 2, 2, 1, 0, -1, -_LIMIT) + (0,) * 250
    batches = ((), ((255, 2), (0, 1)), ((256, 0), (4, 1)),
               ((1, 0), (2, -_LIMIT)), ((2, _LIMIT), (6, _LIMIT)),
               ((6, 1), (2, 2), (1, 2), (0, 3)), (), ((0, 3),))
    sparse = (start, 3, batches)
    complete = (start, len(start), batches)
    n = 8192
    equal = (1,) * n
    dense = (equal, n, ((), tuple((i, 2) for i in reversed(range(n))),
                        ((0, -_LIMIT), (n-1, _LIMIT)), ()))
    single = ((-_LIMIT,) * 256, 1, ((), ((255, _LIMIT),), ((255, -_LIMIT),), ()))
    return sparse, complete, dense, single


def mixed(seed):
    rng = Random(seed)
    n = 503
    values = (-_LIMIT, -4, 0, 0, 1, 1, 2, 3, 9, _LIMIT)

    def draw():
        return values[int(rng.random() * len(values))]

    initial = tuple(draw() for _ in range(n))
    batches = []
    for i in range(40):
        prob = (0, 0.03, 0.4, 1.0)[i % 4]
        batches.append(tuple((j, draw()) for j in reversed(range(n)) if rng.random() < prob))
    return initial, 202, tuple(batches)


def main():
    jobs = []
    for seed in (1, 2):
        result = cases(seed)
        assert type(result) is dict and len(result) == 1 and result == cases(seed)
        label, job = next(iter(result.items()))
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 60
        assert all(c.isalnum() or c in ' -' for c in label)
        if jobs:
            assert label == previous and job != jobs[0]
        previous = label
        jobs.append(job)
        validate(job)
        initial, k, batches = job
        assert () in batches
        print(seed, len(initial), 'scores,', k, 'places,', len(batches),
              'requests,', sum(map(len, batches)), 'replacements')
    saved = interleave(*jobs)
    saved.extend(interleave(*boundaries()))
    saved.extend(interleave(mixed(1), mixed(2)))
    assert all(answer == expected for answer, expected in saved)
    assert jobs == [next(iter(cases(s).values())) for s in (1, 2)]
    print(len(saved), 'ordered replies checked and retained.')


if __name__ == '__main__':
    main()

"""Compare every returned archive page with a fresh stable full sort."""

from random import Random

from workload import cases, special


_LIMIT = 10**12


def validate(payload):
    assert type(payload) is tuple and len(payload) == 3
    initial, k, batches = payload
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    assert all(type(v) is int and abs(v) <= _LIMIT for v in initial)
    for batch in batches:
        assert type(batch) is tuple
        assert len({i for i, _ in batch}) == len(batch)
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, v = pair
            assert type(i) is int and 0 <= i < n
            assert type(v) is int and abs(v) <= _LIMIT


def interleave(*payloads):
    jobs = []
    for payload in payloads:
        validate(payload)
        initial, k, batches = payload
        jobs.append((special(initial, k), list(initial), k, batches))
    saved = []
    for step in range(max(len(job[3]) for job in jobs)):
        for engine, scores, k, batches in jobs:
            if step >= len(batches):
                continue
            batch = batches[step]
            for i, score in batch:
                scores[i] = score
            expected = tuple(sorted(range(len(scores)), key=lambda i: -scores[i])[:k])
            page = engine.apply(batch)
            assert type(page) is tuple and all(type(i) is int for i in page)
            assert page == expected, (step, page, expected)
            saved.append((page, expected))
    return saved


def edges():
    n = 257
    tied = (-_LIMIT,) * n
    batches = (
        (),
        ((256, _LIMIT), (0, _LIMIT), (64, _LIMIT), (63, _LIMIT)),
        ((0, -_LIMIT), (63, 1), (255, 1), (65, 1)),
        tuple((i, i % 4 - 3) for i in reversed(range(n))),
        ((255, 0),),
        tuple((i, _LIMIT) for i in range(n)),
        ((0, -_LIMIT), (64, -_LIMIT)),
        (),
    )
    saved = interleave(*((tied, k, batches) for k in (1, 2, 31, 32, 33, n)))
    large = (_LIMIT,) * 64 + (-_LIMIT,) * (8192 - 64)
    changes = ((), ((8191, _LIMIT),), ((0, -_LIMIT),), ())
    saved.extend(interleave((large, 65, changes), (large, len(large), changes)))
    return saved


def mixed(seed):
    draw = Random(seed).random
    n = 577
    initial = tuple(int(101 * draw()) - 50 for _ in range(n))
    batches = []
    for p in (0.02, 0.7, 0.0, 0.35, 1.0, 0.1, 0.98, 0.05):
        batches.append(tuple((i, int(31 * draw()) - 15)
                             for i in reversed(range(n)) if draw() < p))
    return interleave((initial, 9, tuple(batches)), (initial, 70, tuple(batches)))


def main():
    saved = edges()
    examples = []
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1
        label, job = next(iter(jobs.items()))
        assert type(label) is str and label.isascii() and 1 <= len(label) <= 60
        assert all(c.isalnum() or c in " -" for c in label)
        initial, k, batches = job
        assert sum(len(batch) == len(initial) for batch in batches) == 5
        assert batches.count(()) == 6
        assert cases(seed) == jobs
        if examples:
            assert label == first_label and job != examples[0]
        first_label = label
        examples.append(job)
        saved.extend(mixed(seed))
        print(seed, len(initial), k, len(batches), sum(map(len, batches)))
    saved.extend(interleave(*examples))
    for seed, job in enumerate(examples, 1):
        assert cases(seed)[first_label] == job
    assert all(page == expected for page, expected in saved)
    print(len(saved), "ordered pages passed, including retained replies")


if __name__ == "__main__":
    main()

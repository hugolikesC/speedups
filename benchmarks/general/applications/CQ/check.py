"""Run with python3 -B check.py from this directory."""

from random import Random

from workload import cases, special


LIMIT = 10**12


def validate(job):
    assert type(job) is tuple and len(job) == 3
    initial, k, batches = job
    n = len(initial)
    assert type(initial) is tuple and 256 <= n <= 8192
    assert all(type(s) is int and -LIMIT <= s <= LIMIT for s in initial)
    assert type(k) is int and 1 <= k <= n
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert n * len(batches) <= 240000 and k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        seen = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            doc, value = pair
            assert type(doc) is int and 0 <= doc < n and doc not in seen
            assert type(value) is int and -LIMIT <= value <= LIMIT
            seen.add(doc)


def replay(*jobs):
    # Interleave separate instances. Stable full sorting starts from ID order.
    boards = []
    for job in jobs:
        validate(job)
        initial, k, batches = job
        boards.append((special(initial, k), list(initial), k, batches))
    saved = []
    for i in range(max(len(job[2]) for job in jobs)):
        for board, scores, k, batches in boards:
            if i >= len(batches):
                continue
            batch = batches[i]
            for doc, value in batch:
                scores[doc] = value
            expected = tuple(sorted(range(len(scores)), key=lambda d: -scores[d])[:k])
            actual = board.apply(batch)
            assert type(actual) is tuple and all(type(d) is int for d in actual)
            assert actual == expected, (i, k, actual, expected)
            saved.append((actual, expected))
    del boards, board
    assert all(actual == expected for actual, expected in saved)


def mixed(seed):
    draw = Random(seed).random

    def pick(n):
        return int(draw() * n)

    # Every nonzero stride visits distinct IDs modulo the prime 257.
    initial = tuple(pick(17) - 8 for _ in range(257))
    batches = []
    for size in (0, 1, 4, 19, 75, 127, 128, 129, 200, 257, 0, 3) * 3:
        first, step = pick(257), 1 + pick(256)
        batches.append(tuple(((first + j * step) % 257, pick(17) - 8)
                             for j in range(size)))
    return initial, tuple(batches)


def edges():
    # Admit a wave of tied documents, change the boundary document itself,
    # then drop the leaders so previously excluded contenders must return.
    waves = ((), tuple((i, 1) for i in range(67, 19, -1)), ((29, -LIMIT),),
             ((150, 1), (7, 1), (1, 1)), tuple((i, -LIMIT) for i in range(20, 29)),
             (), ((2, LIMIT), (0, LIMIT)), ((0, LIMIT),), ((2, 0), (0, 0)), ())
    tied = (0,) * 257
    replay((tied, 5, waves), (tied, 1, waves), (tied, 257, waves))

    values = (-LIMIT,) * 8192
    extremes = ((), ((8191, LIMIT), (8190, LIMIT)), ((8190, -LIMIT),),
                tuple((i, -9) for i in reversed(range(8192))), (),
                ((17, -8), (3, -8), (8191, 0)), ())
    replay((values, 8192, extremes), (values, 23, extremes))
    for seed in (1, 2):
        initial, batches = mixed(seed)
        replay(*((initial, k, batches) for k in (1, 32, 128, 129, 256)))


def main():
    jobs = []
    for seed in (1, 2):
        generated = cases(seed)
        assert type(generated) is dict and len(generated) == 1
        label, = generated
        assert type(label) is str and 1 <= len(label) <= 60 and label.isascii()
        assert all(c.isalnum() or c in " -" for c in label)
        if jobs:
            assert label == old_label and generated[label] != jobs[0]
        old_label = label
        job = generated[label]
        jobs.append(job)
        initial, k, batches = job
        assert () in batches and len(set(initial)) < len(initial)
        print(seed, len(initial), k, len(batches), sum(map(len, batches)))
    replay(*jobs)
    for seed, job in enumerate(jobs, 1):
        assert cases(seed)[old_label] == job
    edges()
    print("OK")


if __name__ == "__main__":
    main()

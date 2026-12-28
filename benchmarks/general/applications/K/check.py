"""Use a fresh stable sort for every reply, including blank refreshes."""

from random import Random

from workload import cases, special


def validate(job):
    assert type(job) is tuple and len(job) == 3
    initial, k, batches = job
    assert type(initial) is tuple and 256 <= len(initial) <= 8192
    assert all(type(s) is int and abs(s) <= 10**12 for s in initial)
    assert type(k) is int and 1 <= k <= len(initial)
    assert type(batches) is tuple and 4 <= len(batches) <= 64
    assert len(initial) * len(batches) <= 240000
    assert k * len(batches) <= 80000
    assert sum(map(len, batches)) <= 60000
    for batch in batches:
        assert type(batch) is tuple
        assert len({i for i, _ in batch}) == len(batch)
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, score = pair
            assert type(i) is int and 0 <= i < len(initial)
            assert type(score) is int and abs(score) <= 10**12


def verify(job):
    validate(job)
    initial, k, batches = job
    saved = []

    def compare(board, scores, batch):
        for i, score in batch:
            scores[i] = score
        # Equal scores keep their original ID order in the stable sort.
        want = tuple(sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k])
        got = board.apply(batch)
        assert type(got) is tuple and all(type(i) is int for i in got)
        assert got == want, (got, want)
        saved.append((got, want))

    first, other = special(initial, k), special(initial, k)
    assert first is not other
    left, right = list(initial), list(initial)
    for a, b in zip(batches, reversed(batches)):
        compare(first, left, a)
        compare(other, right, b)
    assert all(got == want for got, want in saved)
    return len(saved)


def edges():
    limit = 10**12
    # An edit below the cutoff becomes visible after an unrelated demotion.
    initial = (500, 400, 300) + (-1000,) * 253
    yield initial, 2, ((), ((230, 398),), ((0, -1000),), ((4, 398),),
                       ((230, 400), (1, -1000)), (), ((0, 400),))

    # Swap scores, remove and recreate levels, and enter a tie from either side.
    changes = (((0, -limit), (255, limit)), (), ((0, limit), (255, -limit)),
               ((1, limit),), ((0, 0), (1, 0), (255, 0)), ((17, 0),), ())
    for k in (1, 32, 256):
        yield (0,) * 256, k, changes

    # The same assignments arrive in different orders around the rebuild boundary.
    for size in (127, 128, 129, 256):
        patch = tuple((i, (i * 17) % 7 - 3) for i in range(size))
        yield tuple(range(256)), 73, (patch, (), patch[::-1], ((255, -limit),))

    yield tuple(range(8192)), 8192, ((), ((8191, -limit),), ((0, limit),), ())


def mixed(seed):
    draw = Random(seed).random
    n = 513
    initial = tuple(int(draw() * 23) - 11 for _ in range(n))
    batches = []
    for count in (0, 1, 10, 507, 4, 513, 17, 89, 13, 0, 255, 257):
        order = sorted(range(n), key=lambda i: draw())
        batches.append(tuple((i, int(draw() * 23) - 11) for i in order[:count]))
    return initial, 79, tuple(batches)


def main():
    total = 0
    previous = None
    for seed in (1, 2):
        jobs = cases(seed)
        assert type(jobs) is dict and len(jobs) == 1
        label, job = next(iter(jobs.items()))
        assert type(label) is str and 1 <= len(label) <= 60
        assert label.isascii() and all(c.isalnum() or c in " -" for c in label)
        assert () in job[2]
        if previous is not None:
            assert label in previous and previous[label] != job
        total += verify(job) + verify(mixed(seed))
        assert jobs == cases(seed)
        previous = jobs
    total += sum(verify(job) for job in edges())
    print(f"OK  {total} ordered replies against stable full sorting across independent boards")


if __name__ == "__main__":
    main()

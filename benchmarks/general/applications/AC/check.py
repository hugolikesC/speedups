"""Full-sort differential checks for the online ranking interface."""

from random import Random

from workload import cases, special


BOUND = 10**12


def validate(initial, k, updates):
    assert type(initial) is tuple and 256 <= len(initial) <= 8192
    assert all(type(x) is int and -BOUND <= x <= BOUND for x in initial)
    assert type(k) is int and 1 <= k <= len(initial)
    assert type(updates) is tuple and 4 <= len(updates) <= 64
    assert len(initial) * len(updates) <= 240000
    assert k * len(updates) <= 80000
    assert sum(map(len, updates)) <= 60000
    for batch in updates:
        assert type(batch) is tuple
        seen = set()
        for pair in batch:
            assert type(pair) is tuple and len(pair) == 2
            i, x = pair
            assert type(i) is int and 0 <= i < len(initial) and i not in seen
            assert type(x) is int and -BOUND <= x <= BOUND
            seen.add(i)


def full_sort(scores, k):
    # Stable sorting starts from ascending IDs, including on ties.
    return tuple(sorted(range(len(scores)), key=scores.__getitem__, reverse=True)[:k])


def compare(initial, k, updates):
    validate(initial, k, updates)
    a = special(initial, k)
    b = special(initial, k)
    left, right = list(initial), list(initial)
    saved = []
    for batch, other in zip(updates, reversed(updates)):
        for engine, scores, change in ((a, left, batch), (b, right, other)):
            for i, x in change:
                scores[i] = x
            want = full_sort(scores, k)
            got = engine.apply(change)
            assert type(got) is tuple and all(type(i) is int for i in got)
            assert got == want
            saved.append((got, want))
    del engine, a, b
    assert all(old == want for old, want in saved)


def edges():
    initial = (0,) * 257
    batches = (
        (),
        ((256, BOUND), (254, BOUND), (0, -BOUND)),
        ((0, 0), (256, 0), (254, 0)),
        tuple((i, -BOUND) for i in range(34)),
        tuple((i, BOUND) for i in range(256, 210, -1)),
        ((212, -BOUND), (211, BOUND), (19, BOUND)),
        tuple((i, -7) for i in reversed(range(257))),
        ((256, -7), (0, -7)),
        (),
    )
    for k in (1, 17, 32, 33, 129, 257):
        compare(initial, k, batches)

    # The very first request can replace the whole archive.
    initial = tuple(i % 9 - 4 for i in range(8192))
    updates = (tuple((i, -i) for i in reversed(range(len(initial)))),
               ((0, -BOUND), (8191, BOUND)), (), ((8191, -1), (1, -1)))
    for k in (1, 8192):
        compare(initial, k, updates)


def varied(seed):
    rand = Random(seed).random
    n = 513
    initial = tuple(int(rand() * 15) - 7 for _ in range(n))
    updates = []
    for size in (0, 5, 64, 3, 127, 128, 129, 400, 22, 7, 0, 48, 120, 95):
        ids = list(range(n))
        for i in range(size):
            j = i + int(rand() * (n - i))
            ids[i], ids[j] = ids[j], ids[i]
        updates.append(tuple((i, int(rand() * 29) - 14) for i in ids[:size]))
    for k in (4, 64, 150, 512):
        compare(initial, k, tuple(updates))


def main():
    previous = None
    for seed in (1, 2):
        job = cases(seed)
        assert type(job) is dict and len(job) == 1 and job == cases(seed)
        name, payload = next(iter(job.items()))
        assert type(name) is str and name.isascii() and 1 <= len(name) <= 60
        assert all(c.isalnum() or c in " -" for c in name)
        assert type(payload) is tuple and len(payload) == 3
        if previous is not None:
            assert name == previous[0] and payload != previous[1]
        previous = name, payload
        compare(*payload)
        varied(seed)
        print(seed, len(payload[2]), sum(map(len, payload[2])))
    edges()
    print("ok")


if __name__ == "__main__":
    main()
